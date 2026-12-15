from __future__ import annotations
import hashlib, json, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from wi.artifact_vault import EncryptedArtifactVault
from wi.founder_portfolio_reconciliation import FounderPortfolioReconciliationError, FounderPortfolioReconciliationRegistry
from wi.founder_portfolio_snapshots import FounderPortfolioSnapshotRegistry
from wi.ledger import EventLedger

class OwnerSessions:
    def __init__(self, database):
        self.database=str(Path(database).resolve())
        self.revoked=False
        import sqlite3
        with sqlite3.connect(self.database) as db:
            db.executescript("""
                CREATE TABLE owner_session_key_states(owner_id TEXT PRIMARY KEY, fingerprint TEXT, rotated_at TEXT);
                INSERT INTO owner_session_key_states VALUES('FGT','test-fingerprint','now');
                CREATE TABLE owner_sessions(nonce TEXT PRIMARY KEY, owner_id TEXT, issued_at INTEGER,
                    expires_at INTEGER, created_at TEXT, revoked_at TEXT);
            """)
    def verify(self, token, *, _connection=None):
        if token!="owner" or self.revoked:raise PermissionError("invalid or revoked owner")
        if _connection is None or not _connection.in_transaction:raise RuntimeError("transaction-bound verification required")
        return SimpleNamespace(owner_id="FGT")

class Cipher:
    def encrypt(self, value): return b"enc:" + value[::-1]
    def decrypt(self, value):
        if not value.startswith(b"enc:"): raise ValueError("invalid ciphertext")
        return value[4:][::-1]

class FounderPortfolioReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.personal_db=self.root/"personal"/"personal.sqlite3";self.operational_db=self.root/"wi.sqlite3"
        self.owner_sessions=OwnerSessions(self.operational_db)
        ledger=EventLedger(self.personal_db)
        self.vault=EncryptedArtifactVault(self.personal_db,self.root/"personal"/"artifacts",
            ledger,owner_id="FGT",encryption_provider=Cipher())
        self.snapshots=FounderPortfolioSnapshotRegistry(self.personal_db,
            operational_database=self.operational_db,owner_sessions=self.owner_sessions,artifact_vault=self.vault)
        self.snapshot=self.snapshots.create_snapshot(owner_session="owner",
            source_payload={"positions":[{"symbol":"ABC","quantity":"2","market_value":"120.00"}]},
            source_as_of="2026-11-24T10:00:00Z",currency="EUR",account_pseudonym="alias")
        self.registry=FounderPortfolioReconciliationRegistry(str(self.personal_db),
            owner_sessions=self.owner_sessions,snapshot_registry=self.snapshots,artifact_vault=self.vault)

    def tearDown(self): self.temp.cleanup()

    def test_source_bound_records_and_unknowns_are_preserved(self):
        raw={"symbol":"ABC","quantity":"2","market_value":"120.00"}
        digest=hashlib.sha256(json.dumps(raw,sort_keys=True,separators=(",",":"),
            ensure_ascii=False,allow_nan=False).encode()).hexdigest()
        records=[
            {"record_id":"position-1","record_type":"POSITION","subject_ref":"ABC",
             "quantity":"2","quantity_unit":"SHARES","amount":"120.00","currency":"EUR",
             "provenance_state":"SOURCE_REPORTED","source_path":"/positions/0","source_value_sha256":digest},
            {"record_id":"cost-basis-1","record_type":"COST_BASIS","amount":None,"quantity":None,
             "currency":"EUR","provenance_state":"UNKNOWN","unknown_reason":"No verified cost-basis evidence"}]
        result=self.registry.create_reconciliation(owner_session="owner",
            snapshot_id=self.snapshot["snapshot_id"],records=records)
        self.assertEqual(result["unknown_or_disputed_count"],1)
        report=self.registry.read_reconciliation(owner_session="owner",
            reconciliation_id=result["reconciliation_id"])
        self.assertTrue(report["unknowns_preserved"]);self.assertFalse(report["ownership_verified"])
        self.assertEqual(report["records"][1]["provenance_state"],"UNKNOWN")

    def test_revocation_during_vault_write_prevents_reconciliation_receipt(self):
        original_put=self.vault.put
        def revoke_after_encryption(*args,**kwargs):
            artifact=original_put(*args,**kwargs)
            self.owner_sessions.revoked=True
            return artifact
        self.vault.put=revoke_after_encryption
        records=[{"record_id":"unknown-1","record_type":"POSITION","provenance_state":"UNKNOWN",
            "unknown_reason":"No verified data"}]
        with self.assertRaises(PermissionError):
            self.registry.create_reconciliation(owner_session="owner",
                snapshot_id=self.snapshot["snapshot_id"],records=records)
        import sqlite3
        with sqlite3.connect(self.personal_db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM founder_portfolio_reconciliations").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM founder_portfolio_reconciliation_events").fetchone()[0],0)

    def test_reconciliation_requires_same_owner_authority_as_snapshot_registry(self):
        other=OwnerSessions(self.root/"other.sqlite3")
        with self.assertRaises(ValueError):
            FounderPortfolioReconciliationRegistry(str(self.personal_db),owner_sessions=other,
                snapshot_registry=self.snapshots,artifact_vault=self.vault)

    def test_mismatched_source_digest_is_rejected(self):
        records=[{"record_id":"p1","record_type":"POSITION","provenance_state":"SOURCE_REPORTED",
            "source_path":"/positions/0","source_value_sha256":"0"*64}]
        with self.assertRaises(FounderPortfolioReconciliationError):
            self.registry.create_reconciliation(owner_session="owner",
                snapshot_id=self.snapshot["snapshot_id"],records=records)

    def test_unknown_values_cannot_contain_amounts(self):
        records=[{"record_id":"u1","record_type":"CASH","provenance_state":"UNKNOWN",
            "amount":"100.00","unknown_reason":"unknown"}]
        with self.assertRaises(FounderPortfolioReconciliationError):
            self.registry.create_reconciliation(owner_session="owner",
                snapshot_id=self.snapshot["snapshot_id"],records=records)

    def test_floats_are_rejected(self):
        records=[{"record_id":"u1","record_type":"CASH","provenance_state":"MANUALLY_ENTERED",
            "amount":100.0,"currency":"EUR","evidence_sha256":"a"*64}]
        with self.assertRaises(FounderPortfolioReconciliationError):
            self.registry.create_reconciliation(owner_session="owner",
                snapshot_id=self.snapshot["snapshot_id"],records=records)

    def test_invalid_owner_cannot_read(self):
        with self.assertRaises(PermissionError): self.registry.list_reconciliations(owner_session="agent")

    def test_normalized_subject_is_not_stored_in_plaintext_metadata(self):
        records=[{"record_id":"p1","record_type":"POSITION","subject_ref":"PRIVATE-SUBJECT",
            "provenance_state":"UNKNOWN","unknown_reason":"No evidence"}]
        self.registry.create_reconciliation(owner_session="owner",
            snapshot_id=self.snapshot["snapshot_id"],records=records)
        self.assertNotIn(b"PRIVATE-SUBJECT",self.personal_db.read_bytes())

if __name__=="__main__": unittest.main()
