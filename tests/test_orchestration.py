"""Tests for WI's JARVIS-inspired planning and evidence-based routing primitives."""
import unittest

from wi.orchestration import build_plan, select_specialist


class OrchestrationTests(unittest.TestCase):
    def task(self, task_id, depends_on=None):
        return {"task_id": task_id, "objective": "Complete " + task_id,
                "required_skill": "research", "depends_on": depends_on or [],
                "data_class": "PUBLIC", "acceptance_criteria": ["evidence-backed result"],
                "risk_level": "low"}

    def test_plan_is_topologically_ordered(self):
        plan = build_plan(mission_id="m1", objective="Complete research",
                          tasks=[self.task("write", ["research"]), self.task("research")])
        self.assertEqual(plan.execution_order, ("research", "write"))

    def test_plan_rejects_cycles_and_unknown_dependencies(self):
        with self.assertRaises(ValueError):
            build_plan(mission_id="m1", objective="x",
                       tasks=[self.task("a", ["b"]), self.task("b", ["a"])])
        with self.assertRaises(ValueError):
            build_plan(mission_id="m1", objective="x", tasks=[self.task("a", ["missing"])])

    def test_plan_requires_acceptance_criteria(self):
        bad = self.task("a")
        bad["acceptance_criteria"] = []
        with self.assertRaises(ValueError):
            build_plan(mission_id="m1", objective="x", tasks=[bad])

    def test_router_selects_best_verified_policy_eligible_specialist(self):
        candidates = [
            {"agent_id": "a", "skill_id": "research", "skill_status": "VERIFIED",
             "evidence_ref": "assessment:a", "sample_size": 10, "proficiency": 0.8,
             "confidence": 0.9, "reliability": 0.8, "runtime_available": True,
             "policy_eligible": True},
            {"agent_id": "b", "skill_id": "research", "skill_status": "VERIFIED",
             "evidence_ref": "assessment:b", "sample_size": 20, "proficiency": 0.9,
             "confidence": 0.9, "reliability": 0.9, "runtime_available": True,
             "policy_eligible": True},
            {"agent_id": "c", "skill_id": "research", "skill_status": "VERIFIED",
             "evidence_ref": "assessment:c", "sample_size": 100, "proficiency": 1,
             "confidence": 1, "reliability": 1, "runtime_available": True,
             "policy_eligible": False},
        ]
        result = select_specialist(required_skill="research", candidates=candidates)
        self.assertEqual(result["agent_id"], "b")
        self.assertFalse(result["permissions_granted"])

    def test_router_refuses_self_reported_or_unavailable_skills(self):
        with self.assertRaises(LookupError):
            select_specialist(required_skill="research", candidates=[
                {"agent_id": "a", "skill_id": "research", "skill_status": "DECLARED",
                 "evidence_ref": "self", "sample_size": 1, "proficiency": 1,
                 "confidence": 1, "reliability": 1, "runtime_available": True,
                 "policy_eligible": True}
            ])


if __name__ == "__main__":
    unittest.main()
