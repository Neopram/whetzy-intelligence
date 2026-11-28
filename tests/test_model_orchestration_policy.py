import json,unittest
from pathlib import Path
class PolicyTests(unittest.TestCase):
 def test_default_deny_and_zero_budget(self):
  p=json.loads((Path(__file__).resolve().parents[1]/"config/model_orchestration_policy.json").read_text())
  self.assertTrue(p["default_deny"]); self.assertFalse(p["allow_paid_fallback"])
  self.assertEqual(p["status"],"DISABLED_UNTIL_OWNER_CONFIGURES_HOST")
  self.assertTrue(all(v==0 for k,v in p["default_quotas"].items() if k.endswith("_per_utc_day")))
  self.assertFalse(any(p["reserved_actions"].values()))
  self.assertEqual(sum(p["routing_weights"].values()),1.0)
if __name__=="__main__": unittest.main()
