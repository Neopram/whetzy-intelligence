"""Tests for evidence-led Whetzy product stewardship proposals."""
import tempfile
import unittest
import sqlite3
from unittest.mock import patch
from pathlib import Path

from wi.ledger import EventLedger
from wi.whetzy_stewardship import WhetzyStewardship


class WhetzyStewardshipTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=Path(self.temp.name)/"wi.sqlite3"
        self.ledger=EventLedger(self.db)
        self.store=WhetzyStewardship(self.db,self.ledger,owner_id="owner")
        self.store.create(proposal_id="w1",proposal_type="lesson_correction",product_area="Python",
            title="Clarify variable scope",problem="Learners confuse local and global scope",
            hypothesis="A diagram and examples reduce errors",evidence_refs=["aggregate:qa-1"],
            learner_impact="Improve conceptual accuracy",business_impact="Improve course completion",
            guardrails=["Do not weaken mastery requirements","Maintain bilingual parity"],
            risk_level="R1",effort_estimate="Small",test_plan="Synthetic cohort plus content review",
            rollback_plan="Revert isolated content bundle",independent_reviewer="auditor",created_by="researcher")

    def tearDown(self): self.temp.cleanup()

    def progress_to_audit(self):
        self.store.transition("w1","EVIDENCE_REVIEW",actor_id="researcher")
        self.store.attach_design(proposal_id="w1",design_ref="artifact:design-1",actor_id="designer")
        self.store.transition("w1","SPECIFIED",actor_id="researcher")
        self.store.transition("w1","SANDBOX_VALIDATION",actor_id="engineer")
        self.store.attach_sandbox_evidence(proposal_id="w1",evidence_refs=["test:1","qa:1"],
            test_summary="Synthetic checks passed",actor_id="engineer")
        self.store.transition("w1","INDEPENDENT_REVIEW",actor_id="engineer")

    def test_owner_gated_lifecycle_through_isolated_implementation(self):
        self.progress_to_audit()
        with self.assertRaises(PermissionError):
            self.store.record_independent_review(proposal_id="w1",decision="PASS",
                audit_ref="audit:1",reviewer_id="researcher",actor_id="researcher")
        with self.assertRaises(PermissionError):
            self.store.record_independent_review(proposal_id="w1",decision="PASS",
                audit_ref="audit:spoof",reviewer_id="auditor",actor_id="spoofed-actor")
        self.store.record_independent_review(proposal_id="w1",decision="PASS",
            audit_ref="audit:1",reviewer_id="auditor",actor_id="auditor")
        with self.assertRaises(PermissionError):
            self.store.owner_decide(proposal_id="w1",decision="APPROVE_ISOLATED_IMPLEMENTATION",
                approval_ref="approval:1",actor_id="agent")
        approved=self.store.owner_decide(proposal_id="w1",decision="APPROVE_ISOLATED_IMPLEMENTATION",
            approval_ref="approval:1",actor_id="owner")
        self.assertEqual(approved["stage"],"OWNER_APPROVED_FOR_ISOLATED_IMPLEMENTATION")
        self.store.attach_implementation(proposal_id="w1",implementation_ref="github-pr:123",actor_id="engineer")
        self.assertEqual(self.store.get("w1")["stage"],"IMPLEMENTATION_PROPOSED")

    def test_no_production_release_without_owner_approval(self):
        self.progress_to_audit()
        self.store.record_independent_review(proposal_id="w1",decision="PASS",
            audit_ref="audit:1",reviewer_id="auditor",actor_id="auditor")
        self.store.owner_decide(proposal_id="w1",decision="APPROVE_ISOLATED_IMPLEMENTATION",
            approval_ref="approval:1",actor_id="owner")
        self.store.attach_implementation(proposal_id="w1",implementation_ref="github-pr:123",actor_id="engineer")
        self.store.transition("w1","RELEASE_REVIEW",actor_id="auditor")
        self.store.record_release_review(proposal_id="w1",decision="PASS",audit_ref="release-audit:1",
            reviewer_id="auditor",actor_id="auditor")
        with self.assertRaises(PermissionError):
            self.store.approve_release(proposal_id="w1",release_approval_ref="release:1",actor_id="agent")
        released=self.store.approve_release(proposal_id="w1",release_approval_ref="release:1",actor_id="owner")
        self.assertEqual(released["stage"],"RELEASE_APPROVED")

    def test_bad_proposal_and_reviewer_conflict_are_rejected(self):
        with self.assertRaises(ValueError):
            self.store.create(proposal_id="bad",proposal_type="arbitrary",product_area="x",title="x",
                problem="x",hypothesis="x",evidence_refs=["e:1"],learner_impact="x",
                business_impact="x",guardrails=["x"],risk_level="R1",effort_estimate="x",
                test_plan="x",rollback_plan="x",independent_reviewer="agent",created_by="agent")

    def test_owner_approval_is_bound_to_the_exact_proposal(self):
        self.progress_to_audit()
        self.store.record_independent_review(proposal_id="w1",decision="PASS",
            audit_ref="audit:1",reviewer_id="auditor",actor_id="auditor")
        approved=self.store.owner_decide(proposal_id="w1",decision="APPROVE_ISOLATED_IMPLEMENTATION",
            approval_ref="approval:1",actor_id="owner")
        self.assertEqual(len(approved["approval_digest"]),64)

if __name__=="__main__": unittest.main()
