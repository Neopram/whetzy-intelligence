import hashlib,json,sqlite3,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.accounting import DoubleEntryBook
from wi.financial_recovery import FinancialRecoveryControlPlane


class Owner:
 def __init__(self,database):self.database=str(Path(database).resolve());self.revoked=False
 def verify(self,t,*,_connection=None):
  if t!="owner" or self.revoked:raise PermissionError()
  if _connection is None or not _connection.in_transaction:
   raise AssertionError("Owner verification must remain inside the consuming transaction")
  return SimpleNamespace(owner_id="FGT")
class Runtime:
 def __init__(self,database):self.database=str(Path(database).resolve())
class Cipher:
 def encrypt(self,value):return b"test-cipher:"+value[::-1]
 def decrypt(self,value):
  if not value.startswith(b"test-cipher:"):raise ValueError("bad ciphertext")
  return value[len(b"test-cipher:"):][::-1]
class Vault:
 def __init__(self,ready=True,root=None):
  self.protection_ready=ready;self.items={};self.root=Path(root) if root else None;self.on_put=None
  self.encryption_provider=Cipher() if self.root else None;self.metadata_available=True;self.retention_calls=[]
 def put(self,value,**kwargs):
  raw=json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
  digest=hashlib.sha256(raw).hexdigest();ref="sha256:"+digest;self.items[ref]=value
  if self.root:
   folder=self.root/digest[:2];folder.mkdir(parents=True,exist_ok=True)
   (folder/(digest[2:]+".enc")).write_bytes(self.encryption_provider.encrypt(raw))
  if self.on_put is not None:self.on_put()
  return {"artifact_ref":ref,"artifact_hash":digest}
 def get_owner(self,ref):
  if not self.metadata_available:raise RuntimeError("metadata unavailable")
  return self.items[ref]
 def retention_preview(self,**kwargs):\n  self.retention_calls.append(dict(kwargs))\n  if kwargs.get("owner_token")!="owner":raise PermissionError("Owner token required")\n  return {"artifacts_eligible":0,"legal_hold_artifacts_excluded":0,"read_only":True}
class RecoveryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
  self.book=DoubleEntryBook(self.db);self.owner=Owner(self.db);self.runtime=Runtime(self.db)
  self.principals=[SimpleNamespace(agent_id="AUDITOR",departments=("audit",),enabled=True,runtime_version="v1")]
 def tearDown(self):self.tmp.cleanup()
 def test_encrypted_backup_and_restore_preview_validate_without_live_restore(self):
  vault=Vault()
  service=FinancialRecoveryControlPlane(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,
   artifact_vault=vault,principals=self.principals)
  result=service.create_encrypted_backup(owner_session="owner",evidence_ref="FGT:backup")
  self.assertEqual("ENCRYPTED_BACKUP_RECORDED",result["status"])
  preview=service.preview_restore(owner_session="owner",artifact_ref=result["artifact_ref"])
  self.assertTrue(preview["preview_valid"])
  self.assertEqual("DISABLED",preview["live_restore"])
  self.assertEqual("NOT_PERFORMED",preview["restore_execution"])
 def test_sidecar_and_encrypted_blob_support_preview_if_database_metadata_is_lost(self):
  vault=Vault(root=self.tmp.name)
  service=FinancialRecoveryControlPlane(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,
   artifact_vault=vault,principals=self.principals)
  backup=service.create_encrypted_backup(owner_session="owner",evidence_ref="FGT:backup:sidecar")
  vault.metadata_available=False
  preview=service.preview_restore(owner_session="owner",artifact_ref=backup["artifact_ref"])
  self.assertTrue(preview["preview_valid"])
  self.assertEqual("DISABLED",preview["live_restore"])
 def test_missing_encryption_provider_fails_closed_without_plaintext_backup(self):
  service=FinancialRecoveryControlPlane(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,
   artifact_vault=Vault(False),principals=self.principals)
  result=service.create_encrypted_backup(owner_session="owner",evidence_ref="FGT:backup")
  self.assertEqual("DISABLED_NO_APPROVED_ENCRYPTION_PROVIDER",result["status"])
  self.assertFalse(result["backup_created"])
  snapshot=service.snapshot(owner_session="owner")
  self.assertEqual("FORBIDDEN",snapshot["encrypted_backup"]["plaintext_fallback"])

 def test_snapshot_forwards_owner_session_to_vault_retention_preview(self):
  vault=Vault()
  service=FinancialRecoveryControlPlane(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,
   artifact_vault=vault,principals=self.principals)
  snapshot=service.snapshot(owner_session="owner")
  self.assertEqual("READ_ONLY",snapshot["retention"].get("read_only") and "READ_ONLY")
  self.assertEqual([{"owner_token":"owner","limit":500}],vault.retention_calls)
 def test_retention_preview_forwards_owner_session_to_vault(self):
  vault=Vault()
  service=FinancialRecoveryControlPlane(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,
   artifact_vault=vault,principals=self.principals)
  result=service.retention_preview(owner_session="owner",limit=17)
  self.assertTrue(result["read_only"])
  self.assertEqual([{"owner_token":"owner","limit":17}],vault.retention_calls)
 def test_owner_authentication_required(self):
  service=FinancialRecoveryControlPlane(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,
   artifact_vault=Vault(),principals=self.principals)
  with self.assertRaises(PermissionError):service.snapshot(owner_session="forged")
 def test_owner_revocation_is_checked_inside_backup_transaction(self):
  service=FinancialRecoveryControlPlane(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,
   artifact_vault=Vault(),principals=self.principals)
  self.owner.revoked=True
  with self.assertRaises(PermissionError):
   service.create_encrypted_backup(owner_session="owner",evidence_ref="FGT:revoked")
 def test_revocation_during_vault_write_prevents_backup_record_commit(self):
  vault=Vault()
  service=FinancialRecoveryControlPlane(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,
   artifact_vault=vault,principals=self.principals)
  vault.on_put=lambda:setattr(self.owner,"revoked",True)
  with self.assertRaises(PermissionError):
   service.create_encrypted_backup(owner_session="owner",evidence_ref="FGT:revoked-mid-flight")
  self.assertEqual(1,len(vault.items))
  with sqlite3.connect(self.db) as db:
   self.assertEqual(0,db.execute("SELECT COUNT(*) FROM financial_backup_records").fetchone()[0])
   self.assertEqual(0,db.execute("SELECT COUNT(*) FROM financial_recovery_events").fetchone()[0])
 def test_authorities_must_share_the_canonical_database(self):
  other=Owner(str(Path(self.tmp.name)/"other.sqlite"))
  with self.assertRaises(ValueError):
   FinancialRecoveryControlPlane(self.db,owner_sessions=other,runtime_sessions=self.runtime,
    artifact_vault=Vault(),principals=self.principals)
 def test_retention_and_restore_preview_require_transaction_bound_owner(self):
  service=FinancialRecoveryControlPlane(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,
   artifact_vault=Vault(False),principals=self.principals)
  self.assertTrue(service.retention_preview(owner_session="owner")["read_only"])
  with self.assertRaises(PermissionError):
   service.retention_preview(owner_session="forged")
if __name__=="__main__":unittest.main()
