import json,tempfile,unittest
from pathlib import Path
from wi.competency_audit import audit_agent_competencies
class CompetencyAuditTests(unittest.TestCase):
 def test_profiles_are_not_self_certified_and_unknown_department_is_flagged(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td)
   (root/"agents.json").write_text(json.dumps([{"agent_id":"a","department":"missing","role":"test","profile":{"specialties":"Python"},"learning_plan":{"initial_goals":["Research"]}}]))
   (root/"skills.json").write_text(json.dumps({"domains":[{"id":"x","skills":["source-evaluation","privacy-engineering"]}]}))
   (root/"departments.json").write_text(json.dumps({"departments":[{"id":"core","purpose":"Core"}]}))
   result=audit_agent_competencies(agents_path=root/"agents.json",skills_path=root/"skills.json",departments_path=root/"departments.json")
   self.assertEqual(result["status"],"AUDIT_PLAN_ONLY")
   self.assertFalse(result["agents"][0]["department_registered"])
   self.assertEqual(result["agents"][0]["universal_core_assessment"],"UNASSESSED")
   self.assertIn("source-evaluation",result["agents"][0]["assessment_plan"][0]["skills"])
