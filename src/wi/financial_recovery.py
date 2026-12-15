"""Financial recovery, backup, retention and access-review control plane.

Backups are encrypted only through the existing EncryptedArtifactVault. There is
no plaintext fallback and no automatic live-database restore operation.
"""
from __future__ import annotations
import base64,hashlib,json,sqlite3,zlib,uuid,os
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
from contextlib import closing


class FinancialRecoveryError(ValueError): pass


def _now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")


class FinancialRecoveryControlPlane:
    def __init__(self,database: str|Path,*,owner_sessions:Any,runtime_sessions:Any,
                 artifact_vault:Any,principals:list[Any],owner_id="FGT"):
        if owner_sessions is None or runtime_sessions is None or artifact_vault is None or owner_id!="FGT":
            raise ValueError("FGT Owner, runtime and encrypted artifact vault are required")
        self.database=str(Path(database).resolve())
        for label,authority in (("OwnerSessionAuthority",owner_sessions),("RuntimeSessionAuthority",runtime_sessions)):
            authority_database=getattr(authority,"database",None)
            if authority_database is None or Path(authority_database).resolve()!=Path(self.database):
                raise ValueError(f"FinancialRecoveryControlPlane and {label} must share one canonical SQLite database")
        self.owner_sessions=owner_sessions;self.runtime_sessions=runtime_sessions
        self.vault=artifact_vault;self.principals=list(principals);self.owner_id=owner_id
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS financial_backup_records(
                backup_id TEXT PRIMARY KEY,artifact_ref TEXT NOT NULL UNIQUE,database_sha256 TEXT NOT NULL,
                artifact_sha256 TEXT NOT NULL,compressed_bytes INTEGER NOT NULL,created_at TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status='ENCRYPTED_BACKUP_RECORDED'))""")
            db.execute("""CREATE TABLE IF NOT EXISTS financial_recovery_events(
                event_id TEXT PRIMARY KEY,actor_id TEXT NOT NULL,event_type TEXT NOT NULL,
                subject_ref TEXT NOT NULL,evidence_ref TEXT NOT NULL,payload_json TEXT NOT NULL,occurred_at TEXT NOT NULL)""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS financial_backup_records_no_update
                BEFORE UPDATE ON financial_backup_records
                BEGIN SELECT RAISE(ABORT,'financial backup receipts are immutable'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS financial_backup_records_no_delete
                BEFORE DELETE ON financial_backup_records
                BEGIN SELECT RAISE(ABORT,'financial backup receipts are immutable'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS financial_recovery_events_no_update
                BEFORE UPDATE ON financial_recovery_events
                BEGIN SELECT RAISE(ABORT,'financial recovery events are immutable'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS financial_recovery_events_no_delete
                BEFORE DELETE ON financial_recovery_events
                BEGIN SELECT RAISE(ABORT,'financial recovery events are immutable'); END""")
    def _owner(self,token,*,_connection):
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Financial recovery Owner authorization requires the consuming transaction")
        identity=self.owner_sessions.verify(token,_connection=_connection)
        if getattr(identity,"owner_id",None)!=self.owner_id: raise PermissionError("FGT Owner authorization required")
    def snapshot(self,*,owner_session):
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_session,_connection=db)
            db.row_factory=sqlite3.Row
            schema_version=db.execute("PRAGMA user_version").fetchone()[0]
            integrity=db.execute("PRAGMA integrity_check").fetchone()[0]
            fk_errors=len(db.execute("PRAGMA foreign_key_check").fetchall())
            owner_table=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='owner_sessions'").fetchone()
            owner_sessions={}
            if owner_table:
                now=int(datetime.now(timezone.utc).timestamp())
                row=db.execute("""SELECT COUNT(*),SUM(CASE WHEN revoked_at IS NULL AND expires_at>? THEN 1 ELSE 0 END),
                    SUM(CASE WHEN revoked_at IS NOT NULL THEN 1 ELSE 0 END) FROM owner_sessions""",(now,)).fetchone()
                owner_sessions={"total":row[0],"active":row[1] or 0,"revoked":row[2] or 0}
            runtime_table=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='runtime_sessions'").fetchone()
            runtime_sessions=[]
            if runtime_table:
                now=int(datetime.now(timezone.utc).timestamp())
                runtime_sessions=[dict(x) for x in db.execute("""SELECT agent_id,COUNT(*) AS total,
                    SUM(CASE WHEN revoked_at IS NULL AND expires_at>? THEN 1 ELSE 0 END) AS active,
                    SUM(CASE WHEN revoked_at IS NOT NULL THEN 1 ELSE 0 END) AS revoked
                    FROM runtime_sessions GROUP BY agent_id ORDER BY agent_id""",(now,)).fetchall()]
            backups=[dict(x) for x in db.execute("SELECT backup_id,artifact_ref,database_sha256,artifact_sha256,compressed_bytes,created_at,status FROM financial_backup_records ORDER BY created_at DESC LIMIT 100").fetchall()]
            try: retention=self.vault.retention_preview(owner_token=owner_session,limit=500)
            except Exception: retention={"read_only":True,"preview_state":"UNAVAILABLE"}
        return {"database_integrity":{"integrity_check":integrity,"foreign_key_errors":fk_errors,
                "ok":integrity=="ok" and fk_errors==0,"schema_version":schema_version},
            "encrypted_backup":{"provider_ready":bool(self.vault.protection_ready),
                "status":"READY" if self.vault.protection_ready else "DISABLED_NO_APPROVED_ENCRYPTION_PROVIDER",
                "plaintext_fallback":"FORBIDDEN","records":backups},
            "restore":{"preview_supported":bool(self.vault.protection_ready),"live_restore":"DISABLED",
                "manual_runbook_required":True,"rollback_rehearsal":"NOT_REHEARSED"},
            "retention":retention,"owner_sessions":owner_sessions,
            "agent_sessions":runtime_sessions,
            "configured_agents":[{"agent_id":p.agent_id,"departments":list(p.departments),
                "enabled":bool(p.enabled),"runtime_version":p.runtime_version} for p in self.principals],
            "access_review":"READ_ONLY_SNAPSHOT_NOT_APPROVED",
            "incident_runbook":"DOCUMENTED_MANUAL_ACTION_REQUIRED",
            "external_backup_destination":"NOT_CONFIGURED","backup_schedule":"NOT_CONFIGURED",
            "live_database_restore":"DISABLED","financial_actions":"DISABLED"}
    def create_encrypted_backup(self,*,owner_session,evidence_ref):
        if not isinstance(evidence_ref,str) or not evidence_ref.strip() or len(evidence_ref)>256:
            raise FinancialRecoveryError("Backup evidence reference is required and bounded")
        if not self.vault.protection_ready:
            with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                self._owner(owner_session,_connection=db)
            return {"status":"DISABLED_NO_APPROVED_ENCRYPTION_PROVIDER","backup_created":False,
                "plaintext_fallback":"FORBIDDEN"}
        backup_id="fin-backup-"+uuid.uuid4().hex
        now=_now()
        # Phase 1: authenticate and serialize the canonical DB under one reserved
        # transaction. Release it before vault.put(), which writes to this same DB
        # through its own connection and therefore must not run under our DB lock.
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("PRAGMA busy_timeout=10000")
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session,_connection=db)
            raw=db.serialize()
            if not isinstance(raw,bytes) or not raw:
                raise FinancialRecoveryError("Canonical SQLite snapshot serialization failed")
        db_digest=hashlib.sha256(raw).hexdigest()
        compressed=zlib.compress(raw,level=9)
        payload={"format":"WI_SQLITE_BACKUP_V1","database_sha256":db_digest,
            "compressed_database_base64":base64.b64encode(compressed).decode("ascii"),
            "created_at":now,"source_evidence_ref":evidence_ref.strip()}
        if len(json.dumps(payload,separators=(",",":")).encode("utf-8"))>1_900_000:
            raise FinancialRecoveryError("Encrypted backup exceeds the current protected-artifact size ceiling; use a separately reviewed external backup target")
        # Phase 2: the vault performs its own encrypted file + metadata transaction.
        # If Owner revocation happens during this external write, phase 3 below
        # refuses to record the backup; the resulting encrypted orphan is safe and
        # remains discoverable by the vault's existing orphan-reconciliation path.
        artifact=self.vault.put(payload,actor_id=self.owner_id,department="finance-operations",
            allowed_agents=[self.owner_id],data_class="RESTRICTED",retention_days=365)
        if not isinstance(artifact,dict) or not isinstance(artifact.get("artifact_ref"),str) or not isinstance(artifact.get("artifact_hash"),str):
            raise FinancialRecoveryError("Encrypted artifact vault returned an invalid artifact receipt")
        # Phase 3: revalidate the session and atomically record the receipt/event.
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("PRAGMA busy_timeout=10000")
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session,_connection=db)
            db.execute("INSERT INTO financial_backup_records VALUES(?,?,?,?,?,?,'ENCRYPTED_BACKUP_RECORDED')",
                (backup_id,artifact["artifact_ref"],db_digest,artifact["artifact_hash"],len(compressed),now))
            db.execute("INSERT INTO financial_recovery_events VALUES(?,?,?,?,?,?,?)",
                (str(uuid.uuid4()),self.owner_id,"FINANCIAL_DATABASE_BACKUP_CREATED",backup_id,evidence_ref.strip(),
                 json.dumps({"database_sha256":db_digest,"artifact_ref":artifact["artifact_ref"],
                  "encryption_state":"ENCRYPTED","restore":"PREVIEW_ONLY"},sort_keys=True),now))
        manifest_available=False
        vault_root=getattr(self.vault,"root",None)
        if vault_root is not None:
            root=Path(vault_root)/"financial-backup-manifests"
            root.mkdir(parents=True,exist_ok=True)
            manifest={"backup_id":backup_id,"artifact_ref":artifact["artifact_ref"],
                "artifact_sha256":artifact["artifact_hash"],"database_sha256":db_digest,
                "created_at":now,"encryption_state":"ENCRYPTED","format":"WI_SQLITE_BACKUP_V1"}
            target=root/(artifact["artifact_hash"]+".json")
            temporary=root/(artifact["artifact_hash"]+"."+uuid.uuid4().hex+".tmp")
            try:
                temporary.write_text(json.dumps(manifest,sort_keys=True),encoding="utf-8")
                try: os.chmod(temporary,0o600)
                except OSError: pass
                os.replace(temporary,target)
                manifest_available=True
            except OSError:
                try: temporary.unlink(missing_ok=True)
                except OSError: pass
        return {"backup_id":backup_id,"artifact_ref":artifact["artifact_ref"],
            "database_sha256":db_digest,"artifact_sha256":artifact["artifact_hash"],
            "encryption_state":"ENCRYPTED","status":"ENCRYPTED_BACKUP_RECORDED",
            "manifest_available":manifest_available,"live_restore":"DISABLED"}
    def preview_restore(self,*,owner_session,artifact_ref):
        with closing(sqlite3.connect(self.database,timeout=10)) as authorization_db, authorization_db:
            authorization_db.execute("BEGIN")
            self._owner(owner_session,_connection=authorization_db)
            if not self.vault.protection_ready:
                raise FinancialRecoveryError("Restore preview disabled: no approved encryption provider")
            try:
                payload=self.vault.get_owner(artifact_ref)
            except Exception as vault_error:
                root=getattr(self.vault,"root",None)
                if root is None or not isinstance(artifact_ref,str) or not artifact_ref.startswith("sha256:"):
                    raise FinancialRecoveryError("Backup metadata is unavailable and no sidecar recovery path exists") from vault_error
                artifact_hash=artifact_ref[7:]
                if len(artifact_hash)!=64 or any(ch not in "0123456789abcdef" for ch in artifact_hash):
                    raise FinancialRecoveryError("Backup artifact reference is invalid") from vault_error
                manifest_path=Path(root)/"financial-backup-manifests"/(artifact_hash+".json")
                ciphertext_path=Path(root)/artifact_hash[:2]/(artifact_hash[2:]+".enc")
                if not manifest_path.is_file() or not ciphertext_path.is_file():
                    raise FinancialRecoveryError("Backup sidecar or encrypted artifact is unavailable") from vault_error
                manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
                if manifest.get("artifact_sha256")!=artifact_hash or manifest.get("artifact_ref")!=artifact_ref:
                    raise FinancialRecoveryError("Backup sidecar does not match artifact reference")
                plaintext=self.vault.encryption_provider.decrypt(ciphertext_path.read_bytes())
                if hashlib.sha256(plaintext).hexdigest()!=artifact_hash:
                    raise FinancialRecoveryError("Encrypted artifact integrity check failed")
                payload=json.loads(plaintext.decode("utf-8"))
            if payload.get("format")!="WI_SQLITE_BACKUP_V1": raise FinancialRecoveryError("Unsupported backup format")
            try: compressed=base64.b64decode(payload["compressed_database_base64"],validate=True)
            except Exception as exc: raise FinancialRecoveryError("Backup payload encoding is invalid") from exc
            try: raw=zlib.decompress(compressed)
            except zlib.error as exc: raise FinancialRecoveryError("Backup payload compression is invalid") from exc
            digest=hashlib.sha256(raw).hexdigest()
            if digest!=payload.get("database_sha256"): raise FinancialRecoveryError("Database backup digest mismatch")
            restored=sqlite3.connect(":memory:")
            try:
                restored.deserialize(raw)
                integrity=restored.execute("PRAGMA integrity_check").fetchone()[0]
                fk_errors=len(restored.execute("PRAGMA foreign_key_check").fetchall())
                schema_version=restored.execute("PRAGMA user_version").fetchone()[0]
                table_count=restored.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
            finally: restored.close()
            return {"artifact_ref":artifact_ref,"database_sha256":digest,
                "integrity_check":integrity,"foreign_key_errors":fk_errors,"schema_version":schema_version,
                "table_count":table_count,"preview_valid":integrity=="ok" and fk_errors==0,
                "live_restore":"DISABLED","restore_execution":"NOT_PERFORMED",
                "manual_restore_runbook_required":True}
    def retention_preview(self,*,owner_session,limit=500):
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_session,_connection=db)
            return self.vault.retention_preview(owner_token=owner_session,limit=limit)
