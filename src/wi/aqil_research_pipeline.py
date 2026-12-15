"""W10.7 reproducible AQIL research-run planning and hard execution gate.

This service records immutable chronological validation plans. It does not load data,
run a backtest, inspect holdouts or promote a strategy.
"""
from __future__ import annotations
import hashlib,json,sqlite3,uuid
from contextlib import closing
from datetime import datetime,timezone,timedelta
from pathlib import Path
from .aqil_authorization import canonical_authority_database, connect_aqil_authorized
from typing import Any
from pathlib import Path

class AQILResearchPipelineError(ValueError):pass

def _time(v,field):
 if not isinstance(v,str) or len(v)>64:raise AQILResearchPipelineError(field+" must be timezone-aware ISO-8601")
 try:d=datetime.fromisoformat(v.replace("Z","+00:00"))
 except ValueError as e:raise AQILResearchPipelineError(field+" must be timezone-aware ISO-8601") from e
 if d.tzinfo is None or d.utcoffset() is None:raise AQILResearchPipelineError(field+" requires timezone offset")
 return d.astimezone(timezone.utc)

class AQILResearchPipeline:
 OWNER_ID="FGT"
 def _connect(self) -> sqlite3.Connection:
     db = sqlite3.connect(self.database, timeout=10)
     db.execute("PRAGMA foreign_keys = ON")
     db.execute("PRAGMA busy_timeout = 10000")
     return db

 def __init__(self,database:str,*,owner_sessions:Any,owner_id="FGT"):
  if owner_sessions is None or owner_id!=self.OWNER_ID:raise ValueError("FGT Owner session authority is required")
  self.database=str(Path(database).resolve());self.owner_sessions=owner_sessions
  self.operational_database=canonical_authority_database(owner_sessions,fallback=self.database)
  with self._connect() as db:
   db.executescript("""BEGIN IMMEDIATE;
   CREATE TABLE IF NOT EXISTS aqil_research_run_plans(
    run_id TEXT PRIMARY KEY,experiment_id TEXT NOT NULL,experiment_manifest_sha256 TEXT NOT NULL,
    run_manifest_json TEXT NOT NULL,run_manifest_sha256 TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status='BLOCKED_NOT_EXECUTED_DATA_RIGHTS_UNVERIFIED'),
    execution_enabled INTEGER NOT NULL CHECK(execution_enabled=0),
    holdout_access TEXT NOT NULL CHECK(holdout_access='NOT_ACCESSED'),created_at TEXT NOT NULL);
   CREATE TABLE IF NOT EXISTS aqil_research_run_events(
    event_id TEXT PRIMARY KEY,actor_id TEXT NOT NULL CHECK(actor_id='FGT'),
    run_id TEXT NOT NULL REFERENCES aqil_research_run_plans(run_id),
    event_type TEXT NOT NULL CHECK(event_type='RESEARCH_RUN_PLAN_RECORDED'),
    run_manifest_sha256 TEXT NOT NULL,occurred_at TEXT NOT NULL);
   CREATE TRIGGER IF NOT EXISTS aqil_run_plans_no_update BEFORE UPDATE ON aqil_research_run_plans
    BEGIN SELECT RAISE(ABORT,'AQIL research run plans are immutable'); END;
   CREATE TRIGGER IF NOT EXISTS aqil_run_plans_no_delete BEFORE DELETE ON aqil_research_run_plans
    BEGIN SELECT RAISE(ABORT,'AQIL research run plans are immutable'); END;
   CREATE TRIGGER IF NOT EXISTS aqil_run_events_no_update BEFORE UPDATE ON aqil_research_run_events
    BEGIN SELECT RAISE(ABORT,'AQIL research run events are immutable'); END;
   CREATE TRIGGER IF NOT EXISTS aqil_run_events_no_delete BEFORE DELETE ON aqil_research_run_events
    BEGIN SELECT RAISE(ABORT,'AQIL research run events are immutable'); END;
   """)
 def _authorized_connection(self,*,write):
  return connect_aqil_authorized(self.database,owner_sessions=self.owner_sessions,write=write)
 def _owner(self,token,*,_connection=None):
  if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
   raise PermissionError("AQIL Owner authorization requires the active caller transaction")
  identity=self.owner_sessions.verify(token,_connection=_connection)
  if getattr(identity,"owner_id",None)!=self.OWNER_ID:raise PermissionError("Constitutional FGT Owner authorization required")
 def prepare_run(self,*,owner_session,experiment_id,walk_forward_folds,holdout_start,holdout_end,
  purge_seconds,embargo_seconds,baseline_id,random_seed,reproduction_commit):
  if not isinstance(experiment_id,str) or not experiment_id.startswith("aqil-experiment-"):
   raise AQILResearchPipelineError("experiment_id is invalid")
  if isinstance(purge_seconds,bool) or not isinstance(purge_seconds,int) or not 0<=purge_seconds<=31536000:
   raise AQILResearchPipelineError("purge_seconds must be bounded non-negative integer seconds")
  if isinstance(embargo_seconds,bool) or not isinstance(embargo_seconds,int) or not 0<=embargo_seconds<=31536000:
   raise AQILResearchPipelineError("embargo_seconds must be bounded non-negative integer seconds")
  if isinstance(random_seed,bool) or not isinstance(random_seed,int) or not 0<=random_seed<=2147483647:
   raise AQILResearchPipelineError("random_seed must be a bounded integer")
  if not isinstance(baseline_id,str) or not baseline_id.strip() or len(baseline_id)>120:
   raise AQILResearchPipelineError("baseline_id is required and bounded")
  if not isinstance(reproduction_commit,str) or len(reproduction_commit) not in {40,64} or any(x not in "0123456789abcdef" for x in reproduction_commit):
   raise AQILResearchPipelineError("reproduction_commit must be a full Git SHA")
  hstart=_time(holdout_start,"holdout_start");hend=_time(holdout_end,"holdout_end")
  if hend<=hstart:raise AQILResearchPipelineError("holdout_end must follow holdout_start")
  if not isinstance(walk_forward_folds,list) or not 1<=len(walk_forward_folds)<=20:
   raise AQILResearchPipelineError("walk_forward_folds must contain 1..20 folds")
  folds=[];previous_validation_end=None
  for index,fold in enumerate(walk_forward_folds):
   if not isinstance(fold,dict) or set(fold)!={"train_start","train_end","validation_start","validation_end"}:
    raise AQILResearchPipelineError("Each fold must contain exactly four chronological boundaries")
   ts=_time(fold["train_start"],"train_start");te=_time(fold["train_end"],"train_end")
   vs=_time(fold["validation_start"],"validation_start");ve=_time(fold["validation_end"],"validation_end")
   if not ts<te or te+timedelta(seconds=purge_seconds)>vs or not vs<ve:
    raise AQILResearchPipelineError("Fold windows overlap or violate purge gap")
   if previous_validation_end is not None and ts<previous_validation_end:
    raise AQILResearchPipelineError("Walk-forward folds must advance chronologically")
   if ve+timedelta(seconds=embargo_seconds)>hstart:
    raise AQILResearchPipelineError("Validation window violates the holdout embargo")
   folds.append({"fold":index+1,"train_start":ts.isoformat(),"train_end":te.isoformat(),
    "validation_start":vs.isoformat(),"validation_end":ve.isoformat()})
   previous_validation_end=ve
  if not folds[-1]["validation_end"]:raise AQILResearchPipelineError("At least one validation fold is required")
  with closing(self._authorized_connection(write=False)) as db, db:
   self._owner(owner_session,_connection=db)
   db.row_factory=sqlite3.Row
   row=db.execute("SELECT manifest_json,manifest_sha256,status FROM aqil_experiment_manifests WHERE experiment_id=?",(experiment_id,)).fetchone()
   if row is None:raise AQILResearchPipelineError("Preregistered experiment does not exist")
   experiment=json.loads(row["manifest_json"])
   if hashlib.sha256(row["manifest_json"].encode()).hexdigest()!=row["manifest_sha256"]:
    raise AQILResearchPipelineError("Experiment manifest integrity check failed")
   if experiment.get("status")!="PREREGISTERED_NOT_EXECUTED" or experiment.get("holdout_access")!="NOT_ACCESSED":
    raise AQILResearchPipelineError("Experiment is not in a valid preregistered state")
   if _time(experiment["data_cutoff"],"experiment data_cutoff")>_time(folds[-1]["train_end"],"last train_end"):
    raise AQILResearchPipelineError("Experiment data_cutoff must not exceed the final training window end")
   dataset_status=[]
   for did in experiment["dataset_ids"]:
    ds=db.execute("SELECT rights_status,research_readiness,source_as_of FROM aqil_dataset_manifests WHERE dataset_id=?",(did,)).fetchone()
    if ds is None:raise AQILResearchPipelineError("Referenced dataset manifest disappeared")
    cutoff=_time(experiment["data_cutoff"],"experiment data_cutoff")
    source_time=_time(ds["source_as_of"],"dataset source_as_of")
    dataset_status.append({"dataset_id":did,"rights_status":ds["rights_status"],
     "research_readiness":ds["research_readiness"],"source_as_of":ds["source_as_of"],
     "after_experiment_cutoff":source_time>cutoff})
  run_id="aqil-run-"+uuid.uuid4().hex
  now=datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
  blockers=["Dataset rights are not independently verified.",
   "Dataset manifests are quarantined and have no ingested point-in-time payload.",
   "No independent model-risk approval or clean-room reproduction is recorded.",
   "Execution and holdout access remain disabled by policy."]
  if any(x["after_experiment_cutoff"] for x in dataset_status):
   blockers.append("One or more catalog source timestamps exceed the preregistered data cutoff.")
  manifest={"run_id":run_id,"experiment_id":experiment_id,
   "experiment_manifest_sha256":row["manifest_sha256"],"walk_forward_folds":folds,
   "holdout":{"start":hstart.isoformat(),"end":hend.isoformat(),"access":"NOT_ACCESSED",
    "commitment_sha256":experiment["holdout_commitment_sha256"]},
   "purge_seconds":purge_seconds,"embargo_seconds":embargo_seconds,
   "baseline_id":baseline_id.strip(),"random_seed":random_seed,
   "reproduction_commit":reproduction_commit,"dataset_status":dataset_status,
   "statistical_controls":["BENJAMINI_HOCHBERG","HOLM_BONFERRONI","MOVING_BLOCK_BOOTSTRAP","PROBABILISTIC_SHARPE_RATIO"],
   "multiple_testing_required":True,"net_of_costs_required":True,
   "status":"BLOCKED_NOT_EXECUTED_DATA_RIGHTS_UNVERIFIED","execution_enabled":False,
   "blockers":blockers,"created_at":now}
  raw=json.dumps(manifest,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
  digest=hashlib.sha256(raw.encode()).hexdigest()
  with closing(self._authorized_connection(write=True)) as db, db:
   self._owner(owner_session,_connection=db)
   db.execute("INSERT INTO aqil_research_run_plans VALUES(?,?,?,?,?,'BLOCKED_NOT_EXECUTED_DATA_RIGHTS_UNVERIFIED',0,'NOT_ACCESSED',?)",
    (run_id,experiment_id,row["manifest_sha256"],raw,digest,now))
   db.execute("INSERT INTO aqil_research_run_events VALUES(?,?,?,?,?,?)",
    (str(uuid.uuid4()),self.OWNER_ID,run_id,"RESEARCH_RUN_PLAN_RECORDED",digest,now))
  return {"run_id":run_id,"run_manifest_sha256":digest,
   "status":"BLOCKED_NOT_EXECUTED_DATA_RIGHTS_UNVERIFIED","execution_enabled":False,
   "holdout_access":"NOT_ACCESSED","blockers":blockers}
 def execute_run(self,*,owner_session,run_id):
  with closing(self._authorized_connection(write=False)) as db, db:
   self._owner(owner_session,_connection=db)
   row=db.execute("SELECT status,execution_enabled FROM aqil_research_run_plans WHERE run_id=?",(run_id,)).fetchone()
  if row is None:raise AQILResearchPipelineError("Research run plan is unavailable")
  return {"run_id":run_id,"status":row[0],"execution_enabled":False,
   "executed":False,"reason":"Research execution remains disabled until independent rights, data, model-risk and holdout gates are accepted."}
 def snapshot(self,*,owner_session,limit=100):
  if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:raise AQILResearchPipelineError("limit must be between 1 and 200")
  with closing(self._authorized_connection(write=False)) as db, db:
   self._owner(owner_session,_connection=db)
   db.row_factory=sqlite3.Row
   rows=[dict(x) for x in db.execute("SELECT run_id,experiment_id,experiment_manifest_sha256,run_manifest_sha256,status,execution_enabled,holdout_access,created_at FROM aqil_research_run_plans ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()]
  return {"compartment":"WI_INSTITUTIONAL_RESEARCH","read_only":True,"runs":rows,
   "execution_enabled":False,"holdout_access":"NOT_ACCESSED"}
