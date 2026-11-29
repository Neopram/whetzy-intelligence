import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.jarvis_mission_contracts import JarvisMissionContractService, JarvisMissionContractError
from wi.ledger import EventLedger, canonical_json


class FakeCoordination:
    owner_id = "FGT"

    def __init__(self, database, ledger):
        self.database = str(database)
        self.ledger = ledger
        self.tokens = {
            "owner-token": {"actor_id": "FGT", "role": "OWNER"},
            "agent-token": {"actor_id": "research-agent", "role": "AGENT"},
        }

    def _principal(self, token):
        if token not in self.tokens:
            raise PermissionError("invalid coordination token")
        return self.tokens[token]


class FakeExecutiveAuthority:
    owner_id = "FGT"

    def __init__(self, database, allowed=True):
        self.database = str(database)
        self.allowed = allowed
        self.calls = []

    def authorize(self, **kwargs):
        self.calls.append(kwargs)
        return {
            "principal_id": "JARVIS", "owner_id": "FGT",
            "action": kwargs["action"], "scope": kwargs["scope"],
            "target_id": kwargs["target_id"], "allowed": self.allowed,
            "execution_performed": False, "authority_granted": False,
        }


class JarvisMissionContractServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "wi.sqlite3"
        with sqlite3.connect(self.database) as db:
            db.execute("""CREATE TABLE coordination_messages(
                message_id TEXT PRIMARY KEY, correlation_id TEXT NOT NULL,
                sender_id TEXT NOT NULL, recipient_id TEXT NOT NULL,
                message_type TEXT NOT NULL, priority TEXT NOT NULL,
                subject TEXT NOT NULL, body TEXT NOT NULL, evidence_json TEXT NOT NULL,
                payload_digest TEXT)""")
        self.ledger = EventLedger(str(self.database))
        self.coordination = FakeCoordination(self.database, self.ledger)
        self.authority = FakeExecutiveAuthority(self.database)
        self.service = JarvisMissionContractService(
            coordination=self.coordination, executive_authority=self.authority, owner_id="FGT"
        )
        self._insert_founder_message()

    def tearDown(self):
        self.temp.cleanup()

    def _insert_founder_message(self):
        payload = {
            "correlation_id": "thread-founder-1",
            "sender_id": "FGT", "recipient_id": "JARVIS",
            "message_type": "MESSAGE", "priority": "HIGH",
            "subject": "Prepare a business opportunity mission",
            "body": "Research five zero-cost business opportunities; do not contact customers.",
            "evidence_refs": ["evidence:founder-request"],
        }
        digest = hashlib.sha256(canonical_json(payload).encode("utf-8")).hexdigest()
        with sqlite3.connect(self.database) as db:
            db.execute("""INSERT OR REPLACE INTO coordination_messages
                (message_id,correlation_id,sender_id,recipient_id,message_type,priority,
                 subject,body,evidence_json,payload_digest)
                VALUES(?,?,?,?,?,?,?,?,?,?)""",
                ("founder-request-1", payload["correlation_id"], payload["sender_id"],
                 payload["recipient_id"], payload["message_type"], payload["priority"],
                 payload["subject"], payload["body"], json.dumps(payload["evidence_refs"]), digest))
        self.ledger.append(actor_id="FGT",actor_version="owner-session-v1",domain="coordination",
            event_type="coordination.message_sent",aggregate_id="founder-request-1",
            correlation_id=payload["correlation_id"],payload={
                "recipient_id":payload["recipient_id"],"message_type":payload["message_type"],
                "priority":payload["priority"],"subject":payload["subject"],
                "evidence_count":len(payload["evidence_refs"]),"payload_digest":digest})

    def proposal(self, **overrides):
        data = {
            "title": "Research business opportunities",
            "objective": "Compare five zero-cost opportunities and recommend a reversible pilot.",
            "department": "business-intelligence",
            "compartment": "BUSINESS",
            "scope_in": ["Public market research", "Feasibility analysis"],
            "scope_out": ["Customer outreach", "Paid advertising", "Financial transactions"],
            "deliverables": [{
                "deliverable_id": "opportunity-report",
                "artifact_type": "document",
                "description": "Decision-ready report",
                "acceptance_criteria": ["Five opportunities compared", "Sources and caveats included"],
            }],
            "acceptance_tests": ["Source verification", "Independent review"],
            "data_classification": "PUBLIC",
            "risk_level": "R1",
            "autonomy_tier": "T2",
            "allowed_tools": ["public-web-search"],
            "prohibited_actions": ["No external contact"],
            "resource_limits": {},
            "created_at": "2026-11-29T12:00:00Z",
        }
        data.update(overrides)
        return data

    def test_owner_request_produces_deterministic_non_dispatching_contract(self):
        first = self.service.prepare(owner_token="owner-token",
            founder_request_id="founder-request-1", proposal=self.proposal())
        second = self.service.prepare(owner_token="owner-token",
            founder_request_id="founder-request-1", proposal=self.proposal())
        contract = first["contract"]
        self.assertEqual(contract["status"], "READY_FOR_OWNER_REVIEW")
        self.assertEqual(contract["contract_digest"], second["contract"]["contract_digest"])
        self.assertEqual(contract["mission_id"], second["contract"]["mission_id"])
        alternate = self.service.prepare(owner_token="owner-token",
            founder_request_id="founder-request-1",
            proposal=self.proposal(title="A revised research scope"))
        self.assertNotEqual(contract["mission_id"], alternate["contract"]["mission_id"])
        self.assertEqual(contract["founder_request"]["request_sha256"],
            second["contract"]["founder_request"]["request_sha256"])
        self.assertNotIn("body", contract["founder_request"])
        self.assertTrue(contract["founder_request"]["source_verified"])
        self.assertEqual(contract["founder_request"]["source_verification"],
            "OWNER_SESSION_COORDINATION_ROW_AND_EVENTLEDGER_HASH_CHAIN")
        self.assertFalse(first["dispatch_permitted"])
        self.assertFalse(first["mission_persisted"])
        self.assertFalse(contract["dispatch_permitted"])
        self.assertEqual(contract["authorization_effect"], "NONE")
        self.assertEqual(self.authority.calls[-1]["action"], "DRAFT_PLAN")
        self.assertEqual(self.authority.calls[-1]["scope"], "PREPARE")
        self.assertEqual(self.authority.calls[-1]["context"]["contract_digest"],
            contract["contract_digest"])

    def test_positive_eur_spend_returns_hold_and_never_dispatches(self):
        result = self.service.prepare(owner_token="owner-token",
            founder_request_id="founder-request-1",
            proposal=self.proposal(resource_limits={"max_eur_spend": 0.001}))
        self.assertEqual(result["contract"]["status"], "HOLD_FOR_CLARIFICATION")
        self.assertIn("NON_ZERO_EUR_BUDGET_REQUIRES_SEPARATE_OWNER_APPROVAL",
            result["contract"]["hold_reasons"])
        self.assertFalse(result["dispatch_permitted"])

    def test_non_owner_and_non_founder_source_message_are_rejected(self):
        with self.assertRaises(PermissionError):
            self.service.prepare(owner_token="agent-token",
                founder_request_id="founder-request-1", proposal=self.proposal())
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE coordination_messages SET sender_id='research-agent' WHERE message_id=?",
                ("founder-request-1",))
        with self.assertRaises(PermissionError):
            self.service.prepare(owner_token="owner-token",
                founder_request_id="founder-request-1", proposal=self.proposal())

    def test_missing_or_mismatched_append_only_source_event_fails_closed(self):
        self.ledger.append(actor_id="FGT",actor_version="owner-session-v1",domain="coordination",
            event_type="coordination.message_sent",aggregate_id="founder-request-1",
            correlation_id="thread-founder-1",payload={"payload_digest":"a"*64})
        with self.assertRaisesRegex(JarvisMissionContractError, "append-only CoordinationFabric ledger"):
            self.service.prepare(owner_token="owner-token",
                founder_request_id="founder-request-1",proposal=self.proposal())

    def test_non_jarvis_recipient_source_is_rejected(self):
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE coordination_messages SET recipient_id='research-agent' WHERE message_id=?",
                ("founder-request-1",))
        with self.assertRaisesRegex(JarvisMissionContractError, "addressed to JARVIS"):
            self.service.prepare(owner_token="owner-token",
                founder_request_id="founder-request-1",proposal=self.proposal())

    def test_source_row_digest_must_match_append_only_event_digest(self):
        proposal = self.proposal()
        stored = {
            "correlation_id": "thread-founder-1",
            "sender_id": "FGT", "recipient_id": "JARVIS",
            "message_type": "MESSAGE", "priority": "HIGH",
            "subject": "Prepare a business opportunity mission",
            "body": "Changed body whose row digest no longer matches original ledger event.",
            "evidence_refs": ["evidence:founder-request"],
        }
        digest = hashlib.sha256(canonical_json(stored).encode("utf-8")).hexdigest()
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE coordination_messages SET body=?,payload_digest=? WHERE message_id=?",
                (stored["body"],digest,"founder-request-1"))
        with self.assertRaisesRegex(JarvisMissionContractError,
                "does not match the append-only CoordinationFabric ledger"):
            self.service.prepare(owner_token="owner-token",
                founder_request_id="founder-request-1",proposal=proposal)

    def test_missing_source_and_changed_stored_body_are_rejected(self):
        with self.assertRaises(KeyError):
            self.service.prepare(owner_token="owner-token",
                founder_request_id="unknown-message", proposal=self.proposal())
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE coordination_messages SET body='tampered' WHERE message_id=?",
                ("founder-request-1",))
        with self.assertRaisesRegex(JarvisMissionContractError, "digest failed"):
            self.service.prepare(owner_token="owner-token",
                founder_request_id="founder-request-1", proposal=self.proposal())

    def test_malformed_founder_evidence_metadata_fails_closed(self):
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE coordination_messages SET evidence_json=? WHERE message_id=?",
                ('{"not":"a list"}',"founder-request-1"))
            db.execute("UPDATE coordination_messages SET payload_digest=NULL WHERE message_id=?",
                ("founder-request-1",))
        with self.assertRaisesRegex(JarvisMissionContractError, "evidence references are malformed"):
            self.service.prepare(owner_token="owner-token",
                founder_request_id="founder-request-1",proposal=self.proposal())

    def test_missing_required_proposal_field_returns_validation_error(self):
        proposal = self.proposal()
        proposal.pop("created_at")
        with self.assertRaisesRegex(ValueError, "missing required fields"):
            self.service.prepare(owner_token="owner-token",
                founder_request_id="founder-request-1", proposal=proposal)

    def test_tampered_event_ledger_chain_fails_closed(self):
        with sqlite3.connect(self.database) as db:
            db.execute("UPDATE ledger_events SET payload_json=? WHERE event_type=?",
                ('{"payload_digest":"' + ("f" * 64) + '"}', "coordination.message_sent"))
        with self.assertRaisesRegex(JarvisMissionContractError, "EventLedger chain failed"):
            self.service.prepare(owner_token="owner-token",
                founder_request_id="founder-request-1", proposal=self.proposal())

    def test_client_cannot_supply_request_hash_or_unrecognized_fields(self):
        proposal = self.proposal()
        proposal["founder_request_sha256"] = "a" * 64
        with self.assertRaisesRegex(ValueError, "only structured"):
            self.service.prepare(owner_token="owner-token",
                founder_request_id="founder-request-1", proposal=proposal)

    def test_authority_default_deny_stops_contract_return(self):
        self.authority.allowed = False
        with self.assertRaises(PermissionError):
            self.service.prepare(owner_token="owner-token",
                founder_request_id="founder-request-1", proposal=self.proposal())

    def test_service_rejects_split_database(self):
        other = Path(self.temp.name) / "other.sqlite3"
        authority = FakeExecutiveAuthority(other)
        with self.assertRaisesRegex(ValueError, "share one canonical database"):
            JarvisMissionContractService(coordination=self.coordination,
                executive_authority=authority, owner_id="FGT")


    def test_mission_contract_rejects_overlapping_included_and_excluded_scope(self):
        proposal = self.proposal(scope_in=["Public market research"],
            scope_out=["Public market research"])
        with self.assertRaisesRegex(ValueError, "scope_in and scope_out"):
            self.service.prepare(owner_token="owner-token",
                founder_request_id="founder-request-1", proposal=proposal)

if __name__ == "__main__":
    unittest.main()
