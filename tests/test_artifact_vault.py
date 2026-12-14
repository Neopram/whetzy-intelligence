import tempfile
import unittest
import sqlite3
from unittest.mock import patch
from pathlib import Path
from wi.artifact_vault import ArtifactAccessDenied, EncryptedArtifactVault
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, SessionAuthority


class TestCipher:
    def encrypt(self, plaintext):
        return bytes(value ^ 0x5A for value in plaintext)

    def decrypt(self, ciphertext):
        return bytes(value ^ 0x5A for value in ciphertext)


class ArtifactVaultTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.db = self.root / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.vault = EncryptedArtifactVault(self.db, self.root / "vault",
            self.ledger, owner_id="FGT", encryption_provider=TestCipher())

    def tearDown(self):
        self.tmp.cleanup()

    def put(self):
        return self.vault.put({"result":"classified evidence"}, actor_id="agent-a",
            department="research", allowed_agents=["agent-a"],
            data_class="CONFIDENTIAL", retention_days=30)

    def test_constructor_rejects_incompatible_legacy_artifact_schema_atomically(self):
        database = self.root / "legacy-artifacts.sqlite3"
        ledger = EventLedger(database)
        with sqlite3.connect(database) as db:
            db.execute("CREATE TABLE protected_artifacts(digest TEXT PRIMARY KEY)")
        with self.assertRaisesRegex(RuntimeError, "missing required columns"):
            EncryptedArtifactVault(database, self.root / "legacy-vault", ledger,
                owner_id="FGT", encryption_provider=TestCipher())
        with sqlite3.connect(database) as db:
            tables = {row[0] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertNotIn("artifact_audit_outbox", tables)
        self.assertNotIn("artifact_file_recovery", tables)

    def test_encrypted_write_and_acl_read(self):
        item = self.put()
        self.assertEqual(item["encryption_state"], "ENCRYPTED")
        value = self.vault.get(artifact_ref=item["artifact_ref"], agent_id="agent-a",
            department="research", max_data_class="CONFIDENTIAL")
        self.assertEqual(value["result"], "classified evidence")
        with self.assertRaises(ArtifactAccessDenied):
            self.vault.get(artifact_ref=item["artifact_ref"], agent_id="agent-b",
                department="research", max_data_class="RESTRICTED")


    def test_owner_grants_scoped_expiring_and_revocable_academy_review_access(self):
        owner=OwnerSessionAuthority(b"artifact-review-owner-secret-32-bytes",self.db,owner_id="FGT")
        owner_token=owner.issue()
        runtime=SessionAuthority(b"artifact-review-runtime-secret-32-bytes",
            [AgentPrincipal("reviewer","runtime-1",("research",),("academy-assessor",))],self.db)
        owner_transaction_checks=[]
        original_verify=owner.verify
        def verify_in_transaction(token,*,_connection=None):
            owner_transaction_checks.append(
                _connection is not None and _connection.in_transaction
            )
            return original_verify(token,_connection=_connection)
        vault=EncryptedArtifactVault(self.db,self.root/"review-vault",self.ledger,
            owner_id="FGT",encryption_provider=TestCipher(),
            owner_sessions=owner,runtime_sessions=runtime)
        item=vault.put({"answer":"learner work"},actor_id="learner",department="research",
            allowed_agents=["learner"],data_class="INTERNAL",retention_days=30)
        with patch.object(owner,"verify",side_effect=verify_in_transaction):
            grant=vault.grant_review_access(owner_token=owner_token,
                artifact_ref=item["artifact_ref"],learner_id="learner",assessor_id="reviewer",
                department="research",review_case_id="assessment-01",reason_ref="owner-review:case-01")
        self.assertEqual(grant["status"],"GRANTED")
        with self.assertRaises(ArtifactAccessDenied):
            vault.grant_review_access(owner_token=owner_token,
                artifact_ref=item["artifact_ref"],learner_id="learner",assessor_id="reviewer",
                department="research",review_case_id="assessment-01",reason_ref="owner-review:duplicate")
        value=vault.get_for_review(artifact_ref=item["artifact_ref"],assessor_id="reviewer",
            department="research",learner_id="learner",review_case_id="assessment-01")
        self.assertEqual(value,{"answer":"learner work"})
        with self.assertRaises(ArtifactAccessDenied):
            vault.get_for_review(artifact_ref=item["artifact_ref"],assessor_id="reviewer",
                department="research",learner_id="learner",review_case_id="assessment-02")
        with patch.object(owner,"verify",side_effect=verify_in_transaction):
            revoked=vault.revoke_review_access(owner_token=owner_token,grant_id=grant["grant_id"],
                reason_ref="owner-review:revoke-01")
        self.assertTrue(owner_transaction_checks)
        self.assertTrue(all(owner_transaction_checks))
        self.assertEqual(revoked["status"],"REVOKED")
        with self.assertRaises(ArtifactAccessDenied):
            vault.get_for_review(artifact_ref=item["artifact_ref"],assessor_id="reviewer",
                department="research",learner_id="learner",review_case_id="assessment-01")
        with sqlite3.connect(self.db) as db:
            events=db.execute("""SELECT event_type FROM artifact_review_grant_events
                WHERE grant_id=? ORDER BY event_id""",(grant["grant_id"],)).fetchall()
        self.assertEqual([x[0] for x in events],["GRANTED","REVOKED"])

    def test_missing_encryption_provider_fails_closed(self):
        vault = EncryptedArtifactVault(self.db, self.root / "no-key",
            self.ledger, owner_id="FGT")
        self.assertFalse(vault.protection_ready)
        with self.assertRaises(RuntimeError):
            vault.put({"x":1}, actor_id="agent-a", department="research",
                allowed_agents=["agent-a"])

    def test_backup_verification_and_owner_restore(self):
        item = self.put()
        backup = self.root / "backup"
        self.vault.backup(backup)
        verified = self.vault.verify_backup(backup)
        self.assertTrue(verified["valid"])
        with self.assertRaises(PermissionError):
            self.vault.restore_backup(owner_id="agent-a", source=backup)
        restored = self.vault.restore_backup(owner_id="FGT", source=backup)
        self.assertEqual(restored["restored"], 1)

    def test_tampered_backup_is_rejected(self):
        self.put()
        backup = self.root / "backup"
        self.vault.backup(backup)
        manifest = __import__("json").loads((backup / "manifest.json").read_text())
        artifact = backup / manifest["artifacts"][0]["relative_path"]
        artifact.write_bytes(b"tampered")
        with self.assertRaises(RuntimeError):
            self.vault.verify_backup(backup)


    def test_artifact_write_is_byte_metered_and_idempotent(self):
        import time
        from wi.resource_budgets import ResourceBudgetLedger
        budgets=ResourceBudgetLedger(self.db,self.ledger,owner_id="FGT")
        period=time.strftime("%Y-%m-%d",time.gmtime())
        budgets.set_limit(owner_id="FGT",dimension="storage",scope_id="artifact-vault",
            period=period,max_units=10000)
        vault=EncryptedArtifactVault(self.db,self.root/"metered-vault",self.ledger,
            owner_id="FGT",encryption_provider=TestCipher(),resource_budgets=budgets)
        value={"result":"metered bytes"}
        first=vault.put(value,actor_id="agent-a",department="research",allowed_agents=["agent-a"])
        second=vault.put(value,actor_id="agent-a",department="research",allowed_agents=["agent-a"])
        self.assertTrue(second["idempotent"])
        self.assertEqual(first["artifact_hash"],second["artifact_hash"])
        with sqlite3.connect(self.db) as db:
            rows=db.execute("SELECT status,reserved_units,actual_units FROM resource_dimension_reservations WHERE dimension='storage'").fetchall()
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0][0],"SETTLED")
        self.assertEqual(rows[0][1],rows[0][2])

    def test_artifact_write_fails_closed_without_storage_budget(self):
        from wi.resource_budgets import ResourceBudgetDenied, ResourceBudgetLedger
        budgets=ResourceBudgetLedger(self.db,self.ledger,owner_id="FGT")
        vault=EncryptedArtifactVault(self.db,self.root/"unbudgeted-vault",self.ledger,
            owner_id="FGT",encryption_provider=TestCipher(),resource_budgets=budgets)
        with self.assertRaises(ResourceBudgetDenied):
            vault.put({"result":"must not persist"},actor_id="agent-a",
                department="research",allowed_agents=["agent-a"])
        self.assertEqual(list((self.root/"unbudgeted-vault").glob("**/*.enc")),[])


    def test_owner_legal_hold_prevents_expiry_until_released(self):
        from datetime import datetime, timedelta, timezone
        result = self.vault.put({"record":"legal hold"}, actor_id="agent-a",
            department="research", allowed_agents=["agent-a"], retention_days=1)
        with self.assertRaises(PermissionError):
            self.vault.set_legal_hold(owner_id="agent-a",
                artifact_ref=result["artifact_ref"], held=True, reason_code="legal_case")
        held = self.vault.set_legal_hold(owner_id="FGT",
            artifact_ref=result["artifact_ref"], held=True, reason_code="legal_case")
        self.assertTrue(held["legal_hold"])
        future = datetime.now(timezone.utc) + timedelta(days=2)
        self.assertEqual(self.vault.retention_sweep(owner_id="FGT", now=future), 0)
        released = self.vault.set_legal_hold(owner_id="FGT",
            artifact_ref=result["artifact_ref"], held=False, reason_code="hold_released")
        self.assertFalse(released["legal_hold"])
        self.assertEqual(self.vault.retention_sweep(owner_id="FGT", now=future), 1)

    def test_retention_is_owner_gated_and_removes_expired_files(self):
        item = self.vault.put({"x":1}, actor_id="agent-a", department="research",
            allowed_agents=["agent-a"], retention_days=1)
        with self.assertRaises(PermissionError):
            self.vault.retention_sweep(owner_id="agent-a")
        from datetime import datetime, timedelta, timezone
        now = datetime.now(timezone.utc) + timedelta(days=2)
        self.assertEqual(self.vault.retention_sweep(owner_id="FGT", now=now), 1)
        with self.assertRaises(ArtifactAccessDenied):
            self.vault.get(artifact_ref=item["artifact_ref"], agent_id="agent-a",
                department="research", max_data_class="INTERNAL")


    def test_retention_preview_excludes_legal_holds_without_mutation(self):
        from datetime import datetime, timedelta, timezone
        first=self.put();held=self.put()
        self.vault.set_legal_hold(owner_id="FGT",artifact_ref=held["artifact_ref"],
            held=True,reason_code="litigation_hold")
        expired=(datetime.now(timezone.utc)-timedelta(days=1)).isoformat().replace("+00:00","Z")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE protected_artifacts SET expires_at=?",(expired,))
        preview=self.vault.retention_preview(owner_id="FGT",
            now=datetime.now(timezone.utc),limit=1)
        self.assertEqual(preview["artifacts_eligible"],1)
        self.assertEqual(preview["artifacts_in_next_batch"],1)
        self.assertEqual(preview["legal_hold_artifacts_excluded"],1)
        self.assertTrue(preview["read_only"])
        self.assertFalse(preview["deletion_performed"])
        with sqlite3.connect(self.db) as db:
            rows=db.execute("SELECT enabled,legal_hold FROM protected_artifacts ORDER BY digest").fetchall()
        self.assertEqual(sum(row[0] for row in rows),2)
        self.assertEqual(sum(row[1] for row in rows),1)


    def test_read_audit_failure_denies_plaintext_and_reconciles_outbox(self):
        owner=OwnerSessionAuthority(b"artifact-audit-owner-secret-32-bytes",self.db,owner_id="FGT")
        owner_token=owner.issue()
        vault=EncryptedArtifactVault(self.db,self.root/"audit-vault",self.ledger,
            owner_id="FGT",encryption_provider=TestCipher(),owner_sessions=owner)
        item=vault.put({"secret":"must not escape without audit"},actor_id="agent-a",
            department="research",allowed_agents=["agent-a"],data_class="INTERNAL")
        with patch.object(self.ledger,"append_in_transaction",side_effect=OSError("ledger unavailable")):
            with self.assertRaises(ArtifactAccessDenied):
                vault.get(artifact_ref=item["artifact_ref"],agent_id="agent-a",
                    department="research",max_data_class="INTERNAL")
        with sqlite3.connect(self.db) as db:
            pending=db.execute("SELECT COUNT(*) FROM artifact_audit_outbox WHERE status='PENDING'").fetchone()[0]
        self.assertEqual(pending,1)
        self.assertEqual({"reconciled":1,"pending":0},
            vault.reconcile_audit_outbox(owner_token=owner_token))
        self.assertTrue(self.ledger.verify_chain()[0])



    def test_vault_rejects_split_owner_authority_database(self):
        other_db=self.root/"other-owner.sqlite3"
        owner=OwnerSessionAuthority(b"artifact-other-owner-secret-32-bytes",other_db,owner_id="FGT")
        with self.assertRaisesRegex(ValueError,"must share one database"):
            EncryptedArtifactVault(self.db,self.root/"split-vault",self.ledger,
                owner_id="FGT",encryption_provider=TestCipher(),owner_sessions=owner)



    def test_owner_reconciles_only_stale_unreferenced_ciphertext(self):
        import os
        import time
        owner = OwnerSessionAuthority(
            b"artifact-orphan-owner-secret-32-bytes", self.db, owner_id="FGT")
        token = owner.issue()
        vault = EncryptedArtifactVault(self.db, self.root / "orphan-vault",
            self.ledger, owner_id="FGT", encryption_provider=TestCipher(),
            owner_sessions=owner)
        live = vault.put({"live": True}, actor_id="agent-a",
            department="research", allowed_agents=["agent-a"])
        held = vault.put({"legal_hold": True}, actor_id="agent-a",
            department="research", allowed_agents=["agent-a"])
        vault.set_legal_hold(owner_id="FGT",artifact_ref=held["artifact_ref"],
            held=True,reason_code="retention_hold")
        held_path = vault.root / held["artifact_ref"][7:][:2] / (held["artifact_ref"][7:][2:] + ".enc")
        live_path = vault.root / live["artifact_ref"][7:][:2] / (live["artifact_ref"][7:][2:] + ".enc")
        orphan_digest = "ab" + ("c" * 62)
        orphan = vault.root / orphan_digest[:2] / (orphan_digest[2:] + ".enc")
        orphan.parent.mkdir(parents=True, exist_ok=True)
        orphan.write_bytes(b"orphan ciphertext")
        old = time.time() - 7200
        os.utime(orphan, (old, old))
        retired = vault.put({"retention": "expired"}, actor_id="agent-a",
            department="research", allowed_agents=["agent-a"])
        retired_digest = retired["artifact_ref"][7:]
        retired_path = vault.root / retired_digest[:2] / (retired_digest[2:] + ".enc")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE protected_artifacts SET enabled=0 WHERE digest=?", (retired_digest,))
        os.utime(retired_path, (old, old))
        os.utime(held_path, (old, old))
        fresh_digest = "de" + ("f" * 62)
        fresh = vault.root / fresh_digest[:2] / (fresh_digest[2:] + ".enc")
        fresh.parent.mkdir(parents=True, exist_ok=True)
        fresh.write_bytes(b"fresh ciphertext")
        with self.assertRaises(PermissionError):
            vault.reconcile_orphan_files(owner_token="invalid-owner-token", min_age_seconds=3600)
        result = vault.reconcile_orphan_files(owner_token=token, min_age_seconds=3600)
        self.assertEqual(result, {"discovered": 2, "deleted": 2, "pending": 0})
        self.assertFalse(orphan.exists())
        self.assertFalse(retired_path.exists())
        self.assertTrue(fresh.exists())
        self.assertTrue(live_path.exists())
        self.assertTrue(held_path.exists(), "legal-hold ciphertext must never be treated as an orphan")
        with sqlite3.connect(self.db) as db:
            status = db.execute("SELECT status FROM artifact_file_recovery").fetchone()[0]
        self.assertEqual(status, "DELETED")
        self.assertTrue(self.ledger.verify_chain()[0])



    def test_backup_manifest_rejects_digest_path_mismatch(self):
        import json
        self.put()
        backup = self.root / "unsafe-backup"
        self.vault.backup(backup)
        manifest_path = backup / "manifest.json"
        manifest = json.loads(manifest_path.read_text("utf-8"))
        manifest["artifacts"][0]["relative_path"] = "../../outside.enc"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaises(ValueError):
            self.vault.verify_backup(backup)

    def test_restore_audit_failure_leaves_recoverable_unreferenced_ciphertext(self):
        from unittest.mock import patch
        from wi.owner_auth import OwnerSessionAuthority
        item = self.put()
        backup = self.root / "restore-source"
        self.vault.backup(backup)
        restore_db = self.root / "restore-target.sqlite3"
        restore_ledger = EventLedger(restore_db)
        owner = OwnerSessionAuthority(
            b"artifact-restore-owner-secret-32-bytes", restore_db, owner_id="FGT")
        token = owner.issue()
        restored_root = self.root / "restored-vault"
        restored_vault = EncryptedArtifactVault(restore_db, restored_root,
            restore_ledger, owner_id="FGT", encryption_provider=TestCipher(),
            owner_sessions=owner)
        with patch.object(restore_ledger, "append_in_transaction",
                          side_effect=OSError("restore audit unavailable")):
            with self.assertRaises(OSError):
                restored_vault.restore_backup(owner_id="FGT", source=backup)
        digest = item["artifact_hash"]
        restored_file = restored_root / digest[:2] / (digest[2:] + ".enc")
        self.assertTrue(restored_file.exists())
        with sqlite3.connect(restore_db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM protected_artifacts").fetchone()[0], 0)
        result = restored_vault.reconcile_orphan_files(
            owner_token=token, min_age_seconds=0)
        self.assertEqual(result, {"discovered": 1, "deleted": 1, "pending": 0})
        self.assertFalse(restored_file.exists())
        self.assertTrue(restore_ledger.verify_chain()[0])


if __name__ == "__main__":
    unittest.main()
