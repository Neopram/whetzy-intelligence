from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]

class W10MissionControlContractTests(unittest.TestCase):
 def test_personal_and_institutional_workspaces_are_distinct(self):
  html=(ROOT/"ui"/"index.html").read_text(encoding="utf-8")
  self.assertIn('id="founder-personal-workspace"',html)
  self.assertIn('id="aqil-institutional-workspace"',html)
  self.assertIn('id="wealth-capital-intelligence"',html)
 def test_wealth_script_is_loaded_after_owner_shell(self):
  html=(ROOT/"ui"/"index.html").read_text(encoding="utf-8")
  self.assertLess(html.index('/app.js'),html.index('/wealth-capital.js'))
  self.assertIn('src="/wealth-capital.js" defer',html)
 def test_owner_ui_uses_scoped_apis_and_clears_personal_payload(self):
  js=(ROOT/"ui"/"wealth-capital.js").read_text(encoding="utf-8")
  self.assertIn('/api/owner/wealth/snapshots',js)
  self.assertIn('/api/owner/wealth/reconciliations',js)
  self.assertIn('/api/owner/wealth/risk',js)
  self.assertIn('$("w10-snapshot-payload").value = ""',js)
  self.assertIn('$("w10-reconcile-records").value = ""',js)
 def test_no_live_execution_action_is_exposed(self):
  html=(ROOT/"ui"/"index.html").read_text(encoding="utf-8")
  js=(ROOT/"ui"/"wealth-capital.js").read_text(encoding="utf-8")
  self.assertNotIn('Submit live order',html)
  self.assertIn('/simulate-order',js)
  self.assertIn('paper order simulated',js.lower())

if __name__=="__main__":unittest.main()
