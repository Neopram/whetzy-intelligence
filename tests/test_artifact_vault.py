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
        self.owner_sessions = OwnerSessionAuthority(
            b"artifact-admin-owner-session-secret-32bytes", self.db, owner_id="FGT")
        self.owner_token = self.owner_sessions.issue()
        self.vault = EncryptedArtifactVault(self.db, self.root / "vault",
            self.ledger, owner_id="FGT", encryption_provider=TestCipher(),
            owner_sessions=self.owner_sessions)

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


    def test_configured_runtime_authority_requires_live_session_for_agent_reads(self):
        runtime=SessionAuthority(b"artifact-live-agent-session-secret-32bytes",
            [AgentPrincipal("agent-a","runtime-1",("research",),("research",))],self.db)
        vault=EncryptedArtifactVault(self.db,self.root/"live-agent-vault",self.ledger,
            owner_id="FGT",encryption_provider=TestCipher(),owner_sessions=self.owner_sessions,
            runtime_sessions=runtime)
        item=vault.put({"answer":"private agent evidence"},actor_id="agent-a",
            department="research",allowed_agents=["agent-a"],data_class="INTERNAL")
        with self.assertRaises(ArtifactAccessDenied):
            vault.get(item["artifact_ref"],agent_id="agent-a",department="research")
        token=runtime.issue("agent-a")
        original_verify=runtime.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(bool(_connection and _connection.in_transaction))
            return original_verify(value,_connection=_connection)
        with patch.object(runtime,"verify",side_effect=verify_in_transaction):
            value=vault.get(item["artifact_ref"],agent_id="agent-a",department="research",
                agent_token=token)
        self.assertEqual(value,{"answer":"private agent evidence"})
        self.assertEqual(observed,[True])
        runtime.revoke_session(token)
        with self.assertRaises(ArtifactAccessDenied):
            vault.get(item["artifact_ref"],agent_id="agent-a",department="research",
                agent_token=token)

    def test_owner_grants_scoped_expiring_and_revocable_academy_review_access(self):
        owner=self.owner_sessions
        owner_token=self.owner_token
        runtime=SessionAuthority(b"artifact-review-runtime-secret-32-bytes",
            [AgentPrincipal("reviewer","runtime-1",("research",),("academy-assessor",))],self.db)
        vault=EncryptedArtifactVault(self.db,self.root/"review-vault",self.ledger,
            owner_id="FGT",encryption_provider=TestCipher(),
            owner_sessions=owner,runtime_sessions=runtime)
        item=vault.put({"answer":"learner work"},actor_id="learner",department="research",
            allowed_agents=["learner"],data_class="INTERNAL",retention_days=30)
        grant=vault.grant_review_access(owner_token=owner_token,
            artifact_ref=item["artifact_ref"],learner_id="learner",assessor_id="reviewer",
            department="research",review_case_id="assessment-01",reason_ref="owner-review:case-01")
        reviewer_token=runtime.issue("reviewer")
        self.assertEqual(grant["status"],"GRANTED")
        with self.assertRaises(ArtifactAccessDenied):
            vault.grant_review_access(owner_token=owner_token,
                artifact_ref=item["artifact_ref"],learner_id="learner",assessor_id="reviewer",
                department="research",review_case_id="assessment-01",reason_ref="owner-review:duplicate")
        original_verify=runtime.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(bool(_connection and _connection.in_transaction))
            return original_verify(value,_connection=_connection)
        with patch.object(runtime,"verify",side_effect=verify_in_transaction):
            value=vault.get_for_review(artifact_ref=item["artifact_ref"],assessor_id="reviewer",
                department="research",learner_id="learner",review_case_id="assessment-01",
                assessor_token=reviewer_token)
        self.assertEqual(observed,[True])
        self.assertEqual(value,{"answer":"learner work"})
        owner_revalidated=vault.get_for_review(artifact_ref=item["artifact_ref"],
            assessor_id="reviewer",department="research",learner_id="learner",
            review_case_id="assessment-01",owner_token=owner_token)
        self.assertEqual(owner_revalidated,{"answer":"learner work"})
        revoked_token=runtime.issue("reviewer")
        runtime.revoke_session(revoked_token)
        with self.assertRaises(ArtifactAccessDenied):
            vault.get_for_review(artifact_ref=item["artifact_ref"],assessor_id="reviewer",
                department="research",learner_id="learner",review_case_id="assessment-01",
                assessor_token=revoked_token)
        with self.assertRaises(ArtifactAccessDenied):
            vault.get_for_review(artifact_ref=item["artifact_ref"],assessor_id="reviewer",
                department="research",learner_id="learner",review_case_id="assessment-01")
        with self.assertRaises(ArtifactAccessDenied):
            vault.get_for_review(artifact_ref=item["artifact_ref"],assessor_id="reviewer",
                department="research",learner_id="learner",review_case_id="assessment-02",
                assessor_token=reviewer_token)
        revoked=vault.revoke_review_access(owner_token=owner_token,grant_id=grant["grant_id"],
            reason_ref="owner-review:revoke-01")
        self.assertEqual(revoked["status"],"REVOKED")
        with self.assertRaises(ArtifactAccessDenied):
            vault.get_for_review(artifact_ref=item["artifact_ref"],assessor_id="reviewer",
                department="research",learner_id="learner",review_case_id="assessment-01",
                assessor_token=reviewer_token)
        with sqlite3.connect(self.db) as db:
            events=db.execute("""SELECT event_type FROM artifact_review_grant_events
                WHERE grant_id=? ORDER BY event_id""",(grant["grant_id"],)).fetchall()
        self.assertEqual([x[0] for x in events],["GRANTED","REVOKED"])


    def test_owner_revocation_between_preflight_and_grant_transaction_blocks_grant(self):
        owner=self.owner_sessions
        token=self.owner_token
        runtime=SessionAuthority(b"artifact-grant-race-runtime-secret-32-bytes",
            [AgentPrincipal("reviewer","runtime-1",("research",),("academy-assessor",))],self.db)
        vault=EncryptedArtifactVault(self.db,self.root/"grant-race-vault",self.ledger,
            owner_id="FGT",encryption_provider=TestCipher(),owner_sessions=owner,runtime_sessions=runtime)
        item=vault.put({"answer":"learner work"},actor_id="learner",department="research",
            allowed_agents=["learner"],data_class="INTERNAL",retention_days=30)
        original=owner.verify
        revoked=False
        def revoke_after_preflight(value,*,_connection=None):
            nonlocal revoked
            identity=original(value,_connection=_connection)
            if _connection is None and not revoked:
                revoked=True
                owner.revoke(value)
            return identity
        owner.verify=revoke_after_preflight
        with self.assertRaises(PermissionError):
            vault.grant_review_access(owner_token=token,artifact_ref=item["artifact_ref"],
                learner_id="learner",assessor_id="reviewer",department="research",
                review_case_id="grant-race",reason_ref="owner-review:race")
        with sqlite3.connect(self.db) as db:
            count=db.execute("SELECT COUNT(*) FROM artifact_review_grants WHERE review_case_id='grant-race'").fetchone()[0]
        self.assertEqual(count,0)

    def test_owner_revocation_between_preflight_and_revoke_transaction_blocks_revocation(self):
        owner=self.owner_sessions
        token=self.owner_token
        runtime=SessionAuthority(b"artifact-revoke-race-runtime-secret-32-bytes",
            [AgentPrincipal("reviewer","runtime-1",("research",),("academy-assessor",))],self.db)
        vault=EncryptedArtifactVault(self.db,self.root/"revoke-race-vault",self.ledger,
            owner_id="FGT",encryption_provider=TestCipher(),owner_sessions=owner,runtime_sessions=runtime)
        item=vault.put({"answer":"learner work"},actor_id="learner",department="research",
            allowed_agents=["learner"],data_class="INTERNAL",retention_days=30)
        grant=vault.grant_review_access(owner_token=token,artifact_ref=item["artifact_ref"],
            learner_id="learner",assessor_id="reviewer",department="research",
            review_case_id="revoke-race",reason_ref="owner-review:grant")
        original=owner.verify
        revoked=False
        def revoke_after_preflight(value,*,_connection=None):
            nonlocal revoked
            identity=original(value,_connection=_connection)
            if _connection is None and not revoked:
                revoked=True
                owner.revoke(value)
            return identity
        owner.verify=revoke_after_preflight
        with self.assertRaises(PermissionError):
            vault.revoke_review_access(owner_token=token,grant_id=grant["grant_id"],
                reason_ref="owner-review:revoke-race")
        with sqlite3.connect(self.db) as db:
            events=db.execute("SELECT event_type FROM artifact_review_grant_events WHERE grant_id=? ORDER BY event_id",
                (grant["grant_id"],)).fetchall()
        self.assertEqual([x[0] for x in events],["GRANTED"])


    def test_owner_compatibility_read_requires_owner_session_and_explicit_identity(self):
        item=self.put()
        with self.assertRaises(ArtifactAccessDenied):
            self.vault.get_owner(item["artifact_ref"])
        with self.assertRaises(ArtifactAccessDenied):
            self.vault.get(item["artifact_ref"])
        with self.assertRaises(ArtifactAccessDenied):
            self.vault.get_owner(item["artifact_ref"],owner_id="FGT")
        value=self.vault.get_owner(item["artifact_ref"],owner_id="FGT",
            owner_token=self.owner_token)
        self.assertEqual(value,{"result":"classified evidence"})
        with self.assertRaises(ArtifactAccessDenied):
            self.vault.get(item["artifact_ref"],owner_id="FGT")
        value=self.vault.get(item["artifact_ref"],owner_id="FGT",owner_token=self.owner_token)
        self.assertEqual(value,{"result":"classified evidence"})
        with self.assertRaises(ArtifactAccessDenied):
            self.vault.get(item["artifact_ref"],agent_id="FGT",department="research",owner_id="FGT")

    def test_owner_read_accepts_only_explicitly_attached_external_authority(self):
        personal_db = self.root / "personal-owner-read.sqlite3"
        operating_db = self.root / "operating-owner-read.sqlite3"
        personal_ledger = EventLedger(personal_db)
        authority = OwnerSessionAuthority(
            b"separate-operating-owner-secret-32bytes", operating_db, owner_id="FGT")
        token = authority.issue()
        personal_vault = EncryptedArtifactVault(personal_db, self.root / "personal-vault",
            personal_ledger, owner_id="FGT", encryption_provider=TestCipher())
        item = personal_vault.put({"private":"portfolio"}, actor_id="FGT",
            department="FOUNDER_PERSONAL", allowed_agents=["FGT"], data_class="RESTRICTED")
        with sqlite3.connect(personal_db, timeout=10) as unattached:
            unattached.row_factory = sqlite3.Row
            unattached.execute("BEGIN IMMEDIATE")
            with self.assertRaises(ArtifactAccessDenied):
                personal_vault.get_owner(item["artifact_ref"], owner_id="FGT",
                    owner_token=token, owner_sessions=authority, _connection=unattached)
        with sqlite3.connect(personal_db, timeout=10) as attached:
            attached.row_factory = sqlite3.Row
            attached.execute("ATTACH DATABASE ? AS wi_owner_auth", (str(operating_db),))
            attached.execute("BEGIN IMMEDIATE")
            result = personal_vault.get_owner(item["artifact_ref"], owner_id="FGT",
                owner_token=token, owner_sessions=authority, _connection=attached)
            self.assertEqual(result, {"private":"portfolio"})
        self.assertTrue(personal_ledger.verify_chain()[0])

    def test_missing_encryption_provider_fails_closed(self):
        vault = EncryptedArtifactVault(self.db, self.root / "no-key",
            self.ledger, owner_id="FGT")
        self.assertFalse(vault.protection_ready)
        with self.assertRaises(RuntimeError):
            vault.put({"x":1}, actor_id="agent-a", department="research",
                allowed_agents=["agent-a"])

    def test_vault_admin_methods_fail_closed_without_owner_session(self):
        item = self.put()
        with self.assertRaises(PermissionError):
            self.vault.retention_preview(owner_token="")
        with self.assertRaises(PermissionError):
            self.vault.retention_sweep(owner_token="")
        with self.assertRaises(PermissionError):
            self.vault.set_legal_hold(owner_token="", artifact_ref=item["artifact_ref"],
                held=True, reason_code="missing_owner")
        with self.assertRaises(PermissionError):
            self.vault.backup(owner_token="", destination=self.root / "unauthorized-backup")
        with self.assertRaises(PermissionError):
            self.vault.restore_backup(owner_token="", source=self.root / "missing-backup")

    def test_vault_admin_methods_reject_noncanonical_owner_session(self):
        other = OwnerSessionAuthority(
            b"artifact-admin-other-owner-secret-32bytes", self.db, owner_id="NOT_FGT")
        other_token = other.issue()
        item = self.put()
        with self.assertRaises(PermissionError):
            self.vault.retention_preview(owner_token=other_token)
        with self.assertRaises(PermissionError):
            self.vault.set_legal_hold(owner_token=other_token, artifact_ref=item["artifact_ref"],
                held=True, reason_code="wrong_owner")
        with self.assertRaises(PermissionError):
            self.vault.backup(owner_token=other_token, destination=self.root / "wrong-owner-backup")
        self.assertFalse((self.root / "wrong-owner-backup").exists())

    def test_revoked_owner_session_cannot_run_vault_administration(self):
        item = self.put()
        backup = self.root / "revocation-backup"
        self.vault.backup(owner_token=self.owner_token, destination=backup)
        self.owner_sessions.revoke(self.owner_token)
        with self.assertRaises(PermissionError):
            self.vault.retention_preview(owner_token=self.owner_token)
        with self.assertRaises(PermissionError):
            self.vault.retention_sweep(owner_token=self.owner_token)
        with self.assertRaises(PermissionError):
            self.vault.set_legal_hold(owner_token=self.owner_token,
                artifact_ref=item["artifact_ref"], held=True, reason_code="revoked_owner")
        with self.assertRaises(PermissionError):
            self.vault.backup(owner_token=self.owner_token, destination=self.root / "revoked-backup")
        self.assertFalse((self.root / "revoked-backup").exists())
        with self.assertRaises(PermissionError):
            self.vault.restore_backup(owner_token=self.owner_token, source=backup)

    def test_backup_verification_and_owner_restore(self):
        item = self.put()
        backup = self.root / "backup"
        self.vault.backup(owner_token=self.owner_token, destination=backup)
        verified = self.vault.verify_backup(backup)
        self.assertTrue(verified["valid"])
        with self.assertRaises(PermissionError):
            self.vault.restore_backup(owner_token="invalid-owner-token", source=backup)
        restored = self.vault.restore_backup(owner_token=self.owner_token, source=backup)
        self.assertEqual(restored["restored"], 1)

    def test_tampered_backup_is_rejected(self):
        self.put()
        backup = self.root / "backup"
        self.vault.backup(owner_token=self.owner_token, destination=backup)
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
            self.vault.set_legal_hold(owner_token="invalid-owner-token",
                artifact_ref=result["artifact_ref"], held=True, reason_code="legal_case")
        held = self.vault.set_legal_hold(owner_token=self.owner_token,
            artifact_ref=result["artifact_ref"], held=True, reason_code="legal_case")
        self.assertTrue(held["legal_hold"])
        future = datetime.now(timezone.utc) + timedelta(days=2)
        self.assertEqual(self.vault.retention_sweep(owner_token=self.owner_token, now=future), 0)
        released = self.vault.set_legal_hold(owner_token=self.owner_token,
            artifact_ref=result["artifact_ref"], held=False, reason_code="hold_released")
        self.assertFalse(released["legal_hold"])
        self.assertEqual(self.vault.retention_sweep(owner_token=self.owner_token, now=future), 1)

    def test_retention_is_owner_gated_and_removes_expired_files(self):
        item = self.vault.put({"x":1}, actor_id="agent-a", department="research",
            allowed_agents=["agent-a"], retention_days=1)
        with self.assertRaises(PermissionError):
            self.vault.retention_sweep(owner_token="invalid-owner-token")
        from datetime import datetime, timedelta, timezone
        now = datetime.now(timezone.utc) + timedelta(days=2)
        self.assertEqual(self.vault.retention_sweep(owner_token=self.owner_token, now=now), 1)
        with self.assertRaises(ArtifactAccessDenied):
            self.vault.get(artifact_ref=item["artifact_ref"], agent_id="agent-a",
                department="research", max_data_class="INTERNAL")


    def test_retention_preview_excludes_legal_holds_without_mutation(self):
        from datetime import datetime, timedelta, timezone
        first=self.put();held=self.vault.put({"result":"legally held evidence"},
            actor_id="agent-a",department="research",allowed_agents=["agent-a"],
            data_class="CONFIDENTIAL",retention_days=30)
        self.vault.set_legal_hold(owner_token=self.owner_token,artifact_ref=held["artifact_ref"],
            held=True,reason_code="litigation_hold")
        expired=(datetime.now(timezone.utc)-timedelta(days=1)).isoformat().replace("+00:00","Z")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE protected_artifacts SET expires_at=?",(expired,))
        preview=self.vault.retention_preview(owner_token=self.owner_token,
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
        owner=self.owner_sessions
        owner_token=self.owner_token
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
        owner = self.owner_sessions
        token = self.owner_token
        vault = EncryptedArtifactVault(self.db, self.root / "orphan-vault",
            self.ledger, owner_id="FGT", encryption_provider=TestCipher(),
            owner_sessions=owner)
        live = vault.put({"live": True}, actor_id="agent-a",
            department="research", allowed_agents=["agent-a"])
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
        with sqlite3.connect(self.db) as db:
            status = db.execute("SELECT status FROM artifact_file_recovery").fetchone()[0]
        self.assertEqual(status, "DELETED")
        self.assertTrue(self.ledger.verify_chain()[0])



    def test_backup_manifest_rejects_digest_path_mismatch(self):
        import json
        self.put()
        backup = self.root / "unsafe-backup"
        self.vault.backup(owner_token=self.owner_token, destination=backup)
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
        self.vault.backup(owner_token=self.owner_token, destination=backup)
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
                restored_vault.restore_backup(owner_token=token, source=backup)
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
