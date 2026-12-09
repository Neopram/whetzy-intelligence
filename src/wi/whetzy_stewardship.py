"""Evidence-led Whetzy product improvement proposal pipeline.

This service creates controlled proposals only. It never writes to the Whetzy repository,
publishes curriculum, changes paywalls, merges code or deploys production releases.
"""
from __future__ import annotations
from contextlib import closing

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any

from .ledger import EventLedger, canonical_json, utc_now

PROPOSAL_TYPES = {
    "curriculum_expansion", "lesson_correction", "new_examples", "new_exercises",
    "skill_prerequisite_change", "question_quality", "interface_improvement",
    "accessibility", "new_feature", "performance_reliability", "technology_adoption",
    "pricing_experiment", "onboarding_experiment", "marketing_asset",
}
STAGES = {
    "PROPOSED": {"EVIDENCE_REVIEW", "PARKED", "REJECTED"},
    "EVIDENCE_REVIEW": {"SPECIFIED", "PARKED", "REJECTED"},
    "SPECIFIED": {"SANDBOX_VALIDATION", "PARKED", "REJECTED"},
    "SANDBOX_VALIDATION": {"INDEPENDENT_REVIEW", "PARKED", "REJECTED"},
    "INDEPENDENT_REVIEW": {"OWNER_DECISION", "SPECIFIED", "PARKED", "REJECTED"},
    "OWNER_DECISION": {"OWNER_APPROVED_FOR_ISOLATED_IMPLEMENTATION", "SPECIFIED", "PARKED", "REJECTED"},
    "OWNER_APPROVED_FOR_ISOLATED_IMPLEMENTATION": {"IMPLEMENTATION_PROPOSED", "PARKED"},
    "IMPLEMENTATION_PROPOSED": {"RELEASE_REVIEW", "PARKED"},
    "RELEASE_REVIEW": {"RELEASE_APPROVED", "IMPLEMENTATION_PROPOSED", "PARKED"},
    "RELEASE_APPROVED": set(), "REJECTED": set(), "PARKED": set(),
}
RISK_LEVELS = {"R0", "R1", "R2", "R3", "R4"}


def _required(value: Any, name: str, limit: int = 3000) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{name} must be a non-empty string up to {limit} characters")
    return value.strip()


def _refs(value: list[str], name: str = "evidence_refs") -> list[str]:
    if not isinstance(value, list) or not value or any(
        not isinstance(item, str) or not item.strip() or len(item) > 300 for item in value
    ):
        raise ValueError(f"{name} must contain non-empty artifact references")
    return list(dict.fromkeys(item.strip() for item in value))


