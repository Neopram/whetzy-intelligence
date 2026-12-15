"""W10.6 immutable preregistered AQIL experiment manifests."""
from __future__ import annotations
from contextlib import closing
import hashlib,json,re,sqlite3,uuid
from datetime import datetime,timezone
from decimal import Decimal,InvalidOperation
from typing import Any
from pathlib import Path
from .aqil_authorization import canonical_authority_database, connect_aqil_authorized
class AQILExperimentError(ValueError):pass
_SHA=re.compile(r"[0-9a-f]{64}")
_GIT=re.compile(r"[0-9a-f]{40,64}")
_DEC=re.compile(r"(?:0|[1-9][0-9]{0,7})(?:\.[0-9]{1,8})?")
def _text(v,f,n=1000):
 if not isinstance(v,str) or not v.strip() or len(v.strip())>n:raise AQILExperimentError(f+" is required and bounded")
 return v.strip()
def _time(v):
 if not isinstance(v,str) or len(v)>64:raise AQILExperimentError("data_cutoff must be timezone-aware ISO-8601")
 try:d=datetime.fromisoformat(v.replace("Z","+00:00"))
 except ValueError as e:raise AQILExperimentError("data_cutoff must be timezone-aware ISO-8601") from e
 if d.tzinfo is None or d.utcoffset() is None:raise AQILExperimentError("data_cutoff requires timezone offset")
 return d.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
def _digest(v,f):
 if not isinstance(v,str) or not _SHA.fullmatch(v):raise AQILExperimentError(f+" must be lowercase SHA-256")
 return v
def _decimal(v,f):
 if not isinstance(v,str) or not _DEC.fullmatch(v):raise AQILExperimentError(f+" must be a non-negative decimal string")
 try:d=Decimal(v)
 except InvalidOperation as e:raise AQILExperimentError(f+" is invalid") from e
 if not d.is_finite():raise AQILExperimentError(f+" must be finite")
 return format(d,"f")
