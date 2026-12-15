from __future__ import annotations
import sqlite3, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from wi.institutional_market_data import InstitutionalMarketDataCatalog, InstitutionalMarketDataError
from wi.owner_auth import OwnerSessionAuthority

class Owner:
 def __init__(self):self.transaction_checks=[]
 def verify(self,token,*,_connection=None):
  if token!="owner":raise PermissionError()
  self.transaction_checks.append(_connection is not None and _connection.in_transaction)
  return SimpleNamespace(owner_id="FGT")

class InstitutionalMarketDataCatalogTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory()
  self.db=Path(self.temp.name)/"aqil"/"catalog.sqlite3"
  self.owner=Owner()
  self.catalog=InstitutionalMarketDataCatalog(self.db,owner_sessions=self.owner)
  self.provider=self.catalog.register_provider(owner_session="owner",provider_name="Candidate Feed",
   domain="example.test",license_type="UNASSESSED",territory="EU",
   permitted_uses=["INTERNAL_RESEARCH"],rights_evidence_sha256="a"*64)
  self.instrument=self.catalog.register_instrument(owner_session="owner",asset_class="EQUITY",
   symbol="ABC",venue="XTEST",currency="EUR",identifier_type="SYMBOL",identifier_value="ABC")

 def tearDown(self):self.temp.cleanup()

 def test_dataset_remains_quarantined_and_provider_disabled(self):
  result=self.catalog.register_dataset(owner_session="owner",instrument_id=self.instrument["instrument_id"],
   provider_id=self.provider["provider_id"],source_as_of="2026-11-24T10:00:00Z",
   delay_seconds=900,calendar_id="XTEST",corporate_actions_status="UNKNOWN",
   quality_flags=["UNVERIFIED_SOURCE"],data_sha256="b"*64)
  self.assertEqual(result["research_readiness"],"QUARANTINED_NOT_RESEARCH_READY")
  snapshot=self.catalog.snapshot(owner_session="owner")
  self.assertFalse(snapshot["providers"][0]["enabled"])
  self.assertFalse(snapshot["rights_independently_verified"])
  self.assertEqual(snapshot["research_ready_datasets"],0)

 def test_naive_timestamp_and_unapproved_use_rejected(self):
  with self.assertRaises(InstitutionalMarketDataError):
   self.catalog.register_dataset(owner_session="owner",instrument_id=self.instrument["instrument_id"],
    provider_id=self.provider["provider_id"],source_as_of="2026-11-24T10:00:00",
    delay_seconds=0,calendar_id="X",corporate_actions_status="UNKNOWN",quality_flags=[],data_sha256="c"*64)
  with self.assertRaises(InstitutionalMarketDataError):
   self.catalog.register_provider(owner_session="owner",provider_name="Bad",domain="bad.test",
    license_type="unknown",territory="EU",permitted_uses=["UNLIMITED"],rights_evidence_sha256="d"*64)

 def test_owner_authentication_required(self):
  with self.assertRaises(PermissionError):self.catalog.snapshot(owner_session="agent")

 def test_catalog_owner_checks_share_each_read_or_write_transaction(self):
  self.owner.transaction_checks.clear()
  provider=self.catalog.register_provider(owner_session="owner",provider_name="Second Feed",
   domain="second.example.test",license_type="UNASSESSED",territory="EU",
   permitted_uses=["INTERNAL_RESEARCH"],rights_evidence_sha256="c"*64)
  instrument=self.catalog.register_instrument(owner_session="owner",asset_class="EQUITY",
   symbol="XYZ",venue="XTEST",currency="EUR",identifier_type="SYMBOL",identifier_value="XYZ")
  self.catalog.register_dataset(owner_session="owner",instrument_id=instrument["instrument_id"],
   provider_id=provider["provider_id"],source_as_of="2026-11-24T10:00:00Z",delay_seconds=0,
   calendar_id="XTEST",corporate_actions_status="UNKNOWN",quality_flags=[],data_sha256="d"*64)
  self.catalog.snapshot(owner_session="owner")
  self.assertEqual(len(self.owner.transaction_checks),4)
  self.assertTrue(all(self.owner.transaction_checks))

 def test_real_owner_authority_is_attached_from_separate_operational_database(self):
  operational=Path(self.temp.name)/"wi-operating.sqlite3"
  authority=OwnerSessionAuthority(b"aqil-owner-authority-secret-32bytes",operational)
  token=authority.issue()
  catalog=InstitutionalMarketDataCatalog(self.db,owner_sessions=authority)
  result=catalog.register_instrument(owner_session=token,asset_class="EQUITY",symbol="ATTACHED",
   venue="XTEST",currency="EUR",identifier_type="SYMBOL",identifier_value="ATTACHED")
  self.assertEqual(result["status"],"OWNER_RECORDED_UNVERIFIED")
  authority.revoke(token)
  with self.assertRaises(PermissionError):
   catalog.snapshot(owner_session=token)

 def test_attached_write_transaction_serializes_owner_revocation(self):
  operational=Path(self.temp.name)/"lock-wi-operating.sqlite3"
  authority=OwnerSessionAuthority(b"aqil-lock-owner-authority-secret-32bytes",operational)
  catalog=InstitutionalMarketDataCatalog(self.db,owner_sessions=authority)
  connection=catalog._authorized_connection(write=True)
  contender=sqlite3.connect(operational,timeout=0)
  try:
   with self.assertRaises(sqlite3.OperationalError):
    contender.execute("BEGIN IMMEDIATE")
  finally:
   contender.close();connection.rollback();connection.close()

 def test_aqil_database_cannot_shadow_attached_owner_tables(self):
  operational=Path(self.temp.name)/"separate-wi.sqlite3"
  authority=OwnerSessionAuthority(b"aqil-shadow-owner-secret-32bytes",operational)
  catalog=InstitutionalMarketDataCatalog(self.db,owner_sessions=authority)
  with sqlite3.connect(self.db) as db:
   db.execute("CREATE VIEW owner_sessions AS SELECT 'shadow' AS nonce")
  with self.assertRaises(RuntimeError):
   catalog.snapshot(owner_session=authority.issue())

 def test_catalog_records_are_append_only(self):
  with sqlite3.connect(self.db) as db:
   with self.assertRaises(sqlite3.IntegrityError):
    db.execute("DELETE FROM aqil_data_providers WHERE provider_id=?",(self.provider["provider_id"],))

 def test_catalog_event_log_is_append_only(self):
  with sqlite3.connect(self.db) as db:
   event_id=db.execute("SELECT event_id FROM aqil_market_catalog_events LIMIT 1").fetchone()[0]
   with self.assertRaises(sqlite3.IntegrityError):
    db.execute("UPDATE aqil_market_catalog_events SET event_type='TAMPERED' WHERE event_id=?",(event_id,))
   with self.assertRaises(sqlite3.IntegrityError):
    db.execute("DELETE FROM aqil_market_catalog_events WHERE event_id=?",(event_id,))

if __name__=="__main__":unittest.main()
