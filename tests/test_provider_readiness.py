import json
import tempfile
import unittest
from pathlib import Path
from wi.provider_readiness import provider_readiness, research_provider_readiness

class ProviderReadinessTests(unittest.TestCase):
 def test_reports_secret_presence_not_secret_value(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/"catalog.json"
   p.write_text(json.dumps({"models":[{"provider":"Google Gemini","model_id":"gemini-test","enabled":False,"available":False,"free_quota_remaining":0,"terms_verified":False}]}))
   result=provider_readiness(p,{"WI_GEMINI_API_KEY":"do-not-leak"})
   self.assertTrue(result["providers"][0]["credential_configured"])
   self.assertNotIn("do-not-leak",str(result))
   self.assertEqual(result["status"],"CONFIGURATION_ONLY")

 def test_research_provider_readiness_hides_key_values(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/"research.json"
   p.write_text(json.dumps({"providers":[{"provider":"Tavily Search","credential_env":"WI_TAVILY_API_KEY","status":"DISABLED","free_credits_per_month":1000,"no_credit_card_required":True}]}))
   result=research_provider_readiness(p,{"WI_TAVILY_API_KEY":"never-return-this"})
   self.assertTrue(result["providers"][0]["credential_configured"])
   self.assertNotIn("never-return-this",str(result))
