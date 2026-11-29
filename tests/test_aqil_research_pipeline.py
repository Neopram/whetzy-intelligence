from __future__ import annotations
import tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.institutional_market_data import InstitutionalMarketDataCatalog
from wi.aqil_experiment_registry import AQILExperimentRegistry
from wi.aqil_research_pipeline import AQILResearchPipeline,AQILResearchPipelineError

class Owner:
 def __init__(self):self.transaction_checks=[]
 def verify(self,t,*,_connection=None):
  if t!="owner":raise PermissionError()
  self.transaction_checks.append(_connection is not None and _connection.in_transaction)
  return SimpleNamespace(owner_id="FGT")

class AQILResearchPipelineTests(unittest.TestCase):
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
  self.experiments=AQILExperimentRegistry(self.db,owner_sessions=self.owner,market_data_catalog=self.market)
  self.experiment=self.experiments.preregister(owner_session="owner",experiment_key="alpha",version=1,
   hypothesis="test hypothesis",universe="ABC",benchmark="benchmark",horizon="20 sessions",signal="signal",
   feature_set=["f1"],data_cutoff="2026-11-05T00:00:00Z",target="target",
   costs={"commission_bps":"1","spread_bps":"1","slippage_bps":"1","market_impact_bps":"1","financing_bps":"0"},
   capacity="100",failure_modes=["leakage"],kill_criteria=["holdout breach"],
   dataset_ids=[d["dataset_id"]],source_hashes=["c"*64],code_commit="d"*40,holdout_commitment_sha256="e"*64)
  self.pipeline=AQILResearchPipeline(self.db,owner_sessions=self.owner)
 def tearDown(self):self.temp.cleanup()
 def _plan(self):
  return dict(owner_session="owner",experiment_id=self.experiment["experiment_id"],
   walk_forward_folds=[{"train_start":"2026-11-01T00:00:00Z","train_end":"2026-11-05T00:00:00Z",
    "validation_start":"2026-11-06T00:00:00Z","validation_end":"2026-11-10T00:00:00Z"}],
   holdout_start="2026-11-12T00:00:00Z",holdout_end="2026-11-20T00:00:00Z",
   purge_seconds=0,embargo_seconds=86400,baseline_id="baseline-v1",random_seed=17,
   reproduction_commit="f"*40)
 def test_run_plan_is_blocked_and_holdout_not_accessed(self):
  result=self.pipeline.prepare_run(**self._plan())
  self.assertEqual(result["status"],"BLOCKED_NOT_EXECUTED_DATA_RIGHTS_UNVERIFIED")
  self.assertFalse(result["execution_enabled"])
  self.assertEqual(result["holdout_access"],"NOT_ACCESSED")
  executed=self.pipeline.execute_run(owner_session="owner",run_id=result["run_id"])
  self.assertFalse(executed["executed"])
 def test_overlapping_walk_forward_windows_are_rejected(self):
  plan=self._plan();plan["walk_forward_folds"][0]["validation_start"]="2026-11-04T00:00:00Z"
  with self.assertRaises(AQILResearchPipelineError):self.pipeline.prepare_run(**plan)
 def test_owner_authentication_required(self):
  with self.assertRaises(PermissionError):self.pipeline.snapshot(owner_session="agent")

 def test_all_owner_checks_are_bound_to_the_data_transaction(self):
  self.pipeline.prepare_run(**self._plan())
  plan=self.pipeline.snapshot(owner_session="owner")["runs"][0]
  self.pipeline.execute_run(owner_session="owner",run_id=plan["run_id"])
  self.assertGreaterEqual(len(self.owner.transaction_checks),4)
  self.assertTrue(all(self.owner.transaction_checks))

if __name__=="__main__":unittest.main()
