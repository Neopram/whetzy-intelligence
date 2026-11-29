import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = ROOT / "config" / "founder_wealth_agent_economy.template.json"

class FounderWealthPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))

    def test_policy_is_design_only_and_zero_budget(self):
        self.assertEqual(self.policy["status"], "DESIGN_ONLY")
        self.assertEqual(self.policy["initial_budget_eur"], 0)
        self.assertTrue(self.policy["operational_controls"]["zero_budget_mode"])

    def test_token_allocations_total_one_hundred_and_are_not_issued(self):
        token = self.policy["token_design"]
        self.assertEqual(sum(token["proposed_allocations_percent"].values()), 100)
        self.assertEqual(token["status"], "NOT_ISSUED")
        for key in ("public_or_private_sale_enabled", "minting_enabled", "transfers_enabled", "trading_enabled", "wallet_integration_enabled"):
            self.assertFalse(token[key])
        self.assertEqual(token["proposed_max_supply"], 100_000_000)

    def test_agent_reserve_is_not_agent_custody(self):
        reserve = self.policy["token_design"]["agent_reserve"]
        self.assertEqual(reserve["units_proposed"], 20_000_000)
        self.assertEqual(reserve["status"], "UNALLOCATED_DESIGN_RESERVE")
        self.assertTrue(reserve["agents_are_not_legal_persons_by_default"])
        self.assertTrue(reserve["no_agent_private_keys"])
        self.assertTrue(reserve["no_agent_wallet_custody"])
        self.assertTrue(reserve["no_automatic_mint_or_transfer"])

    def test_contribution_weights_total_one_hundred_and_are_not_active(self):
        contribution = self.policy["contribution_scoring"]
        self.assertEqual(sum(contribution["weights_percent"].values()), 100)
        self.assertEqual(contribution["status"], "PROPOSED_NOT_ACTIVE")
        self.assertFalse(contribution["self_scoring_allowed"])
        self.assertFalse(contribution["peer_votes_alone_sufficient"])
        self.assertFalse(contribution["rewards_payable_to_ai_agent"])

    def test_profit_split_is_disabled_and_totals_one_hundred(self):
        profit = self.policy["profit_distribution"]
        self.assertEqual(sum(profit["proposed_percent"].values()), 100)
        self.assertFalse(profit["enabled"])
        self.assertFalse(profit["unrealized_gains_distributable"])
        self.assertTrue(profit["revenue_is_not_profit"])
        self.assertTrue(profit["accounting_profit_is_not_automatically_distributable_cash"])

    def test_personal_portfolio_execution_is_disabled(self):
        personal = self.policy["personal_portfolio_intelligence"]
        self.assertEqual(personal["status"], "NOT_CONNECTED")
        self.assertEqual(personal["default_access"], "NO_CONNECTOR")
        for key in ("live_orders_enabled", "leverage_enabled", "withdrawals_enabled", "deposits_enabled", "transfers_enabled", "signing_enabled"):
            self.assertFalse(personal[key])

    def test_ownership_domains_and_cross_domain_controls(self):
        domains = {item["id"] for item in self.policy["ownership_domains"]}
        self.assertEqual(domains, {"WI_INSTITUTIONAL", "FOUNDER_PERSONAL"})
        cross = self.policy["cross_domain_policy"]
        for key in ("transfers_allowed", "shared_wallets_allowed", "shared_bank_accounts_allowed", "shared_signing_keys_allowed", "cross_domain_netting_allowed"):
            self.assertFalse(cross[key])
        self.assertTrue(cross["analytics_only_comparison_allowed"])

    def test_reserved_actions_and_kill_switches_exist(self):
        self.assertGreaterEqual(len(self.policy["reserved_actions"]), 10)
        switches = self.policy["operational_controls"]["kill_switches"]
        for name in ("agent_economy", "token_system", "institutional_treasury", "personal_portfolio_connectors"):
            self.assertIn(name, switches)
        self.assertTrue(self.policy["operational_controls"]["default_deny"])
        self.assertTrue(self.policy["operational_controls"]["owner_authority_final"])
        self.assertTrue(self.policy["operational_controls"]["proposer_cannot_approve_own_action"])

if __name__ == "__main__":
    unittest.main()
