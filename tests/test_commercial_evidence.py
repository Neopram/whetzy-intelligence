import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.commercial_evidence import CommercialEvidenceError, CommercialEvidenceLedger


HASH_A = "a" * 64
HASH_B = "b" * 64
HASH_C = "c" * 64
HASH_D = "d" * 64
HASH_E = "e" * 64


class CommercialEvidenceLedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.ledger = CommercialEvidenceLedger(Path(self.temp.name) / "wi.sqlite3", owner_id="owner")
        self.ledger.create_experiment(
            actor_id="owner", experiment_id="exp-1", venture_id="venture-1",
            title="Whetzy-adjacent analytics service",
            hypothesis="Small training teams need verified skill-gap reports",
            target_buyer="Independent training providers",
            metric="Qualified buyer interviews and paid-pilot intent",
            cohort="Publicly identified training providers",
            stop_rule="Stop if 10 eligible interviews produce fewer than 2 qualified problems",
        )
        self.ledger.approve_experiment(actor_id="owner", experiment_id="exp-1",
                                       approval_ref="owner-approval:exp-1")
        self.ledger.activate_experiment(actor_id="owner", experiment_id="exp-1")

    def register_buyer(self):
        return self.ledger.register_buyer(
            actor_id="researcher", experiment_id="exp-1", buyer_ref="buyer:anon-001",
            consent_ref="consent:ref-001",
        )

    def record(self, kind, source, digest, buyer="buyer:anon-001", amount=None, actor="owner"):
        return self.ledger.record_evidence(
            actor_id=actor, experiment_id="exp-1", evidence_type=kind,
            source_ref=source, source_sha256=digest, buyer_ref=buyer,
            consent_ref="consent:ref-001" if kind in {"BUYER_INTERVIEW", "WILLINGNESS_TO_PAY"} else None,
            amount_minor=amount, currency="EUR" if amount is not None else None,
        )

    def test_experiment_requires_owner_approval_and_zero_budget(self):
        with self.assertRaises(PermissionError):
            self.ledger.create_experiment(
                actor_id="agent", experiment_id="exp-x", venture_id="v",
                title="x", hypothesis="x", target_buyer="x", metric="x",
                cohort="x", stop_rule="x",
            )
        with self.assertRaises(CommercialEvidenceError):
            self.ledger.approve_experiment(
                actor_id="owner", experiment_id="exp-1", approval_ref="",
            )
        self.assertEqual(self.ledger.metrics("exp-1")["max_cost_minor"], 0)

    def test_buyer_pipeline_requires_recorded_evidence_at_each_gate(self):
        self.register_buyer()
        with self.assertRaises(CommercialEvidenceError):
            self.ledger.transition_buyer(
                actor_id="researcher", buyer_ref="buyer:anon-001",
                target="QUALIFIED", evidence_ref="missing-interview",
            )
        self.record("BUYER_INTERVIEW", "interview:001", HASH_A, actor="researcher")
        qualified = self.ledger.transition_buyer(
            actor_id="researcher", buyer_ref="buyer:anon-001",
            target="QUALIFIED", evidence_ref="interview:001",
        )
        self.assertEqual(qualified["pipeline_state"], "QUALIFIED")
        self.record("WILLINGNESS_TO_PAY", "wtp:001", HASH_B, actor="researcher")
        proposal = self.ledger.transition_buyer(
            actor_id="researcher", buyer_ref="buyer:anon-001",
            target="PROPOSAL", evidence_ref="wtp:001",
        )
        self.assertEqual(proposal["pipeline_state"], "PROPOSAL")

    def test_contract_invoice_collection_and_refund_are_owner_gated_and_evidenced(self):
        self.register_buyer()
        self.record("BUYER_INTERVIEW", "interview:001", HASH_A, actor="researcher")
        self.ledger.transition_buyer(actor_id="researcher", buyer_ref="buyer:anon-001",
                                     target="QUALIFIED", evidence_ref="interview:001")
        self.record("WILLINGNESS_TO_PAY", "wtp:001", HASH_B, actor="researcher")
        self.ledger.transition_buyer(actor_id="researcher", buyer_ref="buyer:anon-001",
                                     target="PROPOSAL", evidence_ref="wtp:001")
        with self.assertRaises(PermissionError):
            self.record("SIGNED_CONTRACT", "contract:001", HASH_C, amount=10000, actor="agent")
        self.record("SIGNED_CONTRACT", "contract:001", HASH_C, amount=10000)
        self.ledger.transition_buyer(actor_id="owner", buyer_ref="buyer:anon-001",
                                     target="SIGNED", evidence_ref="contract:001")
        self.record("INVOICE_ISSUED", "invoice:001", HASH_D, amount=10000)
        self.ledger.transition_buyer(actor_id="owner", buyer_ref="buyer:anon-001",
                                     target="INVOICED", evidence_ref="invoice:001")
        self.record("PAYMENT_COLLECTED", "settlement:001", HASH_E, amount=10000)
        self.ledger.transition_buyer(actor_id="owner", buyer_ref="buyer:anon-001",
                                     target="COLLECTED", evidence_ref="settlement:001")
        self.record("REFUND_ISSUED", "refund:001", "f" * 64, amount=2500)
        self.ledger.transition_buyer(actor_id="owner", buyer_ref="buyer:anon-001",
                                     target="REFUNDED", evidence_ref="refund:001")
        metrics = self.ledger.metrics("exp-1")
        self.assertEqual(metrics["revenue_collected_minor"], 10000)
        self.assertEqual(metrics["refunds_minor"], 2500)
        self.assertEqual(metrics["net_collected_before_costs_minor"], 7500)
        self.assertEqual(metrics["pipeline_counts"]["REFUNDED"], 1)
        self.assertIn("not an accounting ledger", metrics["warning"])

    def test_buyer_identifiers_must_be_pseudonymous_and_consent_linked(self):
        with self.assertRaises(CommercialEvidenceError):
            self.ledger.register_buyer(
                actor_id="researcher", experiment_id="exp-1",
                buyer_ref="person@example.com", consent_ref="consent:1",
            )
        with self.assertRaises(CommercialEvidenceError):
            self.ledger.register_buyer(
                actor_id="researcher", experiment_id="exp-1",
                buyer_ref="buyer:anon-002", consent_ref="",
            )

    def test_duplicate_evidence_and_unverified_hashes_are_rejected(self):
        self.register_buyer()
        with self.assertRaises(CommercialEvidenceError):
            self.record("BUYER_INTERVIEW", "interview:001", "not-a-hash", actor="researcher")
        self.record("BUYER_INTERVIEW", "interview:001", HASH_A, actor="researcher")
        with self.assertRaises(CommercialEvidenceError):
            self.record("BUYER_INTERVIEW", "interview:001", HASH_A, actor="researcher")

    def test_commercial_evidence_and_buyer_identity_are_immutable(self):
        self.register_buyer()
        evidence = self.record("BUYER_INTERVIEW", "interview:001", HASH_A, actor="researcher")
        with sqlite3.connect(self.ledger.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE commercial_evidence SET source_ref='tampered' WHERE evidence_id=?",
                           (evidence["evidence_id"],))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM commercial_evidence WHERE evidence_id=?",
                           (evidence["evidence_id"],))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE commercial_buyers SET consent_ref='tampered' WHERE buyer_ref=?",
                           ("buyer:anon-001",))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM commercial_buyers WHERE buyer_ref=?",
                           ("buyer:anon-001",))

    def test_unit_economics_separates_direct_acquisition_and_fixed_costs(self):
        self.register_buyer()
        self.record("BUYER_INTERVIEW", "interview:001", HASH_A, actor="researcher")
        self.ledger.transition_buyer(actor_id="researcher", buyer_ref="buyer:anon-001",
                                     target="QUALIFIED", evidence_ref="interview:001")
        self.record("WILLINGNESS_TO_PAY", "wtp:001", HASH_B, actor="researcher")
        self.ledger.transition_buyer(actor_id="researcher", buyer_ref="buyer:anon-001",
                                     target="PROPOSAL", evidence_ref="wtp:001")
        self.record("SIGNED_CONTRACT", "contract:001", HASH_C, amount=10000)
        self.ledger.transition_buyer(actor_id="owner", buyer_ref="buyer:anon-001",
                                     target="SIGNED", evidence_ref="contract:001")
        self.record("INVOICE_ISSUED", "invoice:001", HASH_D, amount=10000)
        self.ledger.transition_buyer(actor_id="owner", buyer_ref="buyer:anon-001",
                                     target="INVOICED", evidence_ref="invoice:001")
        self.record("PAYMENT_COLLECTED", "settlement:001", HASH_E, amount=10000)
        self.ledger.transition_buyer(actor_id="owner", buyer_ref="buyer:anon-001",
                                     target="COLLECTED", evidence_ref="settlement:001")
        costs = [
            ("PAYMENT_PROCESSING_FEE", "cost:fee", 300),
            ("INFRASTRUCTURE_COST", "cost:infra", 500),
            ("SUPPORT_COST", "cost:support", 200),
            ("ACQUISITION_COST", "cost:cac", 1000),
            ("FIXED_COST", "cost:fixed", 1500),
        ]
        for index, (kind, source, amount) in enumerate(costs):
            self.ledger.record_evidence(
                actor_id="owner", experiment_id="exp-1", evidence_type=kind,
                source_ref=source, source_sha256=str(index + 1) * 64,
                amount_minor=amount, currency="EUR",
            )
        metrics = self.ledger.metrics("exp-1")
        self.assertEqual(metrics["net_collected_before_costs_minor"], 10000)
        self.assertEqual(metrics["direct_variable_costs_minor"], 1000)
        self.assertEqual(metrics["contribution_before_acquisition_minor"], 9000)
        self.assertEqual(metrics["contribution_after_acquisition_minor"], 8000)
        self.assertEqual(metrics["contribution_after_fixed_costs_before_tax_minor"], 6500)
        self.assertEqual(metrics["documented_total_costs_minor"], 3500)
        self.assertEqual(metrics["budget_overrun_minor"], 3500)
        self.assertEqual(metrics["budget_status"], "OVER_BUDGET_EVIDENCE_RECORDED")
        self.assertEqual(metrics["revenue_integrity_status"], "RECORDED_EVIDENCE_CONSISTENT")

    def test_cost_evidence_is_owner_only_and_requires_amount(self):
        with self.assertRaises(PermissionError):
            self.ledger.record_evidence(
                actor_id="agent", experiment_id="exp-1", evidence_type="INFRASTRUCTURE_COST",
                source_ref="cost:1", source_sha256=HASH_A, amount_minor=100, currency="EUR",
            )
        with self.assertRaises(CommercialEvidenceError):
            self.ledger.record_evidence(
                actor_id="owner", experiment_id="exp-1", evidence_type="INFRASTRUCTURE_COST",
                source_ref="cost:2", source_sha256=HASH_B,
            )

    def test_buyer_records_require_active_experiment(self):
        self.ledger.stop_experiment(actor_id="owner", experiment_id="exp-1", reason_ref="stop:1")
        with self.assertRaises(CommercialEvidenceError):
            self.register_buyer()


if __name__ == "__main__":
    unittest.main()
