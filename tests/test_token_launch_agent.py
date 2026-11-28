import hashlib
import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.token_launch_agent import TokenAgentError, TokenLaunchAgent


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


class TokenLaunchAgentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.agent = TokenLaunchAgent(Path(self.temp.name) / "token-agent.sqlite3")
        self.proposal = self.agent.create_proposal(
            name="WI Utility Research Token", symbol="WIRT",
            purpose="Research-only token design example",
            max_supply="100000000", decimals=18,
        )

    def test_new_proposal_is_blocked_and_no_live_deploy(self):
        status = self.agent.launch_readiness(self.proposal)
        self.assertEqual(status["status"], "BLOCKED")
        self.assertEqual(len(status["missing_gates"]), len(self.agent.LAUNCH_GATES))
        self.assertFalse(status["live_deployment_enabled"])

    def test_launch_gates_require_all_evidence_and_duplicate_gate_rejected(self):
        for gate in self.agent.LAUNCH_GATES[:-1]:
            self.agent.record_gate_evidence(
                self.proposal, gate=gate, evidence_sha256=digest(gate),
                reviewer_id="reviewer:independent",
            )
        self.assertEqual(self.agent.launch_readiness(self.proposal)["status"], "BLOCKED")
        gate = self.agent.LAUNCH_GATES[-1]
        self.agent.record_gate_evidence(
            self.proposal, gate=gate, evidence_sha256=digest(gate),
            reviewer_id="reviewer:independent",
        )
        self.assertEqual(
            self.agent.launch_readiness(self.proposal)["status"], "READY_FOR_OWNER_REVIEW"
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.agent.record_gate_evidence(
                self.proposal, gate=gate, evidence_sha256=digest("duplicate"),
                reviewer_id="reviewer:other",
            )

    def test_agent_must_opt_in_before_paper_buy_or_sell(self):
        with self.assertRaises(TokenAgentError):
            self.agent.submit_paper_order(
                self.proposal, agent_id="agent:quant", side="BUY", quantity="2",
                reference_price="0.05", rationale_sha256=digest("thesis"),
            )
        self.agent.set_agent_interest(
            self.proposal, agent_id="agent:quant", interested=True,
            conflict_disclosure_sha256=digest("no-conflicts"),
        )
        buy = self.agent.submit_paper_order(
            self.proposal, agent_id="agent:quant", side="BUY", quantity="2",
            reference_price="0.05", rationale_sha256=digest("buy-thesis"),
        )
        sell = self.agent.submit_paper_order(
            self.proposal, agent_id="agent:quant", side="SELL", quantity="1",
            reference_price="0.07", rationale_sha256=digest("sell-thesis"),
        )
        summary = self.agent.summary(self.proposal)
        self.assertEqual([x["order_id"] for x in summary["paper_orders"]], [buy, sell])
        self.assertFalse(summary["real_orders_enabled"])
        self.assertFalse(summary["wallet_or_signer_connected"])

    def test_opt_out_blocks_new_paper_orders(self):
        self.agent.set_agent_interest(
            self.proposal, agent_id="agent:quant", interested=True,
            conflict_disclosure_sha256=digest("disclose"),
        )
        self.agent.set_agent_interest(
            self.proposal, agent_id="agent:quant", interested=False,
            conflict_disclosure_sha256=digest("updated-disclose"),
        )
        with self.assertRaises(TokenAgentError):
            self.agent.submit_paper_order(
                self.proposal, agent_id="agent:quant", side="SELL", quantity="1",
                reference_price="1", rationale_sha256=digest("sell"),
            )

    def test_decimal_validation_rejects_non_finite_and_preserves_precision(self):
        for value in ("NaN", "Infinity", "-Infinity", "0", "-0.0001", "not-a-number"):
            with self.subTest(value=value), self.assertRaises(TokenAgentError):
                self.agent.create_proposal(
                    name="bad", symbol="BAD", purpose="x", max_supply=value,
                )
        for quantity, price in (("NaN", "1"), ("1", "Infinity"),
                                ("1e999999", "1"), ("1", "-0.01")):
            with self.subTest(quantity=quantity, price=price):
                self.agent.set_agent_interest(
                    self.proposal, agent_id="agent:decimal", interested=True,
                    conflict_disclosure_sha256=digest("disclosure"),
                )
                with self.assertRaises(TokenAgentError):
                    self.agent.submit_paper_order(
                        self.proposal, agent_id="agent:decimal", side="BUY",
                        quantity=quantity, reference_price=price,
                        rationale_sha256=digest("rationale"),
                    )
        self.agent.set_agent_interest(
            self.proposal, agent_id="agent:precise", interested=True,
            conflict_disclosure_sha256=digest("disclosure"),
        )
        self.agent.submit_paper_order(
            self.proposal, agent_id="agent:precise", side="BUY",
            quantity="0.000000000000000001", reference_price="0.000000000000000003",
            rationale_sha256=digest("precision"),
        )
        order = self.agent.summary(self.proposal)["paper_orders"][-1]
        self.assertEqual(order["quantity"], "0.000000000000000001")
        self.assertEqual(order["reference_price"], "0.000000000000000003")

    def test_invalid_values_are_rejected(self):
        with self.assertRaises(TokenAgentError):
            self.agent.create_proposal(
                name="bad", symbol="not a symbol!", purpose="x",
                max_supply="-1", decimals=99,
            )
        with self.assertRaises(TokenAgentError):
            self.agent.set_agent_interest(
                self.proposal, agent_id="a", interested=True,
                conflict_disclosure_sha256="not-a-hash",
            )


if __name__ == "__main__":
    unittest.main()
