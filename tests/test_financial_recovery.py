import hashlib,json,sqlite3,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.accounting import DoubleEntryBook
from wi.financial_recovery import FinancialRecoveryControlPlane


class Owner:
 def verify(self,t):
  if t!="owner":raise PermissionError()
  return SimpleNamespace(owner_id="FGT")
class Cipher:
 def encrypt(self,value):return b"test-cipher:"+value[::-1]
 def decrypt(self,value):
  if not value.startswith(b"test-cipher:"):raise ValueError("bad ciphertext")
  return value[len(b"test-cipher:"):][::-1]
class Vault:
 def __init__(self,ready=True,root=None):
  self.protection_ready=ready;self.items={};self.root=Path(root) if root else None
  self.encryption_provider=Cipher() if self.root else None;self.metadata_available=True
 def put(self,value,**kwargs):
  raw=json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
  digest=hashlib.sha256(raw).hexdigest();ref="sha256:"+digest;self.items[ref]=value
  if self.root:
   folder=self.root/digest[:2];folder.mkdir(parents=True,exist_ok=True)
   (folder/(digest[2:]+".enc")).write_bytes(self.encryption_provider.encrypt(raw))
  return {"artifact_ref":ref,"artifact_hash":digest}
 def get_owner(self,ref):
  if not self.metadata_available:raise RuntimeError("metadata unavailable")
  return self.items[ref]
 def retention_preview(self,**kwargs):return {"artifacts_eligible":0,"legal_hold_artifacts_excluded":0,"read_only":True}
class RecoveryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
  self.book=DoubleEntryBook(self.db);self.owner=Owner()
  self.principals=[SimpleNamespace(agent_id="AUDITOR",departments=("audit",),enabled=True,runtime_version="v1")]
 def tearDown(self):self.tmp.cleanup()
 def test_encrypted_backup_and_restore_preview_validate_without_live_restore(self):
  vault=Vault()
  service=FinancialRecoveryControlPlane(self.db,owner_sessions=self.owner,runtime_sessions=object(),
   artifact_vault=vault,principals=self.principals)
  result=service.create_encrypted_backup(owner_session="owner",evidence_ref="FGT:backup")
  self.assertEqual("ENCRYPTED_BACKUP_RECORDED",result["status"])
  preview=service.preview_restore(owner_session="owner",artifact_ref=result["artifact_ref"])
  self.assertTrue(preview["preview_valid"])
  self.assertEqual("DISABLED",preview["live_restore"])
  self.assertEqual("NOT_PERFORMED",preview["restore_execution"])
 def test_sidecar_and_encrypted_blob_support_preview_if_database_metadata_is_lost(self):
  vault=Vault(root=self.tmp.name)
  service=FinancialRecoveryControlPlane(self.db,owner_sessions=self.owner,runtime_sessions=object(),
   artifact_vault=vault,principals=self.principals)
  backup=service.create_encrypted_backup(owner_session="owner",evidence_ref="FGT:backup:sidecar")
  vault.metadata_available=False
  preview=service.preview_restore(owner_session="owner",artifact_ref=backup["artifact_ref"])
  self.assertTrue(preview["preview_valid"])
  self.assertEqual("DISABLED",preview["live_restore"])
 def test_missing_encryption_provider_fails_closed_without_plaintext_backup(self):
  service=FinancialRecoveryControlPlane(self.db,owner_sessions=self.owner,runtime_sessions=object(),
   artifact_vault=Vault(False),principals=self.principals)
  result=service.create_encrypted_backup(owner_session="owner",evidence_ref="FGT:backup")
  self.assertEqual("DISABLED_NO_APPROVED_ENCRYPTION_PROVIDER",result["status"])
  self.assertFalse(result["backup_created"])
  snapshot=service.snapshot(owner_session="owner")
  self.assertEqual("FORBIDDEN",snapshot["encrypted_backup"]["plaintext_fallback"])
 def test_owner_authentication_required(self):
  service=FinancialRecoveryControlPlane(self.db,owner_sessions=self.owner,runtime_sessions=object(),
   artifact_vault=Vault(),principals=self.principals)
  with self.assertRaises(PermissionError):service.snapshot(owner_session="forged")
if __name__=="__main__":unittest.main()
