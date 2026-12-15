"""Authored-only regression tests for the final WI test-execution gate.

These tests must remain unexecuted until the Owner opens the final verification gate.
"""
from __future__ import annotations

import unittest

from scripts.check_final_verification_gate import REQUIRED_GATES, evaluate_final_gate


def approved_document():
    return {
        "schema_version": "1.0.0",
        "policy_id": "WI_FINAL_BEHAVIOURAL_TEST_EXECUTION_GATE",
        "execution_policy": "DEFER_BEHAVIOURAL_TESTS_UNTIL_DOCUMENTATION_CODE_INTEGRATION_AND_OPERATIONAL_REALITY_COMPLETE",
        "automatic_test_execution": False,
        "final_suite_authorized": True,
        "candidate_sha": "a" * 40,
        "readiness_gates": {key: True for key in REQUIRED_GATES},
        "owner_authorization": {"approved": True, "approval_ref": "owner-decision:final-test-approval"},
        "final_execution_scope": ["unit_and_invariant", "browser_end_to_end"],
        "notes": ["Synthetic fixture used only by the authored test."],
    }


class FinalTestExecutionGateTests(unittest.TestCase):
    def test_default_closed_gate_blocks_execution(self):
        document = approved_document()
        document["final_suite_authorized"] = False
        for key in REQUIRED_GATES:
            document["readiness_gates"][key] = False
        document["owner_authorization"] = {"approved": False, "approval_ref": None}
        result = evaluate_final_gate(document)
        self.assertFalse(result["eligible"])
        self.assertEqual(result["satisfied_gate_count"], 0)

    def test_any_unsatisfied_readiness_gate_blocks_execution(self):
        document = approved_document()
        document["readiness_gates"]["authorized_runtime_operational"] = False
        result = evaluate_final_gate(document, owner_confirmation_received=True)
        self.assertFalse(result["eligible"])
        self.assertTrue(any("authorized_runtime_operational" in item for item in result["blockers"]))

    def test_automatic_test_execution_must_never_be_enabled(self):
        document = approved_document()
        document["automatic_test_execution"] = True
        result = evaluate_final_gate(document, owner_confirmation_received=True)
        self.assertFalse(result["eligible"])
        self.assertTrue(any("automatic_test_execution" in item for item in result["errors"]))

    def test_owner_approval_reference_is_mandatory(self):
        document = approved_document()
        document["owner_authorization"]["approval_ref"] = " "
        result = evaluate_final_gate(document, owner_confirmation_received=True)
        self.assertFalse(result["eligible"])
        self.assertTrue(any("approval_ref" in item for item in result["blockers"]))

    def test_manual_owner_confirmation_is_mandatory(self):
        result = evaluate_final_gate(approved_document(), owner_confirmation_received=False)
        self.assertFalse(result["eligible"])
        self.assertTrue(any("explicit Owner confirmation" in item for item in result["blockers"]))

    def test_candidate_sha_must_be_frozen_before_final_execution(self):
        document = approved_document()
        document["candidate_sha"] = None
        result = evaluate_final_gate(document, owner_confirmation_received=True)
        self.assertFalse(result["eligible"])
        self.assertTrue(any("candidate_sha" in item for item in result["blockers"]))

    def test_all_gates_and_owner_confirmation_allow_final_execution(self):
        result = evaluate_final_gate(approved_document(), owner_confirmation_received=True)
        self.assertTrue(result["eligible"])
        self.assertEqual(result["satisfied_gate_count"], len(REQUIRED_GATES))

    def test_missing_gate_boolean_fails_closed(self):
        document = approved_document()
        del document["readiness_gates"]["security_and_privacy_review_complete"]
        result = evaluate_final_gate(document, owner_confirmation_received=True)
        self.assertFalse(result["eligible"])
        self.assertTrue(any("security_and_privacy_review_complete" in item for item in result["errors"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
