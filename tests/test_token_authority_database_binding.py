from __future__ import annotations

import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.owner_auth import OwnerAuthenticationError, OwnerSessionAuthority
from wi.runtime import AgentPrincipal, RuntimeDenied, SessionAuthority
from wi.token_contract_specs import TokenContractSpecRegistry
from wi.token_disclosures import TokenDisclosureRegistry
from wi.token_paper_market import TokenPaperMarketEngine
from wi.token_participation import TokenParticipationRegistry
from wi.token_readiness import TokenReadinessRegistry
from wi.token_readiness_overview import TokenReadinessOverview
from wi.token_readiness_reviews import TokenReadinessReviewRegistry
from wi.tokenomics_scenarios import TokenomicsScenarioEngine


class TokenAuthorityDatabaseBindingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.database = root / "canonical.sqlite3"
        self.other_database = root / "other.sqlite3"
        self.owners = OwnerSessionAuthority(
            b"token-database-binding-owner-secret-32bytes",
            self.database, owner_id="FGT", ttl_seconds=300,
        )
        self.agents = SessionAuthority(
            b"token-database-binding-agent-secret-32bytes",
            [AgentPrincipal("reviewer", "v1", ("research",), ("read",))],
            database=self.database,
        )
        self.other_agents = SessionAuthority(
            b"token-database-binding-other-agent-secret-32bytes",
            [AgentPrincipal("reviewer", "v1", ("research",), ("read",))],
            database=self.other_database,
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_owner_only_token_services_reject_a_different_database(self):
        factories = (
            lambda: TokenReadinessRegistry(self.other_database, owner_sessions=self.owners),
            lambda: TokenomicsScenarioEngine(self.other_database, owner_sessions=self.owners),
            lambda: TokenDisclosureRegistry(self.other_database, owner_sessions=self.owners),
            lambda: TokenContractSpecRegistry(self.other_database, owner_sessions=self.owners),
            lambda: TokenReadinessOverview(self.other_database, owner_sessions=self.owners),
        )
        for factory in factories:
            with self.subTest(factory=factory):
                with self.assertRaises(ValueError):
                    factory()

    def test_owner_only_token_services_reject_authorities_without_database_identity(self):
        class AuthorityWithoutDatabase:
            def verify(self, token, *, _connection=None):
                raise PermissionError("test double")

        factories = (
            lambda: TokenReadinessRegistry(self.database, owner_sessions=AuthorityWithoutDatabase()),
            lambda: TokenomicsScenarioEngine(self.database, owner_sessions=AuthorityWithoutDatabase()),
            lambda: TokenDisclosureRegistry(self.database, owner_sessions=AuthorityWithoutDatabase()),
            lambda: TokenContractSpecRegistry(self.database, owner_sessions=AuthorityWithoutDatabase()),
            lambda: TokenReadinessOverview(self.database, owner_sessions=AuthorityWithoutDatabase()),
        )
        for factory in factories:
            with self.subTest(factory=factory):
                with self.assertRaises(ValueError):
                    factory()

    def test_owner_and_agent_token_services_reject_a_different_runtime_database(self):
        factories = (
            lambda: TokenPaperMarketEngine(self.database, owner_sessions=self.owners, runtime_sessions=self.other_agents),
            lambda: TokenParticipationRegistry(self.database, owner_sessions=self.owners, runtime_sessions=self.other_agents),
            lambda: TokenReadinessReviewRegistry(self.database, owner_sessions=self.owners, runtime_sessions=self.other_agents),
        )
        for factory in factories:
            with self.subTest(factory=factory):
                with self.assertRaises(ValueError):
                    factory()

    def test_owner_and_agent_token_services_reject_a_different_owner_database(self):
        other_owners = OwnerSessionAuthority(
            b"token-database-binding-other-owner-secret-32bytes",
            self.other_database, owner_id="FGT", ttl_seconds=300,
        )
        factories = (
            lambda: TokenPaperMarketEngine(self.database, owner_sessions=other_owners, runtime_sessions=self.agents),
            lambda: TokenParticipationRegistry(self.database, owner_sessions=other_owners, runtime_sessions=self.agents),
            lambda: TokenReadinessReviewRegistry(self.database, owner_sessions=other_owners, runtime_sessions=self.agents),
        )
        for factory in factories:
            with self.subTest(factory=factory):
                with self.assertRaises(ValueError):
                    factory()


    def test_owner_and_runtime_revocation_serialize_behind_active_authorization_transaction(self):
        owner_token = self.owners.issue()
        agent_token = self.agents.issue("reviewer")

        with sqlite3.connect(self.database) as authorized:
            authorized.execute("BEGIN IMMEDIATE")
            self.owners.verify(owner_token, _connection=authorized)
            self.agents.verify(agent_token, _connection=authorized)

            # A competing writer cannot revoke either session while the
            # protected operation holds its SQLite write transaction.
            with sqlite3.connect(self.database, timeout=0) as competing:
                with self.assertRaises(sqlite3.OperationalError):
                    competing.execute("BEGIN IMMEDIATE")
            authorized.commit()

        self.owners.revoke(owner_token)
        self.agents.revoke_session(agent_token)
        with sqlite3.connect(self.database) as verification:
            verification.execute("BEGIN")
            with self.assertRaises(OwnerAuthenticationError):
                self.owners.verify(owner_token, _connection=verification)
            with self.assertRaises(RuntimeDenied):
                self.agents.verify(agent_token, _connection=verification)

    def test_dual_authority_services_reject_missing_database_identity(self):
        class AuthorityWithoutDatabase:
            def verify(self, token, *, _connection=None):
                raise PermissionError("test double")

        missing = AuthorityWithoutDatabase()
        factories = (
            lambda: TokenPaperMarketEngine(self.database, owner_sessions=missing, runtime_sessions=self.agents),
            lambda: TokenParticipationRegistry(self.database, owner_sessions=missing, runtime_sessions=self.agents),
            lambda: TokenReadinessReviewRegistry(self.database, owner_sessions=missing, runtime_sessions=self.agents),
            lambda: TokenPaperMarketEngine(self.database, owner_sessions=self.owners, runtime_sessions=missing),
            lambda: TokenParticipationRegistry(self.database, owner_sessions=self.owners, runtime_sessions=missing),
            lambda: TokenReadinessReviewRegistry(self.database, owner_sessions=self.owners, runtime_sessions=missing),
        )
        for factory in factories:
            with self.subTest(factory=factory):
                with self.assertRaises(ValueError):
                    factory()

    def test_copied_authority_database_does_not_bypass_canonical_binding(self):
        owner_token = self.owners.issue()
        agent_token = self.agents.issue("reviewer")
        copied_database = Path(self.temp.name) / "copied-authority.sqlite3"
        shutil.copy2(self.database, copied_database)

        # Revocation updates only the canonical database; the copied snapshot
        # still contains active rows and can verify both signed tokens.
        self.owners.revoke(owner_token)
        self.agents.revoke_session(agent_token)

        with sqlite3.connect(copied_database) as db:
            self.assertGreater(
                db.execute("SELECT COUNT(*) FROM owner_sessions").fetchone()[0], 0
            )
            self.assertGreater(
                db.execute("SELECT COUNT(*) FROM runtime_sessions").fetchone()[0], 0
            )
            db.execute("BEGIN")
            self.assertEqual(self.owners.verify(owner_token, _connection=db).owner_id, "FGT")
            _, copied_principal = self.agents.verify(agent_token, _connection=db)
            self.assertEqual(copied_principal.agent_id, "reviewer")
        factories = (
            lambda: TokenReadinessRegistry(copied_database, owner_sessions=self.owners),
            lambda: TokenomicsScenarioEngine(copied_database, owner_sessions=self.owners),
            lambda: TokenDisclosureRegistry(copied_database, owner_sessions=self.owners),
            lambda: TokenContractSpecRegistry(copied_database, owner_sessions=self.owners),
            lambda: TokenReadinessOverview(copied_database, owner_sessions=self.owners),
            lambda: TokenPaperMarketEngine(copied_database, owner_sessions=self.owners, runtime_sessions=self.agents),
            lambda: TokenParticipationRegistry(copied_database, owner_sessions=self.owners, runtime_sessions=self.agents),
            lambda: TokenReadinessReviewRegistry(copied_database, owner_sessions=self.owners, runtime_sessions=self.agents),
        )
        for factory in factories:
            with self.subTest(factory=factory):
                with self.assertRaises(ValueError):
                    factory()


if __name__ == "__main__":
    unittest.main()
