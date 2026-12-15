"""W10.3 source-bound personal portfolio and liability reconciliation records."""
from __future__ import annotations
import hashlib, json, re, sqlite3, uuid
from contextlib import closing
from pathlib import Path
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any
from .founder_portfolio_snapshots import _canonical, _timestamp, FounderPortfolioIntakeError

class FounderPortfolioReconciliationError(ValueError): pass

_RECORD_TYPES={"POSITION","CASH","LIABILITY","FEE","COST_BASIS","FX_RATE","TAX_LOT","OWNERSHIP"}
_STATES={"SOURCE_REPORTED","MANUALLY_ENTERED","DERIVED","STALE","DISPUTED","UNKNOWN"}
_FIELDS={"record_id","record_type","subject_ref","quantity","quantity_unit","amount","currency",
 "provenance_state","source_path","source_value_sha256","evidence_sha256","formula",
 "input_record_ids","as_of","unknown_reason","issuer_ref","asset_class","liquidity_state"}
_SHA=re.compile(r"[0-9a-f]{64}")
_DECIMAL=re.compile(r"-?(?:0|[1-9][0-9]{0,37})(?:\.[0-9]{1,18})?")

def _decimal(value,field):
 if value is None:return None
 if not isinstance(value,str) or not _DECIMAL.fullmatch(value):
  raise FounderPortfolioReconciliationError(f"{field} must be a bounded decimal string; floats are forbidden")
 try: parsed=Decimal(value)
 except InvalidOperation as exc: raise FounderPortfolioReconciliationError(f"{field} is invalid") from exc
 if not parsed.is_finite():raise FounderPortfolioReconciliationError(f"{field} must be finite")
 return format(parsed,"f")

def _hash(value,field):
 if not isinstance(value,str) or not _SHA.fullmatch(value):
  raise FounderPortfolioReconciliationError(f"{field} must be lowercase SHA-256")
 return value

def _pointer(payload,path):
 if not isinstance(path,str) or not path.startswith("/") or len(path)>500:
  raise FounderPortfolioReconciliationError("source_path must be a bounded JSON Pointer")
 value=payload
 for raw in path[1:].split("/"):
  part=raw.replace("~1","/").replace("~0","~")
  try:
   if isinstance(value,dict):value=value[part]
   elif isinstance(value,list) and part.isdigit():value=value[int(part)]
   else:raise KeyError(part)
  except (KeyError,IndexError,ValueError) as exc:
   raise FounderPortfolioReconciliationError("source_path does not resolve in the bound source snapshot") from exc
 return value

