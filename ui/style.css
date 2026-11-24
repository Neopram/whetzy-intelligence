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