class WhetzyStewardship:
    """Persist product-improvement hypotheses and owner-bound approvals."""

    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str | None):
        if owner_id is not None and (not isinstance(owner_id, str) or not owner_id.strip()):
            raise ValueError("owner_id must be a non-empty string when configured")
        self.database, self.ledger, self.owner_id = str(Path(database).resolve()), ledger, owner_id
        if Path(self.database).resolve() != Path(self.ledger.database).resolve():
            raise ValueError("WhetzyStewardship and EventLedger must share one canonical database")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS whetzy_improvement_proposals(
                proposal_id TEXT PRIMARY KEY, proposal_type TEXT NOT NULL, product_area TEXT NOT NULL,
                title TEXT NOT NULL, problem TEXT NOT NULL, hypothesis TEXT NOT NULL,
                evidence_refs_json TEXT NOT NULL, learner_impact TEXT NOT NULL,
                business_impact TEXT NOT NULL, guardrails_json TEXT NOT NULL,
                risk_level TEXT NOT NULL, effort_estimate TEXT NOT NULL,
                test_plan TEXT NOT NULL, rollback_plan TEXT NOT NULL,
                independent_reviewer TEXT NOT NULL, stage TEXT NOT NULL,
                created_by TEXT NOT NULL, design_ref TEXT, sandbox_evidence_json TEXT,
                audit_ref TEXT, audit_decision TEXT, approval_ref TEXT, approval_digest TEXT,
                implementation_ref TEXT, release_audit_ref TEXT, release_approval_ref TEXT,
                created_at TEXT NOT NULL, updated_at TEXT NOT NULL
            )""")

    def _connect(self):
        db = sqlite3.connect(self.database, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    def create(self, *, proposal_id: str, proposal_type: str, product_area: str,
               title: str, problem: str, hypothesis: str, evidence_refs: list[str],
               learner_impact: str, business_impact: str, guardrails: list[str],
               risk_level: str, effort_estimate: str, test_plan: str, rollback_plan: str,
               independent_reviewer: str, created_by: str) -> dict[str, Any]:
        if proposal_type not in PROPOSAL_TYPES:
            raise ValueError("Unsupported Whetzy proposal type")
        if risk_level not in RISK_LEVELS:
            raise ValueError("Unsupported risk level")
        fields = {
            "proposal_id":proposal_id,"product_area":product_area,"title":title,"problem":problem,
            "hypothesis":hypothesis,"learner_impact":learner_impact,"business_impact":business_impact,
            "effort_estimate":effort_estimate,"test_plan":test_plan,"rollback_plan":rollback_plan,
            "independent_reviewer":independent_reviewer,"created_by":created_by,
        }
        fields = {key:_required(value,key,2000) for key,value in fields.items()}
        if fields["independent_reviewer"] == fields["created_by"]:
            raise ValueError("Independent reviewer must differ from proposal author")
        refs = _refs(evidence_refs)
        guards = _refs(guardrails,"guardrails")
        now = utc_now()
        with self._connect() as db:
            db.execute("""INSERT INTO whetzy_improvement_proposals(
                proposal_id,proposal_type,product_area,title,problem,hypothesis,evidence_refs_json,
                learner_impact,business_impact,guardrails_json,risk_level,effort_estimate,
                test_plan,rollback_plan,independent_reviewer,stage,created_by,created_at,updated_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'PROPOSED',?,?,?)""",
                (fields["proposal_id"],proposal_type,fields["product_area"],fields["title"],
                 fields["problem"],fields["hypothesis"],canonical_json(refs),
                 fields["learner_impact"],fields["business_impact"],canonical_json(guards),
                 risk_level,fields["effort_estimate"],fields["test_plan"],fields["rollback_plan"],
                 fields["independent_reviewer"],fields["created_by"],now,now))
            event=self.ledger.append_in_transaction(db,actor_id=fields["created_by"],actor_version="research",
                domain="WHETZY",event_type="whetzy.improvement.proposed",
                aggregate_id=fields["proposal_id"],correlation_id=fields["proposal_id"],
                payload={"proposal_type":proposal_type,"product_area":fields["product_area"],
                    "risk_level":risk_level,"evidence_refs":refs})
        return self.get(fields["proposal_id"]) | {"event_id":event.event_id}

    def get(self, proposal_id: str) -> dict[str, Any]:
        with self._connect() as db:
            row=db.execute("SELECT * FROM whetzy_improvement_proposals WHERE proposal_id=?",
                           (proposal_id,)).fetchone()
        if row is None: raise KeyError(proposal_id)
        result=dict(row)
        result["evidence_refs"]=json.loads(result.pop("evidence_refs_json"))
        result["guardrails"]=json.loads(result.pop("guardrails_json"))
        if result["sandbox_evidence_json"] is not None:
            result["sandbox_evidence"]=json.loads(result.pop("sandbox_evidence_json"))
        else:
            result.pop("sandbox_evidence_json")
        return result

    def list(self, *, stage: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        if not 1 <= limit <= 1000: raise ValueError("limit must be between 1 and 1000")
        with self._connect() as db:
            if stage:
                rows=db.execute("SELECT proposal_id FROM whetzy_improvement_proposals WHERE stage=? ORDER BY updated_at DESC LIMIT ?",
                                (stage,limit)).fetchall()
            else:
                rows=db.execute("SELECT proposal_id FROM whetzy_improvement_proposals ORDER BY updated_at DESC LIMIT ?",
                                (limit,)).fetchall()
        return [self.get(row["proposal_id"]) for row in rows]

    def transition(self, proposal_id: str, target: str, *, actor_id: str) -> dict[str, Any]:
        record = self.get(proposal_id)
        if target not in STAGES.get(record["stage"], set()):
            raise ValueError(f"Invalid Whetzy proposal transition: {record['stage']} -> {target}")
        if target == "SPECIFIED" and not record["design_ref"]:
            raise ValueError("A design artifact is required before specification is accepted")
        if target == "INDEPENDENT_REVIEW" and not record["sandbox_evidence"]:
            raise ValueError("Sandbox evidence is required before independent review")
        if target == "OWNER_DECISION" and record["audit_decision"] != "PASS":
            raise PermissionError("Independent PASS review is required before Owner decision")
        now = utc_now()
        with self._connect() as db:
            db.execute("UPDATE whetzy_improvement_proposals SET stage=?,updated_at=? WHERE proposal_id=?",
                       (target,now,proposal_id))
            self.ledger.append_in_transaction(db,actor_id=actor_id,actor_version="unknown",domain="WHETZY",
                event_type="whetzy.improvement.stage_changed",aggregate_id=proposal_id,
                correlation_id=proposal_id,payload={"from":record["stage"],"to":target})
        return self.get(proposal_id)

    def summary(self) -> dict[str, int]:
        with self._connect() as db:
            total = db.execute("SELECT COUNT(*) FROM whetzy_improvement_proposals").fetchone()[0]
            proposed = db.execute("SELECT COUNT(*) FROM whetzy_improvement_proposals WHERE stage='PROPOSED'").fetchone()[0]
            review = db.execute("SELECT COUNT(*) FROM whetzy_improvement_proposals WHERE stage IN ('INDEPENDENT_REVIEW','RELEASE_REVIEW')").fetchone()[0]
            owner = db.execute("SELECT COUNT(*) FROM whetzy_improvement_proposals WHERE stage='OWNER_DECISION'").fetchone()[0]
            approved = db.execute("SELECT COUNT(*) FROM whetzy_improvement_proposals WHERE stage='OWNER_APPROVED_FOR_ISOLATED_IMPLEMENTATION'").fetchone()[0]
        return {"total":total,"proposed":proposed,"awaiting_independent_review":review,
                "awaiting_owner_decision":owner,"approved_for_isolated_implementation":approved}

    def attach_design(self, *, proposal_id: str, design_ref: str, actor_id: str) -> dict[str, Any]:
        record=self.get(proposal_id)
        if record["stage"] != "EVIDENCE_REVIEW":
            raise ValueError("Design artifact requires EVIDENCE_REVIEW stage")
        design_ref=_required(design_ref,"design_ref",500)
        now=utc_now()
        with self._connect() as db:
            db.execute("UPDATE whetzy_improvement_proposals SET design_ref=?,updated_at=? WHERE proposal_id=?",
                       (design_ref,now,proposal_id))
            self.ledger.append_in_transaction(db,actor_id=actor_id,actor_version="unknown",domain="WHETZY",
                event_type="whetzy.improvement.design_attached",aggregate_id=proposal_id,
                correlation_id=proposal_id,payload={"design_ref":design_ref})
        return self.get(proposal_id)

    def attach_sandbox_evidence(self, *, proposal_id: str, evidence_refs: list[str],
                                test_summary: str, actor_id: str) -> dict[str, Any]:
        record=self.get(proposal_id)
        if record["stage"] != "SANDBOX_VALIDATION":
            raise ValueError("Sandbox evidence requires SANDBOX_VALIDATION stage")
        refs=_refs(evidence_refs)
        summary=_required(test_summary,"test_summary",2000)
        now=utc_now()
        with self._connect() as db:
            db.execute("UPDATE whetzy_improvement_proposals SET sandbox_evidence_json=?,updated_at=? WHERE proposal_id=?",
                       (canonical_json({"evidence_refs":refs,"test_summary":summary}),now,proposal_id))
            self.ledger.append_in_transaction(db,actor_id=actor_id,actor_version="unknown",domain="WHETZY",
                event_type="whetzy.improvement.sandbox_evidence_attached",aggregate_id=proposal_id,
                correlation_id=proposal_id,payload={"evidence_refs":refs,"test_summary":summary})
        return self.get(proposal_id)

    def record_independent_review(self, *, proposal_id: str, decision: str,
                                  audit_ref: str, reviewer_id: str, actor_id: str) -> dict[str, Any]:
        record=self.get(proposal_id)
        if record["stage"] != "INDEPENDENT_REVIEW":
            raise ValueError("Proposal is not awaiting independent review")
        if actor_id != reviewer_id or reviewer_id != record["independent_reviewer"] or reviewer_id == record["created_by"]:
            raise PermissionError("Authenticated actor must be the designated independent reviewer")
        if decision not in {"PASS","REVISE","FAIL"}:
            raise ValueError("Review decision must be PASS, REVISE or FAIL")
        audit_ref=_required(audit_ref,"audit_ref",500)
        now=utc_now()
        next_stage={"PASS":"OWNER_DECISION","REVISE":"SPECIFIED","FAIL":"REJECTED"}[decision]
        with self._connect() as db:
            db.execute("""UPDATE whetzy_improvement_proposals SET audit_ref=?,audit_decision=?,
                stage=?,updated_at=? WHERE proposal_id=?""",
                (audit_ref,decision,next_stage,now,proposal_id))
            self.ledger.append_in_transaction(db,actor_id=reviewer_id,actor_version="auditor",domain="WHETZY-AUDIT",
                event_type="whetzy.improvement.independent_reviewed",aggregate_id=proposal_id,
                correlation_id=proposal_id,payload={"decision":decision,"audit_ref":audit_ref})
        return self.get(proposal_id)

    def owner_decide(self, *, proposal_id: str, decision: str, approval_ref: str,
                     actor_id: str) -> dict[str, Any]:
        if self.owner_id is None or actor_id != self.owner_id:
            raise PermissionError("Owner identity is not configured or actor is not the Owner")
        record=self.get(proposal_id)
        if record["stage"] != "OWNER_DECISION" or record["audit_decision"] != "PASS":
            raise PermissionError("An independent PASS review is required before Owner decision")
        if decision not in {"APPROVE_ISOLATED_IMPLEMENTATION","REJECT","PARK"}:
            raise ValueError("Unsupported Owner decision")
        approval_ref=_required(approval_ref,"approval_ref",500)
        digest=hashlib.sha256(canonical_json({
            "proposal_id":proposal_id,"proposal_type":record["proposal_type"],
            "hypothesis":record["hypothesis"],"evidence_refs":record["evidence_refs"],
            "design_ref":record["design_ref"],"sandbox_evidence":record["sandbox_evidence"],
            "audit_ref":record["audit_ref"],"decision":decision
        }).encode("utf-8")).hexdigest()
        stage={"APPROVE_ISOLATED_IMPLEMENTATION":"OWNER_APPROVED_FOR_ISOLATED_IMPLEMENTATION",
               "REJECT":"REJECTED","PARK":"PARKED"}[decision]
        with self._connect() as db:
            db.execute("""UPDATE whetzy_improvement_proposals SET stage=?,approval_ref=?,
                approval_digest=?,updated_at=? WHERE proposal_id=?""",
                (stage,approval_ref,digest,utc_now(),proposal_id))
            self.ledger.append_in_transaction(db,actor_id=actor_id,actor_version="owner",domain="WHETZY",
                event_type="whetzy.improvement.owner_decided",aggregate_id=proposal_id,
                correlation_id=proposal_id,payload={"decision":decision,"approval_ref":approval_ref,
                    "action_digest":digest})
        return self.get(proposal_id)

    def attach_implementation(self, *, proposal_id: str, implementation_ref: str,
                              actor_id: str) -> dict[str, Any]:
        record=self.get(proposal_id)
        if record["stage"] != "OWNER_APPROVED_FOR_ISOLATED_IMPLEMENTATION":
            raise PermissionError("Owner approval is required before an implementation artifact is linked")
        implementation_ref=_required(implementation_ref,"implementation_ref",500)
        with self._connect() as db:
            db.execute("""UPDATE whetzy_improvement_proposals SET implementation_ref=?,
                stage='IMPLEMENTATION_PROPOSED',updated_at=? WHERE proposal_id=?""",
                (implementation_ref,utc_now(),proposal_id))
            self.ledger.append_in_transaction(db,actor_id=actor_id,actor_version="unknown",domain="WHETZY",
                event_type="whetzy.improvement.implementation_proposed",aggregate_id=proposal_id,
                correlation_id=proposal_id,payload={"implementation_ref":implementation_ref,
                    "owner_approval_digest":record["approval_digest"]})
        return self.get(proposal_id)

    def record_release_review(self, *, proposal_id: str, decision: str, audit_ref: str,
                              reviewer_id: str, actor_id: str) -> dict[str, Any]:
        record=self.get(proposal_id)
        if record["stage"] != "RELEASE_REVIEW":
            raise ValueError("Proposal is not awaiting release review")
        if actor_id != reviewer_id or reviewer_id != record["independent_reviewer"] or reviewer_id == record["created_by"]:
            raise PermissionError("Authenticated designated independent reviewer is required")
        if decision not in {"PASS","REVISE","FAIL"}:
            raise ValueError("Unsupported release review decision")
        audit_ref=_required(audit_ref,"audit_ref",500)
        stage={"PASS":"RELEASE_REVIEW","REVISE":"IMPLEMENTATION_PROPOSED","FAIL":"REJECTED"}[decision]
        if decision=="PASS":
            # A passing audit only keeps the proposal in RELEASE_REVIEW; Owner must separately authorize.
            stage="RELEASE_REVIEW"
        with self._connect() as db:
            db.execute("UPDATE whetzy_improvement_proposals SET release_audit_ref=?,stage=?,updated_at=? WHERE proposal_id=?",
                       (audit_ref,stage,utc_now(),proposal_id))
            self.ledger.append_in_transaction(db,actor_id=reviewer_id,actor_version="auditor",domain="WHETZY-AUDIT",
                event_type="whetzy.improvement.release_reviewed",aggregate_id=proposal_id,
                correlation_id=proposal_id,payload={"decision":decision,"audit_ref":audit_ref})
        return self.get(proposal_id)

    def approve_release(self, *, proposal_id: str, release_approval_ref: str, actor_id: str) -> dict[str, Any]:
        if actor_id != self.owner_id:
            raise PermissionError("Only the Owner can approve a Whetzy production release")
        record=self.get(proposal_id)
        if record["stage"] != "RELEASE_REVIEW" or not record["release_audit_ref"]:
            raise PermissionError("Independent release review evidence is required")
        approval=_required(release_approval_ref,"release_approval_ref",500)
        with self._connect() as db:
            db.execute("""UPDATE whetzy_improvement_proposals SET stage='RELEASE_APPROVED',
                release_approval_ref=?,updated_at=? WHERE proposal_id=?""",
                (approval,utc_now(),proposal_id))
            self.ledger.append_in_transaction(db,actor_id=actor_id,actor_version="owner",domain="WHETZY",
                event_type="whetzy.improvement.release_approved",aggregate_id=proposal_id,
                correlation_id=proposal_id,payload={"release_approval_ref":approval,
                    "implementation_ref":record["implementation_ref"]})
        return self.get(proposal_id)
