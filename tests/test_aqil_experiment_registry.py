from __future__ import annotations
import sqlite3,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.institutional_market_data import InstitutionalMarketDataCatalog
from wi.aqil_experiment_registry import AQILExperimentError,AQILExperimentRegistry
class Owner:
 def __init__(self):self.transaction_checks=[]
 def verify(self,t,*,_connection=None):
  if t!="owner":raise PermissionError()
  self.transaction_checks.append(_connection is not None and _connection.in_transaction)
  return SimpleNamespace(owner_id="FGT")
class AQILExperimentRegistryTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.db=str(Path(self.temp.name)/"aqil.sqlite3")
  self.owner=Owner();self.market=InstitutionalMarketDataCatalog(self.db,owner_sessions=self.owner)
  p=self.market.register_provider(owner_session="owner",provider_name="Feed",domain="example.test",
   license_type="UNASSESSED",territory="EU",permitted_uses=["INTERNAL_RESEARCH"],rights_evidence_sha256="a"*64)
  i=self.market.register_instrument(owner_session="owner",asset_class="EQUITY",symbol="ABC",
   venue="XTEST",currency="EUR",identifier_type="SYMBOL",identifier_value="ABC")
  d=self.market.register_dataset(owner_session="owner",instrument_id=i["instrument_id"],provider_id=p["provider_id"],
   source_as_of="2026-11-24T10:00:00Z",delay_seconds=300,calendar_id="XTEST",
   corporate_actions_status="UNKNOWN",quality_flags=["UNVERIFIED"],data_sha256="b"*64)
  self.dataset_id=d["dataset_id"]
  self.registry=AQILExperimentRegistry(self.db,owner_sessions=self.owner,market_data_catalog=self.market)
 def tearDown(self):self.temp.cleanup()
 def _payload(self,version=1):
  return dict(owner_session="owner",experiment_key="hypothesis-alpha",version=version,
   hypothesis="A preregistered research hypothesis",universe="ABC equity universe",
   benchmark="benchmark-id",horizon="20 sessions",signal="signal definition",
   feature_set=["feature-a","feature-b"],data_cutoff="2026-11-20T00:00:00Z",
   target="diagnostic target",costs={"commission_bps":"1","spread_bps":"2","slippage_bps":"3",
   "market_impact_bps":"1","financing_bps":"0"},capacity="1000",
   failure_modes=["data leakage","regime change"],kill_criteria=["holdout breach","cost sensitivity"],
   dataset_ids=[self.dataset_id],source_hashes=["c"*64],code_commit="d"*40,
   holdout_commitment_sha256="e"*64)
 def test_preregistration_is_immutable_and_does_not_execute(self):
  result=self.registry.preregister(**self._payload())
  self.assertEqual(result["status"],"PREREGISTERED_NOT_EXECUTED")
  self.assertEqual(result["holdout_access"],"NOT_ACCESSED")
  self.assertEqual(result["research_execution"],"DISABLED")
  self.assertEqual(len(self.registry.snapshot(owner_session="owner")["experiments"]),1)
  with sqlite3.connect(self.db) as db:
   with self.assertRaises(sqlite3.IntegrityError):
    db.execute("DELETE FROM aqil_experiment_manifests WHERE experiment_id=?",(result["experiment_id"],))
 def test_registry_owner_checks_share_write_and_read_transactions(self):
  self.owner.transaction_checks.clear()
  self.registry.preregister(**self._payload())
  self.registry.snapshot(owner_session="owner")
  self.assertEqual(len(self.owner.transaction_checks),2)
  self.assertTrue(all(self.owner.transaction_checks))
 def test_versions_must_be_monotonic(self):
  self.registry.preregister(**self._payload())
  with self.assertRaises(AQILExperimentError):self.registry.preregister(**self._payload(version=3))
  self.registry.preregister(**self._payload(version=2))
 def test_costs_must_be_decimal_strings_and_complete(self):
  payload=self._payload();payload["costs"]["spread_bps"]=2.0
  with self.assertRaises(AQILExperimentError):self.registry.preregister(**payload)
 def test_dataset_reference_and_owner_are_required(self):
  payload=self._payload();payload["dataset_ids"]=["missing"]
  with self.assertRaises(AQILExperimentError):self.registry.preregister(**payload)
  with self.assertRaises(PermissionError):self.registry.snapshot(owner_session="agent")
if __name__=="__main__":unittest.main()
