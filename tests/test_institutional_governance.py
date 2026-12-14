import ast
import sqlite3
import json
import hashlib
import tempfile
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch
from pathlib import Path

from wi.institutional_governance import InstitutionalGovernanceEngine, InstitutionalGovernanceError
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, SessionAuthority


class InstitutionalGovernanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.db = self.root / "wi.db"
        self.secret = b"test-owner-session-secret-at-least-32-bytes"
        self.owner = OwnerSessionAuthority(self.secret, self.db, owner_id="FGT")
        self.owner_token = self.owner.issue()
        self.runtime = SessionAuthority(
            b"runtime-test-secret-at-least-32-bytes-long",
            [
                AgentPrincipal("author", "v1", ("global",), ("governance",)),
                AgentPrincipal("chair", "v1", ("global",), ("governance",)),
                AgentPrincipal("voter", "v1", ("global",), ("governance",)),
                AgentPrincipal("reviewer", "v1", ("global-audit",), ("quality-assurance",)),
                AgentPrincipal("functional-reviewer", "v1", ("global-audit",), ("quality-assurance",)),
            ],
            database=self.db,
        )
        self.tokens = {agent: self.runtime.issue(agent) for agent in ("author", "chair", "voter", "reviewer", "functional-reviewer")}
        self.chambers = self.root / "chambers.json"
        self.chambers.write_text(json.dumps({
            "owner_identity": "FGT",
            "chambers": [{
                "id": "global", "name": "Global Congress", "quorum_percent": 50,
                "ordinary_majority": 0.5, "high_impact_majority": 0.667,
            }],
        }), encoding="utf-8")
        self.agents = self.root / "agents.json"
        self.agents.write_text(json.dumps([
            {"agent_id": agent} for agent in ("author", "chair", "voter", "reviewer")
        ]), encoding="utf-8")
        self.ledger = EventLedger(self.db)
        self.engine = InstitutionalGovernanceEngine(
            self.db, self.ledger, chamber_config=self.chambers,
            agent_config=self.agents, owner_sessions=self.owner,
            runtime_sessions=self.runtime, owner_id="FGT",
        )
        for seat, agent, role in (
            ("seat-author", "author", "member"),
            ("seat-chair", "chair", "chair"),
            ("seat-voter", "voter", "member"),
        ):
            self.engine.appoint_seat(
                owner_token=self.owner_token, seat_id=seat, body_id="global",
                agent_id=agent, seat_type=role, voting=True,
                appointment_ref="appointment:evidence",
            )

    def tearDown(self):
        self.temp.cleanup()

    def _open_docket(self):
        self.engine.create_docket(
            agent_token=self.tokens["author"], docket_id="docket-1",
            body_id="global", title="Test proposal", question="Adopt proposal?",
            evidence_refs=["evidence:1"],
        )
        self.engine.convene(agent_token=self.tokens["chair"], docket_id="docket-1")
        for agent in ("author", "chair", "voter"):
            self.engine.attend(agent_token=self.tokens[agent], docket_id="docket-1")
        self.engine.submit_motion(
            agent_token=self.tokens["chair"], docket_id="docket-1",
            motion_id="motion-1", text="Adopt proposal",
            evidence_refs=["evidence:motion"],
        )

    def test_full_governance_and_owner_ratification_flow(self):
        self._open_docket()
        self.engine.vote(
            agent_token=self.tokens["voter"], docket_id="docket-1",
            motion_id="motion-1", choice="FOR", rationale_ref="rationale:voter",
        )
        result = self.engine.close_docket(
            agent_token=self.tokens["chair"], docket_id="docket-1", motion_id="motion-1",
        )
        self.assertEqual(result["outcome"], "APPROVED_PENDING_OWNER")
        self.engine.ratify_resolution(
            owner_token=self.owner_token, docket_id="docket-1",
            decision="RATIFY", rationale_ref="owner:decision",
        )
        self.assertEqual(self.engine.get_resolution("docket-1")["outcome"], "RATIFIED")
        self.assertEqual(self.ledger.verify_chain(), (True, None))

    def test_decision_journal_preserves_alternatives_dissent_and_outcome(self):
        self._open_docket()
        self.engine.vote(agent_token=self.tokens["voter"],docket_id="docket-1",
            motion_id="motion-1",choice="FOR",rationale_ref="dissent:minority")
        self.engine.close_docket(agent_token=self.tokens["chair"],docket_id="docket-1",motion_id="motion-1")
        self.engine.ratify_resolution(owner_token=self.owner_token,docket_id="docket-1",
            decision="RATIFY",rationale_ref="owner:decision")
        context=self.engine.append_decision_context(owner_token=self.owner_token,docket_id="docket-1",
            context_refs=["context:1"],
            alternatives=[{"label":"Option A","evidence_refs":["evidence:a"]},
                          {"label":"Option B","evidence_refs":["evidence:b"]}],
            assumptions=["Demand remains stable"],dissent_refs=["dissent:minority"],
            risks=["Implementation delay"],recommendation_ref="recommendation:1",
            implementation_refs=["mission:follow-up-1"])
        outcome=self.engine.append_decision_outcome(owner_token=self.owner_token,docket_id="docket-1",
            outcome="Implementation completed within approved scope",
            outcome_refs=["outcome:evidence:1"],implementation_refs=["mission:follow-up-1"])
        journal=self.engine.list_decision_journal(owner_token=self.owner_token,docket_id="docket-1")
        self.assertEqual(journal["canonical_resolution"]["owner_decision"],"RATIFY")
        self.assertEqual([x["event_type"] for x in journal["journal"]],
            ["CONTEXT_RECORDED","OUTCOME_RECORDED"])
        self.assertEqual(journal["journal"][0]["payload"]["dissent_refs"],["dissent:minority"])
        self.assertEqual(journal["journal"][1]["payload"]["outcome_refs"],["outcome:evidence:1"])
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_owner_ratification_is_valid_at_expiry_boundary_and_expires_afterward(self):
        self._open_docket()
        self.engine.vote(agent_token=self.tokens["voter"], docket_id="docket-1",
            motion_id="motion-1", choice="FOR", rationale_ref="vote:expiry")
        self.engine.close_docket(agent_token=self.tokens["chair"], docket_id="docket-1",
            motion_id="motion-1")
        ratified_at = "2026-11-01T00:00:00.000000Z"
        with patch("wi.institutional_governance.utc_now", return_value=ratified_at):
            self.engine.ratify_resolution(owner_token=self.owner_token, docket_id="docket-1",
                decision="RATIFY", rationale_ref="owner:expiry")
        ratified = datetime.fromisoformat(ratified_at.replace("Z", "+00:00"))
        expiry = ratified + timedelta(seconds=self.engine.ratification_max_age_seconds)
        at_boundary = expiry.isoformat(timespec="microseconds").replace("+00:00", "Z")
        with patch("wi.institutional_governance.utc_now", return_value=at_boundary):
            proof = self.engine.require_owner_ratified_resolution(
                owner_token=self.owner_token, docket_id="docket-1")
            self.assertEqual(proof["owner_decision"], "RATIFY")
        after_expiry = (expiry + timedelta(microseconds=1)).isoformat(
            timespec="microseconds").replace("+00:00", "Z")
        with patch("wi.institutional_governance.utc_now", return_value=after_expiry):
            with self.assertRaisesRegex(PermissionError, "expired"):
                self.engine.require_owner_ratified_resolution(
                    owner_token=self.owner_token, docket_id="docket-1")

    def test_owner_ratification_rejects_materially_future_timestamp(self):
        self._open_docket()
        self.engine.vote(agent_token=self.tokens["voter"], docket_id="docket-1",
            motion_id="motion-1", choice="FOR", rationale_ref="vote:future")
        self.engine.close_docket(agent_token=self.tokens["chair"], docket_id="docket-1",
            motion_id="motion-1")
        with patch("wi.institutional_governance.utc_now", return_value="2026-11-28T00:00:00.000000Z"):
            self.engine.ratify_resolution(owner_token=self.owner_token, docket_id="docket-1",
                decision="RATIFY", rationale_ref="owner:future")
        with patch("wi.institutional_governance.utc_now", return_value="2026-10-01T00:00:00.000000Z"):
            with self.assertRaisesRegex(PermissionError, "future"):
                self.engine.require_owner_ratified_resolution(
                    owner_token=self.owner_token, docket_id="docket-1")
    def test_legacy_resolution_schema_gets_additive_ratification_timestamp_column(self):
        legacy_db = self.root / "legacy-governance.sqlite"
        with sqlite3.connect(legacy_db) as db:
            db.execute("""CREATE TABLE governance_resolutions(
                docket_id TEXT PRIMARY KEY, motion_id TEXT NOT NULL, outcome TEXT NOT NULL,
                tally_json TEXT NOT NULL, decision_digest TEXT NOT NULL, owner_decision TEXT,
                owner_rationale_ref TEXT, resolved_at TEXT NOT NULL)""")
        migrated = InstitutionalGovernanceEngine(
            legacy_db, EventLedger(legacy_db), chamber_config=self.chambers,
            agent_config=self.agents, owner_sessions=self.owner,
            runtime_sessions=self.runtime, owner_id="FGT",
        )
        with sqlite3.connect(legacy_db) as db:
            columns = {row[1] for row in db.execute("PRAGMA table_info(governance_resolutions)")}
            self.assertIn("owner_ratified_at", columns)
            db.execute("""INSERT INTO governance_dockets(
                docket_id,body_id,title,question,impact,policy_json,author_id,evidence_json,
                status,requires_owner,created_at,updated_at)
                VALUES('legacy-docket','global','Legacy','Legacy proof','LOW','{}','author',
                '[\"legacy:evidence\"]','CLOSED',1,'2026-10-01T00:00:00Z','2026-10-01T00:00:00Z')""")
            db.execute("""INSERT INTO governance_resolutions(
                docket_id,motion_id,outcome,tally_json,decision_digest,owner_decision,
                owner_rationale_ref,resolved_at)
                VALUES('legacy-docket','legacy-motion','RATIFIED','{}',?,'RATIFY',
                'legacy:owner','2026-10-01T00:00:00Z')""", ("d" * 64,))
        self.assertEqual(migrated.ratification_max_age_seconds, 2592000)
        with self.assertRaisesRegex(InstitutionalGovernanceError, "timestamp"):
            migrated.require_owner_ratified_resolution(
                owner_token=self.owner_token, docket_id="legacy-docket")

    def test_owner_can_permanently_invalidate_ratification(self):
        self._open_docket()
        self.engine.vote(agent_token=self.tokens["voter"], docket_id="docket-1",
            motion_id="motion-1", choice="FOR", rationale_ref="vote:invalidate")
        self.engine.close_docket(agent_token=self.tokens["chair"], docket_id="docket-1",
            motion_id="motion-1")
        self.engine.ratify_resolution(owner_token=self.owner_token, docket_id="docket-1",
            decision="RATIFY", rationale_ref="owner:invalidate")
        self.engine.invalidate_owner_ratification(owner_token=self.owner_token,
            docket_id="docket-1", evidence_ref="evidence:revocation",
            reason="Scope withdrawn by FGT")
        with self.assertRaisesRegex(PermissionError, "invalidated"):
            self.engine.require_owner_ratified_resolution(
                owner_token=self.owner_token, docket_id="docket-1")
        with sqlite3.connect(self.db) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE governance_ratification_invalidations SET reason='rewritten' WHERE docket_id='docket-1'")
        with sqlite3.connect(self.db) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE governance_resolutions SET owner_ratified_at=NULL WHERE docket_id='docket-1'")
        with sqlite3.connect(self.db) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM governance_resolutions WHERE docket_id='docket-1'")

    def test_ratification_proof_can_be_consumed_inside_caller_transaction(self):
        self._ratified_docket_with_context()
        with self.engine._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            proof = self.engine.require_owner_ratified_resolution(
                owner_token=self.owner_token, docket_id="docket-1",
                required_evidence_refs=["evidence:1"], _connection=db)
            self.assertTrue(db.in_transaction)
            self.assertEqual(proof["docket_id"], "docket-1")
            self.assertEqual(proof["bound_evidence_refs"], ["evidence:1"])

    def _ratified_docket_with_context(self):
        self._open_docket()
        self.engine.vote(agent_token=self.tokens["voter"],docket_id="docket-1",
            motion_id="motion-1",choice="FOR",rationale_ref="vote:evidence")
        self.engine.close_docket(agent_token=self.tokens["chair"],docket_id="docket-1",motion_id="motion-1")
        with self.assertRaises(PermissionError):
            self.engine.require_owner_ratified_resolution(owner_token=self.owner_token,docket_id="docket-1")
        self.engine.ratify_resolution(owner_token=self.owner_token,docket_id="docket-1",
            decision="RATIFY",rationale_ref="owner:ratification")
        with self.assertRaises(PermissionError):
            self.engine.require_owner_ratified_resolution(owner_token=self.owner_token,
                docket_id="docket-1",required_evidence_refs=["release-version:other-version"])
        docket=self.engine.get_docket(owner_token=self.owner_token,docket_id="docket-1")
        proof=self.engine.require_owner_ratified_resolution(owner_token=self.owner_token,
            docket_id="docket-1",required_evidence_refs=[docket["docket"]["evidence_refs"][0]])
        self.assertEqual(proof["docket_id"],"docket-1")
        self.assertEqual(len(proof["decision_digest"]),64)
        self.engine.append_decision_context(owner_token=self.owner_token,docket_id="docket-1",
            context_refs=["context:decision"],alternatives=[{"label":"Implement","evidence_refs":["alternative:evidence"]}],
            assumptions=["Zero-budget scope"],dissent_refs=["dissent:record"],
            risks=["Delivery risk"],recommendation_ref="recommendation:implement")

    def _insert_implementation_records(self):
        metadata_json=json.dumps({"release_status":"RECORDED_NOT_RELEASE_APPROVED"},
            sort_keys=True,separators=(",",":"),ensure_ascii=False)
        metadata_sha=hashlib.sha256(metadata_json.encode()).hexdigest()
        artifact_sha="a"*64
        with sqlite3.connect(self.db) as db:
            db.executescript("""
                CREATE TABLE missions(
                    mission_id TEXT PRIMARY KEY,title TEXT,department TEXT,status TEXT,
                    acceptance_json TEXT,owner_approval_required INTEGER,approval_ref TEXT,
                    created_by TEXT,updated_at TEXT);
                CREATE TABLE mission_approvals(
                    approval_ref TEXT PRIMARY KEY,mission_id TEXT,approved_by TEXT,
                    action_digest TEXT,approved_at TEXT);
                CREATE TABLE product_versions(
                    version_id TEXT PRIMARY KEY,asset_id TEXT,product_version TEXT,
                    asset_registry_version INTEGER,development_plan_id TEXT,artifact_ref TEXT,
                    artifact_sha256 TEXT,metadata_json TEXT,metadata_sha256 TEXT,owner_id TEXT,
                    recorded_at TEXT);
                CREATE TABLE asset_review_cases(
                    case_id TEXT PRIMARY KEY,asset_id TEXT,version_id TEXT,product_version TEXT,
                    artifact_ref TEXT,artifact_sha256 TEXT,author_id TEXT,
                    authorship_evidence_json TEXT,source_metadata_sha256 TEXT,
                    opening_evidence_json TEXT,status TEXT,created_at TEXT);
                CREATE TABLE asset_review_decisions(
                    decision_id TEXT PRIMARY KEY,case_id TEXT,category TEXT,reviewer_id TEXT,
                    clearance TEXT,decision TEXT,evidence_json TEXT,findings_json TEXT,
                    rationale TEXT,payload_sha256 TEXT,created_at TEXT);
            """)
            db.execute("INSERT INTO missions VALUES(?,?,?,?,?,?,?,?,?)",
                ("mission-1","Implement approved feature","engineering","COMPLETED",
                 json.dumps(["artifact and tests recorded"]),1,"mission-approval-1","author","2026-11-25T08:00:00Z"))
            db.execute("INSERT INTO mission_approvals VALUES(?,?,?,?,?)",
                ("mission-approval-1","mission-1","FGT","sha256:approved-action","2026-11-25T08:00:00Z"))
            db.execute("INSERT INTO product_versions VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                ("pv-"+"1"*32,"asset-1","1.0.0",1,"dev-"+"2"*32,
                 "sha256:"+artifact_sha,artifact_sha,metadata_json,metadata_sha,"FGT","2026-11-25T08:01:00Z"))
            db.execute("INSERT INTO asset_review_cases VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                ("ar-"+"3"*32,"asset-1","pv-"+"1"*32,"1.0.0","sha256:"+artifact_sha,
                 artifact_sha,"artifact-author",'["authorship:evidence"]',metadata_sha,
                 '["review:opening"]',"PENDING_REVIEW","2026-11-25T08:02:00Z"))
            for category,reviewer in (
                ("FUNCTIONAL","functional-reviewer"),("TECHNICAL","technical-reviewer"),
                ("SECURITY","security-reviewer"),("LICENSE","license-reviewer"),
            ):
                db.execute("INSERT INTO asset_review_decisions VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    ("decision-"+category,"ar-"+"3"*32,category,reviewer,"R2","APPROVED",
                     '["review:evidence"]','[]',"approved","b"*64,"2026-11-25T08:03:00Z"))

    def test_implementation_followthrough_links_approved_task_artifact_review_and_outcome(self):
        self._ratified_docket_with_context()
        self._insert_implementation_records()
        link=self.engine.link_implementation(
            owner_token=self.owner_token,docket_id="docket-1",mission_id="mission-1",
            version_id="pv-"+"1"*32,review_case_id="ar-"+"3"*32,
        )
        with self.assertRaises(Exception):
            self.engine.append_decision_outcome(owner_token=self.owner_token,docket_id="docket-1",
                outcome="Completed",outcome_refs=["outcome:evidence"],implementation_refs=["mission-1"])
        with self.assertRaises(PermissionError):
            self.engine.review_implementation(
                agent_token=self.tokens["functional-reviewer"],docket_id="docket-1",
                link_id=link["link_id"],review_state="ACCEPTED",
                rationale_ref="conflicted-review:rationale",evidence_refs=["conflicted-review:evidence"],
            )
        review=self.engine.review_implementation(
            agent_token=self.tokens["reviewer"],docket_id="docket-1",link_id=link["link_id"],
            review_state="ACCEPTED",rationale_ref="post-review:rationale",
            evidence_refs=["post-review:evidence"],
        )
        self.assertEqual(review["review_state"],"ACCEPTED")
        outcome=self.engine.append_decision_outcome(
            owner_token=self.owner_token,docket_id="docket-1",
            outcome="Implementation completed and independently accepted",
            outcome_refs=["outcome:evidence"],implementation_refs=["mission-1"],
        )
        journal=self.engine.list_decision_journal(owner_token=self.owner_token,docket_id="docket-1")
        self.assertEqual([x["event_type"] for x in journal["journal"]],
            ["CONTEXT_RECORDED","IMPLEMENTATION_LINKED","IMPLEMENTATION_REVIEWED","OUTCOME_RECORDED"])
        self.assertEqual(journal["journal"][1]["payload"]["version"]["artifact_sha256"],"a"*64)
        self.assertEqual(journal["journal"][2]["payload"]["review_state"],"ACCEPTED")
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_implementation_link_requires_owner_ratification_and_complete_independent_asset_review(self):
        self._open_docket()
        self._insert_implementation_records()
        with self.assertRaises(Exception):
            self.engine.link_implementation(owner_token=self.owner_token,docket_id="docket-1",
                mission_id="mission-1",version_id="pv-"+"1"*32,review_case_id="ar-"+"3"*32)
        self.engine.vote(agent_token=self.tokens["voter"],docket_id="docket-1",
            motion_id="motion-1",choice="FOR",rationale_ref="vote:evidence")
        self.engine.close_docket(agent_token=self.tokens["chair"],docket_id="docket-1",motion_id="motion-1")
        self.engine.ratify_resolution(owner_token=self.owner_token,docket_id="docket-1",
            decision="RATIFY",rationale_ref="owner:ratification")
        self.engine.append_decision_context(owner_token=self.owner_token,docket_id="docket-1",
            context_refs=["context:decision"],alternatives=[{"label":"Implement","evidence_refs":[]}],
            assumptions=[],dissent_refs=[],risks=["Risk"],recommendation_ref="recommendation:implement")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE asset_review_decisions SET decision='REJECTED' WHERE category='SECURITY'")
        with self.assertRaises(Exception):
            self.engine.link_implementation(owner_token=self.owner_token,docket_id="docket-1",
                mission_id="mission-1",version_id="pv-"+"1"*32,review_case_id="ar-"+"3"*32)

    def test_decision_context_requires_final_authenticated_owner_decision(self):
        self.engine.create_docket(agent_token=self.tokens["author"],docket_id="docket-pending",
            body_id="global",title="Pending",question="Should we proceed?",evidence_refs=["evidence:1"])
        with self.assertRaises(Exception):
            self.engine.append_decision_context(owner_token=self.owner_token,docket_id="docket-pending",
                context_refs=["context:1"],alternatives=[{"label":"A","evidence_refs":[]}],
                assumptions=[],dissent_refs=[],risks=[],recommendation_ref="recommendation:1")
    def test_decision_journal_is_append_only_and_owner_authenticated(self):
        self._open_docket()
        self.engine.vote(agent_token=self.tokens["voter"],docket_id="docket-1",
            motion_id="motion-1",choice="FOR",rationale_ref="vote:evidence")
        self.engine.close_docket(agent_token=self.tokens["chair"],docket_id="docket-1",motion_id="motion-1")
        self.engine.ratify_resolution(owner_token=self.owner_token,docket_id="docket-1",
            decision="REJECT",rationale_ref="owner:reject")
        self.engine.append_decision_context(owner_token=self.owner_token,docket_id="docket-1",
            context_refs=["context:1"],alternatives=[{"label":"A","evidence_refs":[]}],
            assumptions=[],dissent_refs=[],risks=["Risk"],recommendation_ref="recommendation:1")
        with sqlite3.connect(self.db) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM governance_decision_journal WHERE docket_id='docket-1'")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE governance_decision_journal SET event_type='CHANGED' WHERE docket_id='docket-1'")
        with self.assertRaises(PermissionError):
            self.engine.list_decision_journal(owner_token="FGT",docket_id="docket-1")

    def test_raw_owner_identifier_cannot_appoint_a_seat(self):
        with self.assertRaises(Exception):
            self.engine.appoint_seat(
                owner_token="FGT", seat_id="fake", body_id="global",
                agent_id="voter", seat_type="member", voting=True,
                appointment_ref="evidence",
            )

    def test_unregistered_agent_cannot_be_appointed(self):
        with self.assertRaises(ValueError):
            self.engine.appoint_seat(
                owner_token=self.owner_token, seat_id="fake", body_id="global",
                agent_id="invented", seat_type="member", voting=True,
                appointment_ref="evidence",
            )

    def test_docket_author_cannot_vote(self):
        self._open_docket()
        with self.assertRaises(PermissionError):
            self.engine.vote(
                agent_token=self.tokens["author"], docket_id="docket-1",
                motion_id="motion-1", choice="FOR", rationale_ref="self-vote",
            )

    def test_concurrent_duplicate_votes_are_serialized_and_audited_once(self):
        from concurrent.futures import ThreadPoolExecutor
        self._open_docket()
        def cast(_):
            try:
                self.engine.vote(agent_token=self.tokens["voter"],docket_id="docket-1",
                    motion_id="motion-1",choice="FOR",rationale_ref="concurrent:vote")
                return True
            except Exception:
                return False
        with ThreadPoolExecutor(max_workers=8) as pool:
            results=list(pool.map(cast,range(8)))
        self.assertEqual(sum(results),1)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM governance_votes WHERE docket_id='docket-1'").fetchone()[0],1)
    def test_vote_and_motion_identity_are_immutable(self):
        self._open_docket()
        self.engine.vote(agent_token=self.tokens["voter"],docket_id="docket-1",
            motion_id="motion-1",choice="ABSTAIN",rationale_ref="abstain:reason")
        with sqlite3.connect(self.db) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE governance_votes SET choice='FOR' WHERE docket_id='docket-1'")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM governance_votes WHERE docket_id='docket-1'")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE governance_motions SET text='rewritten' WHERE motion_id='motion-1'")
    def test_duplicate_vote_is_rejected(self):
        self._open_docket()
        kwargs = dict(agent_token=self.tokens["voter"], docket_id="docket-1",
                      motion_id="motion-1", choice="FOR", rationale_ref="rationale")
        self.engine.vote(**kwargs)
        with self.assertRaises(Exception):
            self.engine.vote(**kwargs)

    def test_recused_seat_cannot_vote(self):
        self._open_docket()
        self.engine.recuse(
            agent_token=self.tokens["voter"], docket_id="docket-1",
            reason_ref="conflict:evidence",
        )
        with self.assertRaises(PermissionError):
            self.engine.vote(
                agent_token=self.tokens["voter"], docket_id="docket-1",
                motion_id="motion-1", choice="FOR", rationale_ref="rationale",
            )

    def test_non_chair_cannot_convene(self):
        self.engine.create_docket(
            agent_token=self.tokens["author"], docket_id="docket-2",
            body_id="global", title="Test", question="Test?",
            evidence_refs=["evidence:1"],
        )
        with self.assertRaises(PermissionError):
            self.engine.convene(agent_token=self.tokens["voter"], docket_id="docket-2")

    def test_owner_ratification_is_one_time(self):
        self._open_docket()
        self.engine.vote(
            agent_token=self.tokens["voter"], docket_id="docket-1",
            motion_id="motion-1", choice="FOR", rationale_ref="rationale",
        )
        self.engine.close_docket(
            agent_token=self.tokens["chair"], docket_id="docket-1", motion_id="motion-1",
        )
        self.engine.ratify_resolution(
            owner_token=self.owner_token, docket_id="docket-1",
            decision="REJECT", rationale_ref="owner:reject",
        )
        with self.assertRaises(Exception):
            self.engine.ratify_resolution(
                owner_token=self.owner_token, docket_id="docket-1",
                decision="RATIFY", rationale_ref="owner:second",
            )

    def test_motion_author_cannot_vote_on_own_motion(self):
        self._open_docket()
        with self.assertRaises(PermissionError):
            self.engine.vote(
                agent_token=self.tokens["chair"], docket_id="docket-1",
                motion_id="motion-1", choice="FOR", rationale_ref="self-vote",
            )

    def test_chair_can_suspend_and_resume_docket(self):
        self.engine.create_docket(
            agent_token=self.tokens["author"], docket_id="docket-3",
            body_id="global", title="Suspension", question="Pause?",
            evidence_refs=["evidence:1"],
        )
        self.engine.convene(agent_token=self.tokens["chair"], docket_id="docket-3")
        self.engine.suspend_docket(
            agent_token=self.tokens["chair"], docket_id="docket-3",
            reason_ref="suspension:reason",
        )
        self.engine.convene(agent_token=self.tokens["chair"], docket_id="docket-3")
        self.assertEqual(self.engine.get_resolution("docket-3")["status"], "CONVENED")

    def test_attending_agent_can_submit_evidence_backed_amendment(self):
        self._open_docket()
        self.engine.submit_amendment(
            agent_token=self.tokens["voter"], docket_id="docket-1",
            motion_id="motion-1", amendment_id="amendment-1",
            text="Add a safety condition", evidence_refs=["evidence:amendment"],
        )
        self.assertTrue(self.ledger.verify_chain()[0])


    def test_owner_docket_inventory_is_authenticated_bounded_and_event_backed(self):
        self._open_docket()
        self.engine.vote(agent_token=self.tokens["voter"],docket_id="docket-1",
            motion_id="motion-1",choice="FOR",rationale_ref="vote:evidence")
        inventory=self.engine.list_dockets(owner_token=self.owner_token,limit=10)
        self.assertTrue(inventory["read_only"])
        self.assertEqual(inventory["decision_authority"],"FGT_RESERVED")
        self.assertFalse(inventory["votes_execute_actions"])
        self.assertEqual(len(inventory["dockets"]),1)
        docket=inventory["dockets"][0]
        self.assertEqual(docket["docket_id"],"docket-1")
        self.assertEqual(docket["attendance_count"],3)
        self.assertEqual(docket["motion_count"],1)
        self.assertEqual(docket["vote_count"],1)
        with self.assertRaises(PermissionError):
            self.engine.list_dockets(owner_token=self.tokens["author"],limit=10)
        for invalid in (True,0,-1,501,"10"):
            with self.subTest(limit=invalid), self.assertRaises(ValueError):
                self.engine.list_dockets(owner_token=self.owner_token,limit=invalid)

    def test_owner_docket_detail_returns_persisted_attendance_votes_and_ratification(self):
        self._open_docket()
        self.engine.vote(agent_token=self.tokens["voter"],docket_id="docket-1",
            motion_id="motion-1",choice="FOR",rationale_ref="vote:evidence")
        self.engine.close_docket(agent_token=self.tokens["chair"],docket_id="docket-1",motion_id="motion-1")
        self.engine.ratify_resolution(owner_token=self.owner_token,docket_id="docket-1",
            decision="RATIFY",rationale_ref="owner:ratification")
        result=self.engine.get_docket(owner_token=self.owner_token,docket_id="docket-1")
        self.assertTrue(result["read_only"])
        self.assertEqual(result["docket"]["status"],"CLOSED")
        self.assertEqual(len(result["attendance"]),3)
        self.assertEqual(result["motions"][0]["votes"][0]["choice"],"FOR")
        self.assertEqual(result["resolution"]["owner_decision"],"RATIFY")
        self.assertEqual(result["resolution"]["outcome"],"RATIFIED")
        with self.assertRaises(PermissionError):
            self.engine.get_docket(owner_token=self.tokens["author"],docket_id="docket-1")
        with self.assertRaises(KeyError):
            self.engine.get_docket(owner_token=self.owner_token,docket_id="missing-docket")


    def test_agent_discovery_is_limited_to_its_active_governance_seats(self):
        self._open_docket()
        seats=self.engine.list_agent_seats(agent_token=self.tokens["voter"])
        self.assertEqual(seats["agent_id"],"voter")
        self.assertEqual([x["seat_id"] for x in seats["seats"]],["seat-voter"])
        dockets=self.engine.list_agent_dockets(agent_token=self.tokens["voter"],body_id="global")
        self.assertTrue(any(x["docket_id"]=="docket-1" for x in dockets["dockets"]))
        with self.assertRaises(PermissionError):
            self.engine.list_agent_dockets(agent_token=self.tokens["reviewer"],body_id="global")
        with self.assertRaises(ValueError):
            self.engine.list_agent_dockets(agent_token=self.tokens["voter"],body_id="global",limit=True)

    def test_governance_rejects_malformed_owner_only_and_transition_fields(self):
        with self.assertRaises(ValueError):
            self.engine.create_docket(agent_token=self.tokens["author"],docket_id="bad-owner-flag",
                body_id="global",title="Bad flag",question="Must reject nonboolean",
                evidence_refs=["evidence:bad"],requires_owner="false")
        with self.assertRaises(ValueError):
            self.engine.suspend_docket(agent_token=self.tokens["chair"],
                docket_id="missing",reason_ref={"not":"text"})
        with self.assertRaises(ValueError):
            self.engine.revoke_seat(owner_token=self.owner_token,
                seat_id="seat-author",reason_ref={"not":"text"})
        with self.assertRaises(ValueError):
            self.engine.appoint_seat(owner_token=self.owner_token,seat_id="bad-scope",
                body_id="global",agent_id="author",seat_type="member",voting=True,
                appointment_ref="appointment:evidence",scope=[])


    def test_rejects_split_ledger_database(self):
        with self.assertRaisesRegex(ValueError, "share one database"):
            InstitutionalGovernanceEngine(
                self.root / "other.db", self.ledger, chamber_config=self.chambers,
                agent_config=self.agents, owner_sessions=self.owner,
                runtime_sessions=self.runtime, owner_id="FGT",
            )

    def test_seat_and_docket_domain_writes_roll_back_when_audit_append_fails(self):
        with patch.object(self.ledger, "append_in_transaction", side_effect=RuntimeError("ledger failure")):
            with self.assertRaises(RuntimeError):
                self.engine.appoint_seat(owner_token=self.owner_token, seat_id="seat-rollback",
                    body_id="global", agent_id="reviewer", seat_type="member", voting=True,
                    appointment_ref="appointment:rollback")
        with sqlite3.connect(self.db) as db:
            self.assertEqual(0, db.execute("SELECT COUNT(*) FROM governance_seats WHERE seat_id='seat-rollback'").fetchone()[0])

        with patch.object(self.ledger, "append_in_transaction", side_effect=RuntimeError("ledger failure")):
            with self.assertRaises(RuntimeError):
                self.engine.revoke_seat(owner_token=self.owner_token, seat_id="seat-voter",
                    reason_ref="revocation:rollback")
        with sqlite3.connect(self.db) as db:
            self.assertEqual(1, db.execute("SELECT active FROM governance_seats WHERE seat_id='seat-voter'").fetchone()[0])

        with patch.object(self.ledger, "append_in_transaction", side_effect=RuntimeError("ledger failure")):
            with self.assertRaises(RuntimeError):
                self.engine.create_docket(agent_token=self.tokens["author"], docket_id="docket-rollback-create",
                    body_id="global", title="Rollback", question="Rollback?", evidence_refs=["evidence:rollback"])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(0, db.execute("SELECT COUNT(*) FROM governance_dockets WHERE docket_id='docket-rollback-create'").fetchone()[0])

        self.engine.create_docket(agent_token=self.tokens["author"], docket_id="docket-rollback-convene",
            body_id="global", title="Convene rollback", question="Convene?", evidence_refs=["evidence:1"])
        with patch.object(self.ledger, "append_in_transaction", side_effect=RuntimeError("ledger failure")):
            with self.assertRaises(RuntimeError):
                self.engine.convene(agent_token=self.tokens["chair"], docket_id="docket-rollback-convene")
        with sqlite3.connect(self.db) as db:
            self.assertEqual("DRAFT", db.execute("SELECT status FROM governance_dockets WHERE docket_id='docket-rollback-convene'").fetchone()[0])

        self.engine.create_docket(agent_token=self.tokens["author"], docket_id="docket-rollback-attend",
            body_id="global", title="Attendance rollback", question="Attend?", evidence_refs=["evidence:1"])
        self.engine.convene(agent_token=self.tokens["chair"], docket_id="docket-rollback-attend")
        with patch.object(self.ledger, "append_in_transaction", side_effect=RuntimeError("ledger failure")):
            with self.assertRaises(RuntimeError):
                self.engine.attend(agent_token=self.tokens["voter"], docket_id="docket-rollback-attend")
        with sqlite3.connect(self.db) as db:
            self.assertEqual(0, db.execute("SELECT COUNT(*) FROM governance_attendance WHERE docket_id='docket-rollback-attend' AND seat_id='seat-voter'").fetchone()[0])

        self.engine.create_docket(agent_token=self.tokens["author"], docket_id="docket-rollback-suspend",
            body_id="global", title="Suspend rollback", question="Suspend?", evidence_refs=["evidence:1"])
        self.engine.convene(agent_token=self.tokens["chair"], docket_id="docket-rollback-suspend")
        with patch.object(self.ledger, "append_in_transaction", side_effect=RuntimeError("ledger failure")):
            with self.assertRaises(RuntimeError):
                self.engine.suspend_docket(agent_token=self.tokens["chair"], docket_id="docket-rollback-suspend",
                    reason_ref="suspend:rollback")
        with sqlite3.connect(self.db) as db:
            self.assertEqual("CONVENED", db.execute("SELECT status FROM governance_dockets WHERE docket_id='docket-rollback-suspend'").fetchone()[0])

        self._open_docket()
        with patch.object(self.ledger, "append_in_transaction", side_effect=RuntimeError("ledger failure")):
            with self.assertRaises(RuntimeError):
                self.engine.submit_amendment(agent_token=self.tokens["voter"], docket_id="docket-1",
                    motion_id="motion-1", amendment_id="amendment-rollback",
                    text="Rollback amendment", evidence_refs=["evidence:amendment"])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(0, db.execute("SELECT COUNT(*) FROM governance_amendments WHERE amendment_id='amendment-rollback'").fetchone()[0])


    def test_all_governance_mutation_auth_is_bound_to_write_transaction(self):
        source = (Path(__file__).resolve().parents[1] / "src" / "wi" /
                  "institutional_governance.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        expected = {
            "appoint_seat", "revoke_seat", "create_docket", "convene", "attend",
            "suspend_docket", "submit_amendment", "recuse", "submit_motion", "vote",
            "close_docket", "ratify_resolution", "invalidate_owner_ratification",
            "append_decision_context", "link_implementation",
            "review_implementation", "append_decision_outcome",
        }
        functions = {
            node.name: node for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        self.assertTrue(expected.issubset(functions))
        for name in sorted(expected):
            calls = [node for node in ast.walk(functions[name]) if isinstance(node, ast.Call)]
            has_write_lock = any(
                isinstance(call.func, ast.Attribute) and call.func.attr == "execute"
                and call.args and isinstance(call.args[0], ast.Constant)
                and isinstance(call.args[0].value, str)
                and call.args[0].value.strip().upper() == "BEGIN IMMEDIATE"
                for call in calls
            )
            has_transactional_event = any(
                isinstance(call.func, ast.Attribute)
                and call.func.attr == "append_in_transaction"
                for call in calls
            )
            has_connection_bound_auth = any(
                isinstance(call.func, ast.Attribute)
                and call.func.attr in {"_owner", "_agent", "verify"}
                and any(keyword.arg == "_connection"
                        and isinstance(keyword.value, ast.Name)
                        and keyword.value.id == "db"
                        for keyword in call.keywords)
                for call in calls
            )
            self.assertTrue(has_write_lock, name)
            self.assertTrue(has_transactional_event, name)
            self.assertTrue(has_connection_bound_auth, name)




    def test_owner_governance_reads_verify_session_inside_read_transaction(self):
        self._open_docket()
        original=self.owner.verify
        calls=[]
        def verify_in_transaction(value,*,_connection=None):
            self.assertIsNotNone(_connection)
            self.assertTrue(_connection.in_transaction)
            calls.append(True)
            return original(value,_connection=_connection)
        self.owner.verify=verify_in_transaction
        try:
            self.engine.list_decision_journal(owner_token=self.owner_token,docket_id="docket-1")
            self.engine.list_dockets(owner_token=self.owner_token,limit=10)
            self.engine.get_docket(owner_token=self.owner_token,docket_id="docket-1")
            self.engine.list_bodies(owner_token=self.owner_token)
            self.engine.list_seats("global",owner_token=self.owner_token)
        finally:
            self.owner.verify=original
        self.assertEqual(len(calls),5)

    def test_revoked_owner_cannot_read_governance_projections(self):
        self._open_docket()
        token=self.owner.issue()
        self.owner.revoke(token)
        operations=(
            lambda:self.engine.list_decision_journal(owner_token=token,docket_id="docket-1"),
            lambda:self.engine.list_dockets(owner_token=token,limit=10),
            lambda:self.engine.get_docket(owner_token=token,docket_id="docket-1"),
            lambda:self.engine.list_bodies(owner_token=token),
            lambda:self.engine.list_seats("global",owner_token=token),
        )
        for operation in operations:
            with self.subTest(operation=operation),self.assertRaises(PermissionError):
                operation()

if __name__ == "__main__":
    unittest.main()
