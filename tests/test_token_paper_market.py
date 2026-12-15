from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, SessionAuthority
from wi.token_participation import TokenParticipationRegistry
from wi.token_readiness import TokenReadinessRegistry
from wi.token_paper_market import TokenPaperMarketEngine, TokenPaperMarketError
from wi.tokenomics_scenarios import TokenomicsScenarioEngine


class TokenPaperMarketEngineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "wi.sqlite3"
        self.owners = OwnerSessionAuthority(
            b"token-paper-market-owner-secret-32bytes",
            self.database, owner_id="FGT", ttl_seconds=300,
        )
        self.owner = self.owners.issue()
        self.agents = SessionAuthority(
            b"token-paper-market-agent-secret-32bytes",
            [
                AgentPrincipal("paper-agent", "v1", ("research",), ("read",)),
                AgentPrincipal("whetzy-agent", "v1", ("whetzy",), ("read",)),
                AgentPrincipal("unopted-agent", "v1", ("research",), ("read",)),
            ],
            database=self.database,
        )
        self.agent = self.agents.issue("paper-agent")
        self.whetzy_agent = self.agents.issue("whetzy-agent")
        self.unopted_agent = self.agents.issue("unopted-agent")
        self.proposals = TokenReadinessRegistry(
            self.database, owner_sessions=self.owners, owner_id="FGT"
        )
        proposal = self.proposals.create_proposal(
            owner_session=self.owner, name="Paper market test", symbol="PMT",
            purpose="Test isolated paper simulation",
            token_necessity="Assess whether a token is necessary",
            alternatives=["NO_TOKEN", "subscription"],
            issuer_hypothesis="Unknown", jurisdiction_hypotheses=["EU"],
            rights_summary="No rights are granted",
        )
        self.proposal_id = proposal["proposal_id"]
        categories = {
            "FOUNDER_HYPOTHESIS": "40", "AGENT_RESERVE_HYPOTHESIS": "20",
            "WI_TREASURY_HYPOTHESIS": "20", "UNALLOCATED": "20",
        }
        vesting = {
            key: {"cliff_months": 0, "vesting_months": 12, "tge_unlock_percent": "0"}
            for key in categories
        }
        scenario = TokenomicsScenarioEngine(
            self.database, owner_sessions=self.owners, owner_id="FGT"
        ).create_scenario(
            owner_session=self.owner, proposal_id=self.proposal_id,
            scenario_name="Paper test assumptions", max_supply="1000000",
            decimals=2, allocation_percentages=categories, vesting_schedule=vesting,
        )
        self.scenario_id = scenario["scenario_id"]
        TokenParticipationRegistry(
            self.database, owner_sessions=self.owners,
            runtime_sessions=self.agents, owner_id="FGT",
        ).declare(
            agent_token=self.agent, proposal_id=self.proposal_id,
            interested=True, scope="PAPER_SIMULATION",
            conflict_disclosure_sha256="a" * 64,
            declaration_sha256="b" * 64,
        )
        self.engine = TokenPaperMarketEngine(
            self.database, owner_sessions=self.owners,
            runtime_sessions=self.agents, owner_id="FGT",
        )
        self.market = self.engine.create_market(
            owner_session=self.owner, proposal_id=self.proposal_id,
            scenario_id=self.scenario_id, reference_price="2.50",
            liquidity_capacity="10", fee_bps=25, slippage_bps=50,
            virtual_quote_budget="1000", source_sha256="c" * 64,
            observed_at="2026-11-25T10:00:00+00:00",
        )

    def tearDown(self):
        self.temp.cleanup()

    def order(self, **overrides):
        payload = {
            "agent_token": self.agent, "market_id": self.market["market_id"],
            "side": "BUY", "quantity": "10.00",
            "rationale_sha256": "d" * 64, "idempotency_key": "buy-001",
        }
        payload.update(overrides)
        return self.engine.submit_order(**payload)

    def test_constructor_rejects_non_fgt_owner_identity(self):
        with self.assertRaises(ValueError):
            TokenPaperMarketEngine(self.database, owner_sessions=self.owners,
                runtime_sessions=self.agents, owner_id="owner")

    def test_buy_is_virtual_and_never_creates_cash_or_live_order(self):
        result = self.order()
        self.assertEqual("PAPER_FILLED_NOT_REAL", result["status"])
        self.assertEqual("SIM_QUOTE", result["quote_unit"])
        self.assertEqual("DISABLED", result["exchange"])
        self.assertEqual("DISABLED", result["wallet"])
        self.assertEqual("DISABLED", result["live_orders"])
        portfolio = self.engine.portfolio(
            owner_session=self.owner, market_id=self.market["market_id"]
        )
        self.assertEqual("NONE", portfolio["actual_cash"])
        self.assertEqual("NONE", portfolio["actual_tokens"])
        self.assertEqual("NOT_COMPUTED", portfolio["valuation"])

    def test_idempotent_replay_returns_original_order_even_at_capacity(self):
        first = self.order(quantity="10.00")
        replay = self.order(quantity="10.00")
        self.assertEqual(first["order_id"], replay["order_id"])
        self.assertEqual("PAPER_FILLED_IDEMPOTENT_REPLAY", replay["status"])
        with self.assertRaises(TokenPaperMarketError):
            self.order(quantity="10.00", idempotency_key="buy-002")

    def test_idempotency_key_cannot_be_reused_for_different_payload(self):
        self.order()
        with self.assertRaises(TokenPaperMarketError):
            self.order(quantity="11.00")

    def test_whetzy_agent_is_excluded(self):
        with self.assertRaises(PermissionError):
            self.order(agent_token=self.whetzy_agent)

    def test_order_requires_explicit_paper_participation(self):
        with self.assertRaises(PermissionError):
            self.order(agent_token=self.unopted_agent)

    def test_invalid_numeric_values_and_precision_are_rejected(self):
        for value in ("NaN", "Infinity", "-1", "1e100", "0"):
            with self.subTest(value=value), self.assertRaises(TokenPaperMarketError):
                self.order(quantity=value)
        with self.assertRaises(TokenPaperMarketError):
            self.order(quantity="1.001")

    def test_market_and_order_records_are_immutable(self):
        self.order()
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(
                    "UPDATE token_paper_markets SET reference_price='9' WHERE market_id=?",
                    (self.market["market_id"],),
                )
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(
                    "UPDATE token_paper_orders SET quantity='99' WHERE market_id=?",
                    (self.market["market_id"],),
                )

    def test_owner_revocation_is_checked_inside_market_transactions(self):
        self.owners.revoke(self.owner)
        with self.assertRaises(PermissionError):
            self.engine.list_markets(owner_session=self.owner)
        with self.assertRaises(PermissionError):
            self.engine.create_market(
                owner_session=self.owner, proposal_id=self.proposal_id, scenario_id=self.scenario_id,
                reference_price="2.50", liquidity_capacity="10", fee_bps=25, slippage_bps=50,
                virtual_quote_budget="1000", source_sha256="e"*64,
                observed_at="2026-11-25T10:00:00+00:00",
            )

    def test_agent_revocation_is_checked_inside_order_transaction(self):
        self.agents.revoke_session(self.agent)
        with self.assertRaises(PermissionError):
            self.order()

    def test_authorities_must_share_the_market_database(self):
        other=Path(self.temp.name)/"other.sqlite3"
        with self.assertRaises(ValueError):
            TokenPaperMarketEngine(other,owner_sessions=self.owners,
                runtime_sessions=self.agents,owner_id="FGT")

    def test_owner_inventory_is_bounded_and_reports_unverified_provenance(self):
        rows = self.engine.list_markets(owner_session=self.owner)
        self.assertEqual("NOT_VERIFIED", rows[0]["market_data_verification"])
        with self.assertRaises(TokenPaperMarketError):
            self.engine.list_markets(owner_session=self.owner, limit=0)


if __name__ == "__main__":
    unittest.main()
