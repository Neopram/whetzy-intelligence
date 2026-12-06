from __future__ import annotations

import hashlib
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from wi.artifact_vault import EncryptedArtifactVault
from wi.founder_portfolio_snapshots import FounderPortfolioIntakeError, FounderPortfolioSnapshotRegistry
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority


class OwnerSessions:
    def __init__(self, database):
        self.database = str(Path(database).resolve())
        self.revoked = False
        with sqlite3.connect(self.database) as db:
            db.executescript("""
                CREATE TABLE owner_session_key_states(owner_id TEXT PRIMARY KEY, fingerprint TEXT, rotated_at TEXT);
                INSERT INTO owner_session_key_states VALUES('FGT','test-fingerprint','now');
                CREATE TABLE owner_sessions(nonce TEXT PRIMARY KEY, owner_id TEXT, issued_at INTEGER,
                    expires_at INTEGER, created_at TEXT, revoked_at TEXT);
            """)

    def verify(self, token, *, _connection=None):
        if token != "owner" or self.revoked:
            raise PermissionError("invalid owner")
        if _connection is None or not _connection.in_transaction:
            raise RuntimeError("transaction-bound verification required")
        return SimpleNamespace(owner_id="FGT")


class TestCipher:
    def encrypt(self, value):
        return b"test:" + value[::-1]

    def decrypt(self, value):
        if not value.startswith(b"test:"):
            raise ValueError("bad ciphertext")
        return value[5:][::-1]


class FounderPortfolioSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.operational_db = self.root / "wi_operating.sqlite3"
        self.personal_db = self.root / "founder_personal" / "founder_personal.sqlite3"
        self.owner_sessions = OwnerSessions(self.operational_db)
        self.personal_ledger = EventLedger(self.personal_db)
        self.vault = EncryptedArtifactVault(self.personal_db,
            self.root / "founder_personal" / "artifacts", self.personal_ledger,
            owner_id="FGT", encryption_provider=TestCipher())
        self.registry = FounderPortfolioSnapshotRegistry(self.personal_db,
            operational_database=self.operational_db, owner_sessions=self.owner_sessions,
            artifact_vault=self.vault)

    def tearDown(self):
        self.temp.cleanup()

    def test_snapshot_is_encrypted_and_owner_only(self):
        payload = {"positions": [{"symbol": "TEST", "quantity": "2"}],
                   "private_account_note": "do-not-log-this"}
        result = self.registry.create_snapshot(owner_session="owner",
            source_payload=payload, source_as_of="2026-11-24T12:00:00+02:00",
            currency="eur", account_pseudonym="my-private-alias")
        self.assertEqual(result["status"], "ENCRYPTED_OWNER_ONLY_SNAPSHOT")
        self.assertEqual(result["agent_access"], "DENIED")
        self.assertEqual(result["currency"], "EUR")
        self.assertEqual(result["source_sha256"], hashlib.sha256(
            __import__("json").dumps(payload, sort_keys=True, separators=(",", ":"),
                ensure_ascii=False, allow_nan=False).encode()).hexdigest())
        listed = self.registry.list_snapshots(owner_session="owner")
        self.assertFalse(listed["raw_source_included"])
        restored = self.registry.read_snapshot(owner_session="owner", snapshot_id=result["snapshot_id"])
        self.assertEqual(restored["source_payload"], payload)
        db_bytes = self.personal_db.read_bytes()
        self.assertNotIn(b"do-not-log-this", db_bytes)
        self.assertNotIn(b"my-private-alias", db_bytes)

    def test_revocation_during_vault_write_prevents_snapshot_receipt(self):
        original_put = self.vault.put
        def revoke_after_encryption(*args, **kwargs):
            artifact = original_put(*args, **kwargs)
            self.owner_sessions.revoked = True
            return artifact
        self.vault.put = revoke_after_encryption
        with self.assertRaises(PermissionError):
            self.registry.create_snapshot(owner_session="owner", source_payload={"x": 1},
                source_as_of="2026-11-24T12:00:00Z", currency="EUR", account_pseudonym="alias")
        with sqlite3.connect(self.personal_db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM founder_portfolio_snapshots").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM founder_portfolio_events").fetchone()[0], 0)

    def test_real_owner_authority_verifies_through_attached_operational_database(self):
        operational = self.root / "real-wi-operating.sqlite3"
        authority = OwnerSessionAuthority(b"x" * 32, operational, owner_id="FGT")
        token = authority.issue()
        registry = FounderPortfolioSnapshotRegistry(self.personal_db,
            operational_database=operational, owner_sessions=authority, artifact_vault=self.vault)
        result = registry.create_snapshot(owner_session=token, source_payload={"positions": []},
            source_as_of="2026-11-24T12:00:00Z", currency="EUR", account_pseudonym="alias")
        self.assertEqual(result["status"], "ENCRYPTED_OWNER_ONLY_SNAPSHOT")
        authority.revoke(token)
        with self.assertRaises(PermissionError):
            registry.list_snapshots(owner_session=token)

    def test_personal_database_cannot_shadow_owner_authority_tables(self):
        with sqlite3.connect(self.personal_db) as db:
            db.execute("CREATE VIEW owner_sessions AS SELECT 'shadow' AS nonce")
        with self.assertRaises(RuntimeError):
            self.registry.list_snapshots(owner_session="owner")

    def test_personal_write_transaction_serializes_operational_owner_revocation(self):
        connection = self.registry._authorized_connection(write=True)
        contender = sqlite3.connect(self.operational_db, timeout=0)
        try:
            with self.assertRaises(sqlite3.OperationalError):
                contender.execute("BEGIN IMMEDIATE")
        finally:
            contender.close()
            connection.rollback()
            connection.close()

    def test_owner_authority_database_must_match_declared_operational_database(self):
        other = self.root / "other.sqlite3"
        mismatched = OwnerSessions(other)
        with self.assertRaises(ValueError):
            FounderPortfolioSnapshotRegistry(self.personal_db, operational_database=self.operational_db,
                owner_sessions=mismatched, artifact_vault=self.vault)

    def test_invalid_owner_is_rejected(self):
        with self.assertRaises(PermissionError):
            self.registry.list_snapshots(owner_session="bad")

    def test_naive_timestamp_and_invalid_currency_are_rejected(self):
        with self.assertRaises(FounderPortfolioIntakeError):
            self.registry.create_snapshot(owner_session="owner", source_payload={"a": 1},
                source_as_of="2026-11-24T12:00:00", currency="EUR", account_pseudonym="alias")
        with self.assertRaises(FounderPortfolioIntakeError):
            self.registry.create_snapshot(owner_session="owner", source_payload={"a": 1},
                source_as_of="2026-11-24T12:00:00Z", currency="EURO", account_pseudonym="alias")

    def test_personal_database_cannot_equal_operational_database(self):
        with self.assertRaises(ValueError):
            FounderPortfolioSnapshotRegistry(self.operational_db,
                operational_database=self.operational_db, owner_sessions=self.owner_sessions,
                artifact_vault=self.vault)

    def test_unencrypted_vault_fails_closed(self):
        disabled_vault = SimpleNamespace(database=str(self.personal_db),
            owner_id="FGT", protection_ready=False)
        registry = FounderPortfolioSnapshotRegistry(self.personal_db,
            operational_database=self.operational_db, owner_sessions=self.owner_sessions,
            artifact_vault=disabled_vault)
        result = registry.create_snapshot(owner_session="owner", source_payload={"x": 1},
            source_as_of="2026-11-24T12:00:00Z", currency="EUR", account_pseudonym="alias")
        self.assertFalse(result["snapshot_created"])
        self.assertEqual(result["plaintext_fallback"], "FORBIDDEN")


if __name__ == "__main__":
    unittest.main()
