import json
import unittest
from pathlib import Path

from wi.clearance import (authorize_clearance, validate_clearance,
    COMPARTMENT_MINIMUM_CLEARANCE, DATA_CLASS_MINIMUM_CLEARANCE)


class ClearanceTests(unittest.TestCase):
    def test_clearance_is_independent_from_risk_and_requires_compartment(self):
        allowed = authorize_clearance(level="C2", compartments=("WHETZY",),
            required_compartment="WHETZY", risk="R2")
        self.assertTrue(allowed.allowed)
        too_low_for_risk = authorize_clearance(level="C2", compartments=("WHETZY",),
            required_compartment="WHETZY", risk="R3")
        self.assertFalse(too_low_for_risk.allowed)
        self.assertEqual(too_low_for_risk.reason,
            "insufficient_clearance_for_compartment_or_risk")

    def test_data_class_requires_its_minimum_clearance(self):
        public = authorize_clearance(level="C0", compartments=("PUBLIC",),
            required_compartment="PUBLIC", risk="R0", data_class="PUBLIC")
        self.assertTrue(public.allowed)
        internal_denied = authorize_clearance(level="C0", compartments=("PUBLIC",),
            required_compartment="PUBLIC", risk="R0", data_class="INTERNAL")
        self.assertFalse(internal_denied.allowed)
        self.assertEqual(internal_denied.reason, "insufficient_clearance_for_data_class")
        internal_allowed = authorize_clearance(level="C1", compartments=("PUBLIC",),
            required_compartment="PUBLIC", risk="R0", data_class="INTERNAL")
        self.assertTrue(internal_allowed.allowed)
        restricted = authorize_clearance(level="C3", compartments=("PUBLIC",),
            required_compartment="PUBLIC", risk="R0", data_class="RESTRICTED")
        self.assertTrue(restricted.allowed)
        unknown = authorize_clearance(level="C4", compartments=("PUBLIC",),
            required_compartment="PUBLIC", risk="R0", data_class="SECRET")
        self.assertFalse(unknown.allowed)

    def test_high_clearance_does_not_imply_compartment_access(self):
        decision = authorize_clearance(level="C4", compartments=("GLOBAL",),
            required_compartment="TREASURY-READ", risk="R1")
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.reason, "compartment_not_granted")

    def test_unknown_compartment_and_r5_are_default_deny(self):
        self.assertFalse(authorize_clearance(level="C4", compartments=("GLOBAL",),
            required_compartment="UNKNOWN", risk="R0").allowed)
        self.assertFalse(authorize_clearance(level="C4", compartments=("GLOBAL",),
            required_compartment="GLOBAL", risk="R5").allowed)

    def test_c5_and_owner_reserved_compartment_cannot_be_delegated(self):
        with self.assertRaises(ValueError):
            validate_clearance("C5", ())
        with self.assertRaises(PermissionError):
            validate_clearance("C4", ("OWNER-RESERVED",))

    def test_every_declared_department_and_agent_compartment_has_a_policy_classification(self):
        root=Path(__file__).resolve().parents[1]
        departments=json.loads((root/"config"/"departments.json").read_text(encoding="utf-8"))
        agents=json.loads((root/"config"/"agents.json").read_text(encoding="utf-8"))
        declared={item["compartment"] for item in departments["departments"] if item.get("compartment")}
        for agent in agents:
            declared.update(agent.get("clearance",{}).get("compartments",[]))
        self.assertEqual(declared-set(COMPARTMENT_MINIMUM_CLEARANCE),set())

    def test_clearance_cannot_be_assigned_below_compartment_classification(self):
        with self.assertRaises(ValueError):
            validate_clearance("C1", ("WHETZY",))
        self.assertEqual(validate_clearance("C3", ("TREASURY-READ",)),
            ("C3", ("TREASURY-READ",)))


if __name__ == "__main__":
    unittest.main()