class FounderPortfolioReconciliationRegistry:
 OWNER_ID="FGT"; DEPARTMENT="founder-personal-portfolio"
 def _connect(self) -> sqlite3.Connection:
  db=sqlite3.connect(self.database,timeout=10)
  db.execute("PRAGMA foreign_keys=ON")
  db.execute("PRAGMA busy_timeout=10000")
  return db

 def __init__(self,database:str,*,owner_sessions:Any,snapshot_registry:Any,artifact_vault:Any,owner_id="FGT"):
  if owner_sessions is None or snapshot_registry is None or artifact_vault is None or owner_id!=self.OWNER_ID:
   raise ValueError("FGT Owner, source snapshot registry and encrypted vault are required")
  personal_path=str(Path(database).resolve())
  if personal_path!=str(Path(snapshot_registry.database).resolve()) or personal_path!=str(Path(artifact_vault.database).resolve()):
   raise ValueError("Reconciliation must use the dedicated Founder personal database and vault")
  if owner_sessions is not snapshot_registry.owner_sessions:
   raise ValueError("Snapshot and reconciliation services must share one canonical Owner authority")
  if Path(getattr(owner_sessions,"database","")).resolve()!=Path(snapshot_registry.operational_database).resolve():
   raise ValueError("Reconciliation Owner authority must use canonical WI_OPERATING")
  self.database=personal_path;self.owner_sessions=owner_sessions;self.snapshots=snapshot_registry
  self.vault=artifact_vault;self.owner_id=owner_id
  with self._connect() as db:
   db.executescript("""BEGIN IMMEDIATE;
   CREATE TABLE IF NOT EXISTS founder_portfolio_reconciliations(
    reconciliation_id TEXT PRIMARY KEY,snapshot_id TEXT NOT NULL REFERENCES founder_portfolio_snapshots(snapshot_id),
    artifact_ref TEXT NOT NULL UNIQUE,source_sha256 TEXT NOT NULL,report_sha256 TEXT NOT NULL,
    record_count INTEGER NOT NULL,unknown_count INTEGER NOT NULL,
    status TEXT NOT NULL CHECK(status='OWNER_PREPARED_NOT_INDEPENDENTLY_RECONCILED'),created_at TEXT NOT NULL);
   CREATE TABLE IF NOT EXISTS founder_portfolio_reconciliation_events(
    event_id TEXT PRIMARY KEY,reconciliation_id TEXT NOT NULL REFERENCES founder_portfolio_reconciliations(reconciliation_id),
    actor_id TEXT NOT NULL CHECK(actor_id='FGT'),
    event_type TEXT NOT NULL CHECK(event_type='FOUNDER_PORTFOLIO_RECONCILIATION_RECORDED'),
    report_sha256 TEXT NOT NULL,occurred_at TEXT NOT NULL);
   CREATE TRIGGER IF NOT EXISTS founder_portfolio_reconciliations_no_update BEFORE UPDATE ON founder_portfolio_reconciliations
    BEGIN SELECT RAISE(ABORT,'Founder portfolio reconciliations are immutable'); END;
   CREATE TRIGGER IF NOT EXISTS founder_portfolio_reconciliations_no_delete BEFORE DELETE ON founder_portfolio_reconciliations
    BEGIN SELECT RAISE(ABORT,'Founder portfolio reconciliations are immutable'); END;
   CREATE TRIGGER IF NOT EXISTS founder_portfolio_reconciliation_events_no_update BEFORE UPDATE ON founder_portfolio_reconciliation_events
    BEGIN SELECT RAISE(ABORT,'Founder portfolio reconciliation events are immutable'); END;
   CREATE TRIGGER IF NOT EXISTS founder_portfolio_reconciliation_events_no_delete BEFORE DELETE ON founder_portfolio_reconciliation_events
    BEGIN SELECT RAISE(ABORT,'Founder portfolio reconciliation events are immutable'); END;
   """)
 def _owner(self,token,*,_connection):
  if not _connection.in_transaction:raise RuntimeError("Owner authorization requires the consuming personal-data transaction")
  identity=self.owner_sessions.verify(token,_connection=_connection)
  if getattr(identity,"owner_id",None)!=self.OWNER_ID:raise PermissionError("Constitutional FGT Owner authorization required")
 def _normalize(self,source,records):
  if not isinstance(records,list) or not 1<=len(records)<=500:
   raise FounderPortfolioReconciliationError("records must contain 1..500 entries")
  normalized=[];ids=set()
  for item in records:
   if not isinstance(item,dict) or set(item)-_FIELDS:
    raise FounderPortfolioReconciliationError("Record contains unsupported fields")
   rid=item.get("record_id");kind=item.get("record_type");state=item.get("provenance_state")
   if not isinstance(rid,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",rid) or rid in ids:
    raise FounderPortfolioReconciliationError("record_id must be unique and bounded")
   if kind not in _RECORD_TYPES or state not in _STATES:
    raise FounderPortfolioReconciliationError("Unsupported record_type or provenance_state")
   ids.add(rid);record={k:item.get(k) for k in _FIELDS if k in item}
   record.update(record_id=rid,record_type=kind,provenance_state=state)
   for field,limit in (("subject_ref",160),("issuer_ref",160),("asset_class",80),("liquidity_state",32),("quantity_unit",32),("formula",500),("unknown_reason",500)):
    value=record.get(field)
    if value is not None and (not isinstance(value,str) or len(value)>limit):
     raise FounderPortfolioReconciliationError(f"{field} must be bounded text")
   record["quantity"]=_decimal(record.get("quantity"),"quantity")
   record["amount"]=_decimal(record.get("amount"),"amount")
   currency=record.get("currency")
   if currency is not None and (not isinstance(currency,str) or not re.fullmatch(r"[A-Za-z]{3}",currency)):
    raise FounderPortfolioReconciliationError("currency must be a three-letter code or unknown")
   record["currency"]=currency.upper() if currency else None
   liquidity=record.get("liquidity_state")
   if liquidity is not None and liquidity not in {"LIQUID","ILLIQUID","UNKNOWN","UNASSESSED","RESTRICTED"}:
    raise FounderPortfolioReconciliationError("liquidity_state is unsupported")
   if record.get("as_of") is not None:
    try:record["as_of"]=_timestamp(record["as_of"],"as_of")
    except FounderPortfolioIntakeError as exc:raise FounderPortfolioReconciliationError(str(exc)) from exc
   if state in {"SOURCE_REPORTED","STALE"}:
    expected=_hash(record.get("source_value_sha256"),"source_value_sha256")
    actual=hashlib.sha256(_canonical(_pointer(source,record.get("source_path"))).encode()).hexdigest()
    if actual!=expected:raise FounderPortfolioReconciliationError("Source value digest does not match immutable source snapshot")
    if state=="STALE" and record.get("as_of") is None:
     raise FounderPortfolioReconciliationError("Stale records require as_of")
   elif state=="MANUALLY_ENTERED":_hash(record.get("evidence_sha256"),"evidence_sha256")
   elif state=="DERIVED":
    if not isinstance(record.get("formula"),str) or not record["formula"].strip():
     raise FounderPortfolioReconciliationError("Derived records require a formula")
    inputs=record.get("input_record_ids")
    if not isinstance(inputs,list) or not inputs or any(not isinstance(x,str) for x in inputs) or len(set(inputs))!=len(inputs):
     raise FounderPortfolioReconciliationError("Derived records require unique input_record_ids")
    _hash(record.get("evidence_sha256"),"evidence_sha256")
    if record["amount"] is None and record["quantity"] is None:raise FounderPortfolioReconciliationError("Derived records require an amount or quantity")
   elif state=="DISPUTED":
    _hash(record.get("evidence_sha256"),"evidence_sha256")
    if not isinstance(record.get("unknown_reason"),str) or not record["unknown_reason"].strip():
     raise FounderPortfolioReconciliationError("Disputed records require a reason")
   elif state=="UNKNOWN":
    if record["amount"] is not None or record["quantity"] is not None:
     raise FounderPortfolioReconciliationError("UNKNOWN records cannot contain invented amounts or quantities")
    if not isinstance(record.get("unknown_reason"),str) or not record["unknown_reason"].strip():
     raise FounderPortfolioReconciliationError("UNKNOWN records require an explicit reason")
   normalized.append(record)
  for record in normalized:
   if record["provenance_state"]=="DERIVED":
    inputs=record["input_record_ids"]
    if any(not isinstance(x,str) or x not in ids or x==record["record_id"] for x in inputs):
     raise FounderPortfolioReconciliationError("Derived records may reference other records in this reconciliation")
  return normalized
 def create_reconciliation(self,*,owner_session,snapshot_id,records,retention_days=365):
  with closing(self.snapshots._authorized_connection(write=True)) as auth_db, auth_db:
   self._owner(owner_session,_connection=auth_db)
  if not self.vault.protection_ready:
   return {"status":"DISABLED_NO_APPROVED_ENCRYPTION_PROVIDER","reconciliation_created":False}
  snapshot=self.snapshots.read_snapshot(owner_session=owner_session,snapshot_id=snapshot_id)
  source=snapshot.get("source_payload")
  if not isinstance(source,dict):raise FounderPortfolioReconciliationError("Bound source snapshot is invalid")
  normalized=self._normalize(source,records)
  counts={state:sum(1 for x in normalized if x["provenance_state"]==state) for state in sorted(_STATES)}
  now=datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
  report={"format":"WI_FOUNDER_PORTFOLIO_RECONCILIATION_V1",
   "reconciliation_id":"founder-recon-"+uuid.uuid4().hex,"snapshot_id":snapshot_id,
   "source_sha256":snapshot["source_sha256"],"created_at":now,"records":normalized,
   "provenance_counts":counts,"status":"OWNER_PREPARED_NOT_INDEPENDENTLY_RECONCILED",
   "unknowns_preserved":True,"ownership_verified":False,"valuation_verified":False,
   "tax_status":"UNASSESSED","fx_status":"UNASSESSED","independent_reconciliation":"NOT_PERFORMED"}
  report_sha=hashlib.sha256(_canonical(report).encode()).hexdigest()
  artifact=self.vault.put(report,actor_id=self.OWNER_ID,department=self.DEPARTMENT,
   allowed_agents=[self.OWNER_ID],data_class="RESTRICTED",retention_days=retention_days)
  unknown_count=counts["UNKNOWN"]+counts["DISPUTED"]
  # Vault writes happen outside the attached-DB transaction; revalidate before
  # committing the personal receipt/event to close the revocation race.
  with closing(self.snapshots._authorized_connection(write=True)) as db, db:
   self._owner(owner_session,_connection=db)
   db.execute("INSERT INTO founder_portfolio_reconciliations VALUES(?,?,?,?,?,?,?,?,?)",
    (report["reconciliation_id"],snapshot_id,artifact["artifact_ref"],snapshot["source_sha256"],
     report_sha,len(normalized),unknown_count,report["status"],now))
   db.execute("INSERT INTO founder_portfolio_reconciliation_events VALUES(?,?,?,?,?,?)",
    (str(uuid.uuid4()),report["reconciliation_id"],self.OWNER_ID,
     "FOUNDER_PORTFOLIO_RECONCILIATION_RECORDED",report_sha,now))
  return {"reconciliation_id":report["reconciliation_id"],"snapshot_id":snapshot_id,
   "status":report["status"],"record_count":len(normalized),"unknown_or_disputed_count":unknown_count,
   "provenance_counts":counts,"report_sha256":report_sha,"encryption_state":artifact["encryption_state"],
   "independent_reconciliation":"NOT_PERFORMED"}
 def list_reconciliations(self,*,owner_session,limit=100):
  if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:
   raise FounderPortfolioReconciliationError("limit must be between 1 and 200")
  with closing(self.snapshots._authorized_connection(write=False)) as db, db:
   self._owner(owner_session,_connection=db)
   db.row_factory=sqlite3.Row
   rows=[dict(x) for x in db.execute("""SELECT reconciliation_id,snapshot_id,source_sha256,
    report_sha256,record_count,unknown_count,status,created_at FROM founder_portfolio_reconciliations
    ORDER BY created_at DESC LIMIT ?""",(limit,)).fetchall()]
  return {"compartment":"FOUNDER_PERSONAL","read_only":True,"reports":rows,"raw_records_included":False}
 def read_reconciliation(self,*,owner_session,reconciliation_id):
  with closing(self.snapshots._authorized_connection(write=True)) as db, db:
   self._owner(owner_session,_connection=db)
   row=db.execute("SELECT artifact_ref,report_sha256 FROM founder_portfolio_reconciliations WHERE reconciliation_id=?",
    (reconciliation_id,)).fetchone()
   if row is None:raise FounderPortfolioReconciliationError("Founder reconciliation is unavailable")
   # Keep the Owner read snapshot open through retrieval and integrity validation.
   report=self.vault.get_owner(row[0],owner_id=self.OWNER_ID,owner_token=owner_session,
    owner_sessions=self.owner_sessions,_connection=db)
   if hashlib.sha256(_canonical(report).encode()).hexdigest()!=row[1]:
    raise FounderPortfolioReconciliationError("Reconciliation report integrity check failed")
   return report