class AQILExperimentRegistry:
 OWNER_ID="FGT"
 COST_FIELDS={"commission_bps","spread_bps","slippage_bps","market_impact_bps","financing_bps"}
 def _connect(self) -> sqlite3.Connection:
     db = sqlite3.connect(self.database, timeout=10)
     db.execute("PRAGMA foreign_keys = ON")
     db.execute("PRAGMA busy_timeout = 10000")
     return db

 def __init__(self,database:str,*,owner_sessions:Any,market_data_catalog:Any,owner_id="FGT"):
  if owner_sessions is None or market_data_catalog is None or owner_id!=self.OWNER_ID:raise ValueError("FGT Owner and AQIL catalog are required")
  database=str(Path(database).resolve())
  if database!=str(Path(market_data_catalog.database).resolve()):raise ValueError("Experiments must use the dedicated AQIL database")
  self.database=database;self.owner_sessions=owner_sessions
  if owner_sessions is not market_data_catalog.owner_sessions:
   raise ValueError("AQIL experiment registry and market catalog must share one Owner authority")
  self.operational_database=canonical_authority_database(owner_sessions,fallback=self.database)
  if self.operational_database!=getattr(market_data_catalog,"operational_database",self.database):
   raise ValueError("AQIL experiment registry and market catalog must share one WI_OPERATING authority database")
  with self._connect() as db:
   db.executescript("""BEGIN IMMEDIATE;
   CREATE TABLE IF NOT EXISTS aqil_experiment_manifests(
    experiment_id TEXT PRIMARY KEY,experiment_key TEXT NOT NULL,version INTEGER NOT NULL,
    manifest_json TEXT NOT NULL,manifest_sha256 TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status='PREREGISTERED_NOT_EXECUTED'),
    holdout_access TEXT NOT NULL CHECK(holdout_access='NOT_ACCESSED'),
    data_rights TEXT NOT NULL CHECK(data_rights='NOT_INDEPENDENTLY_VERIFIED'),
    created_at TEXT NOT NULL,UNIQUE(experiment_key,version));
   CREATE TABLE IF NOT EXISTS aqil_experiment_events(
    event_id TEXT PRIMARY KEY,actor_id TEXT NOT NULL CHECK(actor_id='FGT'),
    experiment_id TEXT NOT NULL REFERENCES aqil_experiment_manifests(experiment_id),
    event_type TEXT NOT NULL CHECK(event_type='EXPERIMENT_PREREGISTERED'),
    manifest_sha256 TEXT NOT NULL,occurred_at TEXT NOT NULL);
   CREATE TRIGGER IF NOT EXISTS aqil_experiments_no_update BEFORE UPDATE ON aqil_experiment_manifests
    BEGIN SELECT RAISE(ABORT,'AQIL experiment manifests are immutable'); END;
   CREATE TRIGGER IF NOT EXISTS aqil_experiments_no_delete BEFORE DELETE ON aqil_experiment_manifests
    BEGIN SELECT RAISE(ABORT,'AQIL experiment manifests are immutable'); END;
   CREATE TRIGGER IF NOT EXISTS aqil_experiment_events_no_update BEFORE UPDATE ON aqil_experiment_events
    BEGIN SELECT RAISE(ABORT,'AQIL experiment events are immutable'); END;
   CREATE TRIGGER IF NOT EXISTS aqil_experiment_events_no_delete BEFORE DELETE ON aqil_experiment_events
    BEGIN SELECT RAISE(ABORT,'AQIL experiment events are immutable'); END;
   """)
 def _authorized_connection(self,*,write):
  return connect_aqil_authorized(self.database,owner_sessions=self.owner_sessions,write=write)
 def _owner(self,t,*,_connection=None):
  if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
   raise PermissionError("AQIL Owner authorization requires the active caller transaction")
  identity=self.owner_sessions.verify(t,_connection=_connection)
  if getattr(identity,"owner_id",None)!=self.OWNER_ID:raise PermissionError("Constitutional FGT Owner authorization required")
 def preregister(self,*,owner_session,experiment_key,version,hypothesis,universe,benchmark,horizon,signal,
  feature_set,data_cutoff,target,costs,capacity,failure_modes,kill_criteria,dataset_ids,source_hashes,
  code_commit,holdout_commitment_sha256):
  key=_text(experiment_key,"experiment_key",100)
  if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,99}",key):raise AQILExperimentError("experiment_key contains unsupported characters")
  if isinstance(version,bool) or not isinstance(version,int) or version<1:raise AQILExperimentError("version must be positive")
  hypothesis=_text(hypothesis,"hypothesis");universe=_text(universe,"universe",500)
  benchmark=_text(benchmark,"benchmark",200);horizon=_text(horizon,"horizon",100)
  signal=_text(signal,"signal",1500);target=_text(target,"target",500);cutoff=_time(data_cutoff)
  capacity=_decimal(capacity,"capacity")
  if Decimal(capacity)<=0:raise AQILExperimentError("capacity must be positive")
  if not isinstance(costs,dict) or set(costs)!=self.COST_FIELDS:raise AQILExperimentError("costs must include exactly five bps assumptions")
  clean_costs={k:_decimal(costs[k],k) for k in sorted(self.COST_FIELDS)}
  if any(Decimal(v)>Decimal("10000") for v in clean_costs.values()):raise AQILExperimentError("Cost assumptions may not exceed 10000 bps")
  if not isinstance(feature_set,list) or not 1<=len(feature_set)<=100:raise AQILExperimentError("feature_set must contain 1..100 entries")
  features=[_text(x,"feature_set item",120) for x in feature_set]
  if len(set(features))!=len(features):raise AQILExperimentError("feature_set must be unique")
  for name,values in (("failure_modes",failure_modes),("kill_criteria",kill_criteria)):
   if not isinstance(values,list) or not 1<=len(values)<=50 or any(not isinstance(x,str) or not x.strip() or len(x)>500 for x in values):
    raise AQILExperimentError(name+" must contain 1..50 bounded entries")
  if not isinstance(dataset_ids,list) or not 1<=len(dataset_ids)<=50 or any(not isinstance(x,str) for x in dataset_ids) or len(set(dataset_ids))!=len(dataset_ids):
   raise AQILExperimentError("dataset_ids must be unique catalog references")
  if not isinstance(source_hashes,list) or not 1<=len(source_hashes)<=100:raise AQILExperimentError("source_hashes must contain 1..100 digests")
  hashes=[_digest(x,"source_hash") for x in source_hashes]
  if len(set(hashes))!=len(hashes):raise AQILExperimentError("source_hashes must be unique")
  if not isinstance(code_commit,str) or not _GIT.fullmatch(code_commit):raise AQILExperimentError("code_commit must be a full Git SHA")
  holdout=_digest(holdout_commitment_sha256,"holdout_commitment_sha256")
  with closing(self._authorized_connection(write=True)) as db, db:
   self._owner(owner_session,_connection=db)
   for dataset_id in dataset_ids:
    if db.execute("SELECT 1 FROM aqil_dataset_manifests WHERE dataset_id=?",(dataset_id,)).fetchone() is None:
     raise AQILExperimentError("Each dataset_id must exist in the AQIL catalog")
   current=db.execute("SELECT MAX(version) FROM aqil_experiment_manifests WHERE experiment_key=?",(key,)).fetchone()[0]
   if version!=(1 if current is None else current+1):raise AQILExperimentError("Versions must increase monotonically without gaps")
   now=datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z");eid="aqil-experiment-"+uuid.uuid4().hex
   manifest={"experiment_id":eid,"experiment_key":key,"version":version,"hypothesis":hypothesis,
    "universe":universe,"benchmark":benchmark,"horizon":horizon,"signal":signal,"feature_set":features,
    "data_cutoff":cutoff,"target":target,"costs_bps":clean_costs,"capacity":capacity,
    "failure_modes":failure_modes,"kill_criteria":kill_criteria,"dataset_ids":dataset_ids,
    "source_hashes":hashes,"code_commit":code_commit,"holdout_commitment_sha256":holdout,
    "author":"FGT","created_at":now,"status":"PREREGISTERED_NOT_EXECUTED",
    "holdout_access":"NOT_ACCESSED","data_rights":"NOT_INDEPENDENTLY_VERIFIED","research_execution":"DISABLED"}
   raw=json.dumps(manifest,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
   digest=hashlib.sha256(raw.encode()).hexdigest()
   db.execute("INSERT INTO aqil_experiment_manifests VALUES(?,?,?,?,?,'PREREGISTERED_NOT_EXECUTED','NOT_ACCESSED','NOT_INDEPENDENTLY_VERIFIED',?)",
    (eid,key,version,raw,digest,now))
   db.execute("INSERT INTO aqil_experiment_events VALUES(?,?,?,?,?,?)",
    (str(uuid.uuid4()),self.OWNER_ID,eid,"EXPERIMENT_PREREGISTERED",digest,now))
  return {"experiment_id":eid,"experiment_key":key,"version":version,"manifest_sha256":digest,
   "status":"PREREGISTERED_NOT_EXECUTED","holdout_access":"NOT_ACCESSED",
   "data_rights":"NOT_INDEPENDENTLY_VERIFIED","research_execution":"DISABLED"}
 def snapshot(self,*,owner_session,limit=100):
  if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:raise AQILExperimentError("limit must be between 1 and 200")
  with closing(self._authorized_connection(write=False)) as db, db:
   self._owner(owner_session,_connection=db)
   db.row_factory=sqlite3.Row
   rows=[dict(x) for x in db.execute("SELECT experiment_id,experiment_key,version,manifest_sha256,status,holdout_access,data_rights,created_at FROM aqil_experiment_manifests ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()]
  return {"compartment":"WI_INSTITUTIONAL_RESEARCH","read_only":True,"experiments":rows,
   "holdout_access":"NOT_ACCESSED","research_execution":"DISABLED"}
