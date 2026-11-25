"""Static safety contracts for the Owner-authenticated JARVIS workspace."""
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
class ExecutiveWorkspaceUITests(unittest.TestCase):
    def test_workspace_surfaces_all_executive_projections(self):
        html=(ROOT/"ui/index.html").read_text(encoding="utf-8")
        app=(ROOT/"ui/app.js").read_text(encoding="utf-8")
        for element in ("jarvis-executive-workspace","owner-jarvis-authority","owner-jarvis-telemetry",
            "owner-jarvis-alerts","owner-jarvis-briefing","owner-jarvis-journal","owner-jarvis-notifications"):
            self.assertIn(element,html)
        for endpoint in ("/api/owner/jarvis/authority","/api/owner/executive/telemetry",
            "/api/owner/executive/alerts","/api/owner/executive/briefing",
            "/api/owner/executive/notifications/policy","/api/owner/governance/decisions/"):
            self.assertIn(endpoint,app)
    def test_executive_data_is_owner_gated_and_no_token_storage_added(self):
        app=(ROOT/"ui/app.js").read_text(encoding="utf-8")
        self.assertIn("if(!ownerToken)return;",app)
        self.assertIn('Authorization:"Bearer "+ownerToken',app)
        self.assertNotIn("localStorage.setItem",app)
        self.assertNotIn("sessionStorage.setItem",app)
    def test_api_derived_html_is_escaped_and_no_external_send_action_exists(self):
        app=(ROOT/"ui/app.js").read_text(encoding="utf-8")
        self.assertIn("esc(",app)
        self.assertNotIn("sendExternalNotification",app)
        self.assertNotIn("/api/owner/executive/notifications/send",app)
if __name__=="__main__":unittest.main()
