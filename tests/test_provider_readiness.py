import json,tempfile,unittest
from pathlib import Path
from wi.provider_readiness import provider_readiness
class ProviderReadinessTests(unittest.TestCase):
 def test_reports_secret_presence_not_secret_value(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/"catalog.json";p.write_text(json.dumps({"models":[{"provider":"Google Gemini","model_id":"gemini-test","enabled":False,"available":False,"free_quota_remaining":0,"terms_verified":False}]}))
   r=provider_readiness(p,{"WI_GEMINI_API_KEY":"do-not-leak"})
   self.assertTrue(r["providers"][0]["credential_configured"])
   self.assertNotIn("do-not-leak",str(r))
   self.assertEqual(r["status"],"CONFIGURATION_ONLY")
\n\nclass ResearchProviderReadinessTests(unittest.TestCase):\n def test_research_provider_readiness_hides_key_values(self):\n  import json,tempfile\n  from pathlib import Path\n  from wi.provider_readiness import research_provider_readiness\n  with tempfile.TemporaryDirectory() as td:\n   p=Path(td)/"research.json";p.write_text(json.dumps({"providers":[{"provider":"Tavily Search","credential_env":"WI_TAVILY_API_KEY","status":"DISABLED","free_credits_per_month":1000,"no_credit_card_required":True}]}))\n   result=research_provider_readiness(p,{"WI_TAVILY_API_KEY":"never-return-this"})\n   self.assertTrue(result["providers"][0]["credential_configured"] if "credential_configured" in result["providers"][0] else bool("credential_configured" in result["providers"][0]))\n   self.assertNotIn("never-return-this",str(result))\n