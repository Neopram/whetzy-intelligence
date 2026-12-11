import hashlib
import sqlite3
import tempfile
import unittest
from pathlib import Path
from wi.agent_economy import ContributionError, ContributionLedger

def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()

class ContributionLedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.ledger = ContributionLedger(Path(self.temp.name) / "contrib.sqlite3")
        self.item = self.ledger.submit(contributor_id="agent:research", workstream="research",
            description="Validated market sizing analysis", evidence_sha256=digest("artifact-v1"))

    def test_legacy_contribution_ledger_is_not_wired_to_runtime_host_or_mission_control(self):
        import ast

        root = Path(__file__).resolve().parents[1]
        runtime_source = (root / "src/wi/runtime_host.py").read_text(encoding="utf-8")
        mission_source = (root / "src/wi/mission_control.py").read_text(encoding="utf-8")
        runtime_tree = ast.parse(runtime_source)

        imported_legacy_module = any(
            isinstance(node, ast.ImportFrom)
            and node.module == "agent_economy"
            and any(alias.name == "ContributionLedger" for alias in node.names)
            for node in ast.walk(runtime_tree)
        )
        referenced_legacy_class = any(
            isinstance(node, ast.Name) and node.id == "ContributionLedger"
            for node in ast.walk(runtime_tree)
        )
        self.assertFalse(imported_legacy_module)
        self.assertFalse(referenced_legacy_class)
        self.assertNotIn("ContributionLedger", mission_source)

    def test_self_review_is_rejected(self):
        with self.assertRaises(ContributionError):
            self.ledger.review(self.item, reviewer_id="agent:research", decision="ACCEPT", rationale_sha256=digest("self"))

    def test_two_distinct_reviews_then_independent_owner_approval(self):
        self.ledger.review(self.item, reviewer_id="agent:audit-1", decision="ACCEPT", rationale_sha256=digest("review-1"))
        self.assertEqual(self.ledger.get(self.item)["status"], "UNDER_REVIEW")
        self.ledger.review(self.item, reviewer_id="agent:audit-2", decision="ACCEPT", rationale_sha256=digest("review-2"))
        self.assertEqual(self.ledger.get(self.item)["status"], "OWNER_REVIEW")
        with self.assertRaises(ContributionError):
            self.ledger.owner_approve(self.item, owner_id="agent:audit-1", approval_reference="owner-ticket-1")
        self.ledger.owner_approve(self.item, owner_id="founder", approval_reference="owner-ticket-1")
        self.assertEqual(self.ledger.get(self.item)["status"], "OWNER_APPROVED")

    def test_rejection_closes_review_and_cannot_be_overridden(self):
        self.ledger.review(self.item, reviewer_id="agent:audit", decision="REJECT", rationale_sha256=digest("reject"))
        self.assertEqual(self.ledger.get(self.item)["status"], "REJECTED")
        with self.assertRaises(ContributionError):
            self.ledger.owner_approve(self.item, owner_id="founder", approval_reference="ticket")

    def test_duplicate_reviewer_is_rejected_by_unique_constraint(self):
        self.ledger.review(self.item, reviewer_id="agent:audit", decision="ACCEPT", rationale_sha256=digest("one"))
        with self.assertRaises(sqlite3.IntegrityError):
            self.ledger.review(self.item, reviewer_id="agent:audit", decision="ACCEPT", rationale_sha256=digest("two"))

    def test_reviews_and_events_are_immutable(self):
        self.ledger.review(self.item, reviewer_id="agent:audit", decision="ACCEPT", rationale_sha256=digest("one"))
        with sqlite3.connect(self.ledger.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE contribution_reviews SET decision='REJECT'")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM contribution_events")

    def test_invalid_hash_is_rejected(self):
        with self.assertRaises(ContributionError):
            self.ledger.submit(contributor_id="x", workstream="dev", description="bad", evidence_sha256="bad")

if __name__ == "__main__":
    unittest.main()
