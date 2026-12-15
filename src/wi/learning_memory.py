"""Versioned evidence-gated learning and institutional memory promotion."""
from __future__ import annotations
import json,sqlite3,re
from contextlib import closing
from pathlib import Path
from typing import Any
from .ledger import EventLedger,utc_now

_HASH=re.compile(r"^[a-f0-9]{64}$")
class LearningMemory:
 def __init__(self,database:str|Path,ledger:EventLedger,*,owner_id:str):
  if not isinstance(owner_id,str) or not owner_id.strip():raise ValueError("owner_id is required")
  if str(database)==":memory:":raise ValueError("LearningMemory requires a file-backed SQLite database")
  self.database=str(Path(database).resolve());self.ledger=ledger;self.owner_id=owner_id
  if Path(ledger.database).resolve()!=Path(self.database).resolve():
   raise ValueError("LearningMemory and EventLedger must share one database")
  Path(self.database).parent.mkdir(parents=True,exist_ok=True)
  with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   db.execute("""CREATE TABLE IF NOT EXISTS learning_proposals(
    proposal_id TEXT PRIMARY KEY,author_id TEXT NOT NULL,topic TEXT NOT NULL,proposal_type TEXT NOT NULL,
    visibility TEXT NOT NULL,compartment TEXT NOT NULL,summary TEXT NOT NULL,artifact_ref TEXT NOT NULL,
    artifact_hash TEXT NOT NULL,evidence_json TEXT NOT NULL,status TEXT NOT NULL,created_at TEXT NOT NULL,
    promoted_at TEXT,approval_ref TEXT)""")
   db.execute("""CREATE TABLE IF NOT EXISTS learning_reviews(
    proposal_id TEXT NOT NULL,reviewer_id TEXT NOT NULL,decision TEXT NOT NULL,evaluation_ref TEXT NOT NULL,
    created_at TEXT NOT NULL,PRIMARY KEY(proposal_id,reviewer_id))""")
   db.execute("""CREATE TABLE IF NOT EXISTS memory_versions(
    memory_id TEXT NOT NULL,version INTEGER NOT NULL,proposal_id TEXT NOT NULL,visibility TEXT NOT NULL,
    compartment TEXT NOT NULL,artifact_ref TEXT NOT NULL,artifact_hash TEXT NOT NULL,active INTEGER NOT NULL,
    created_at TEXT NOT NULL,PRIMARY KEY(memory_id,version))""")
   expected = {
    "learning_proposals": {"proposal_id","author_id","topic","proposal_type","visibility",
     "compartment","summary","artifact_ref","artifact_hash","evidence_json","status",
     "created_at","promoted_at","approval_ref"},
    "learning_reviews": {"proposal_id","reviewer_id","decision","evaluation_ref","created_at"},
    "memory_versions": {"memory_id","version","proposal_id","visibility","compartment",
     "artifact_ref","artifact_hash","active","created_at"},
   }
   for table, required in expected.items():
    actual = {row[1] for row in db.execute(f"PRAGMA table_info({table})")}
    missing = required - actual
    if missing:
     raise RuntimeError(f"Legacy {table} schema is missing required columns: " + ", ".join(sorted(missing)))
   db.execute("CREATE INDEX IF NOT EXISTS idx_learning_proposals_status_created ON learning_proposals(status,created_at)")
   db.execute("CREATE INDEX IF NOT EXISTS idx_learning_reviews_proposal ON learning_reviews(proposal_id,created_at)")
   db.execute("CREATE INDEX IF NOT EXISTS idx_memory_versions_active ON memory_versions(memory_id,active,version)")
 def propose(self,*,proposal_id:str,author_id:str,topic:str,proposal_type:str,visibility:str,
             compartment:str,summary:str,artifact_ref:str,artifact_hash:str,evidence_refs:list[str])->dict:
  if any(not isinstance(x,str) or not x.strip() for x in (proposal_id,author_id,topic,compartment,summary,artifact_ref)):
   raise ValueError("Proposal identity and content references are required")
  if proposal_type not in {"FACT","SKILL_EVIDENCE","PROCESS","MODEL_UPDATE","LESSON"}:raise ValueError("Invalid proposal type")
  if visibility not in {"SHARED","PRIVATE"}:raise ValueError("Invalid visibility")
  if not isinstance(artifact_hash,str) or not _HASH.fullmatch(artifact_hash):raise ValueError("A SHA-256 artifact hash is required")
  if not isinstance(evidence_refs,list) or not 1<=len(evidence_refs)<=30 or any(not isinstance(x,str) or not x.strip() for x in evidence_refs):
   raise ValueError("One to 30 evidence references are required")
  now=utc_now()
  with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   db.execute("INSERT INTO learning_proposals VALUES(?,?,?,?,?,?,?,?,?,?,'PROPOSED',?,NULL,NULL)",
    (proposal_id,author_id,topic,proposal_type,visibility,compartment,summary,artifact_ref,artifact_hash,json.dumps(evidence_refs),now))
   self.ledger.append_in_transaction(db,actor_id=author_id,actor_version="learning-v1",domain=compartment,
    event_type="learning.proposal.created",aggregate_id=proposal_id,correlation_id=proposal_id,
    payload={"topic":topic,"proposal_type":proposal_type,"visibility":visibility,
     "artifact_hash":artifact_hash,"evidence_count":len(evidence_refs)},timestamp_utc=now)
  return self.get(proposal_id)
 def get(self,proposal_id:str)->dict:
  with closing(sqlite3.connect(self.database)) as db, db:
   db.row_factory=sqlite3.Row;row=db.execute("SELECT * FROM learning_proposals WHERE proposal_id=?",(proposal_id,)).fetchone()
   if not row:raise KeyError(proposal_id)
   item=dict(row);item["evidence_refs"]=json.loads(item.pop("evidence_json"))
   item["reviews"]=[dict(r) for r in db.execute("SELECT reviewer_id,decision,evaluation_ref,created_at FROM learning_reviews WHERE proposal_id=? ORDER BY created_at",(proposal_id,))]
  return item
 def review(self,*,proposal_id:str,reviewer_id:str,decision:str,evaluation_ref:str)->dict:
  if not isinstance(reviewer_id,str) or not reviewer_id.strip():raise ValueError("reviewer_id is required")
  if decision not in {"ACCEPT","REJECT"} or not isinstance(evaluation_ref,str) or not evaluation_ref.strip():
   raise ValueError("Review decision and evaluation evidence are required")
  now=utc_now()
  with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   row=db.execute("SELECT author_id,compartment,status FROM learning_proposals WHERE proposal_id=?",(proposal_id,)).fetchone()
   if row is None:raise KeyError(proposal_id)
   author_id,compartment,status=row
   if reviewer_id==author_id:raise PermissionError("Authors cannot review their own learning proposal")
   if status not in {"PROPOSED","UNDER_REVIEW"}:raise ValueError("Proposal is no longer reviewable")
   db.execute("INSERT INTO learning_reviews VALUES(?,?,?,?,?)",(proposal_id,reviewer_id,decision,evaluation_ref,now))
   rows=db.execute("SELECT decision FROM learning_reviews WHERE proposal_id=?",(proposal_id,)).fetchall()
   new_status="REJECTED" if any(x[0]=="REJECT" for x in rows) else "READY_FOR_OWNER" if len(rows)>=2 and all(x[0]=="ACCEPT" for x in rows) else "UNDER_REVIEW"
   db.execute("UPDATE learning_proposals SET status=? WHERE proposal_id=?",(new_status,proposal_id))
   self.ledger.append_in_transaction(db,actor_id=reviewer_id,actor_version="learning-review-v1",domain=compartment,
    event_type="learning.proposal.reviewed",aggregate_id=proposal_id,correlation_id=proposal_id,
    payload={"decision":decision,"reviewer_count":len(rows),"status":new_status},timestamp_utc=now)
  return self.get(proposal_id)
 def promote(self,*,proposal_id:str,memory_id:str,approval_ref:str,owner_id:str)->dict:
  if owner_id!=self.owner_id:raise PermissionError("Only Owner may promote institutional memory")
  if not isinstance(approval_ref,str) or not approval_ref.strip() or not isinstance(memory_id,str) or not memory_id.strip():
   raise ValueError("Owner approval reference and memory ID are required")
  now=utc_now()
  with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   proposal=db.execute("SELECT visibility,compartment,artifact_ref,artifact_hash,status FROM learning_proposals WHERE proposal_id=?",(proposal_id,)).fetchone()
   if proposal is None:raise KeyError(proposal_id)
   visibility,compartment,artifact_ref,artifact_hash,status=proposal
   if status!="READY_FOR_OWNER":raise PermissionError("Two independent positive reviews are required")
   row=db.execute("SELECT MAX(version) FROM memory_versions WHERE memory_id=?",(memory_id,)).fetchone()
   version=(row[0] or 0)+1
   db.execute("INSERT INTO memory_versions VALUES(?,?,?,?,?,?,?,?,?)",(memory_id,version,proposal_id,
    visibility,compartment,artifact_ref,artifact_hash,1,now))
   db.execute("UPDATE memory_versions SET active=0 WHERE memory_id=? AND version<>?",(memory_id,version))
   db.execute("UPDATE learning_proposals SET status='PROMOTED',promoted_at=?,approval_ref=? WHERE proposal_id=?",
    (now,approval_ref,proposal_id))
   self.ledger.append_in_transaction(db,actor_id=owner_id,actor_version="owner",domain=compartment,
    event_type="learning.memory.promoted",aggregate_id=memory_id,correlation_id=proposal_id,
    payload={"version":version,"artifact_hash":artifact_hash,"approval_ref":approval_ref},timestamp_utc=now)
  return {"memory_id":memory_id,"version":version,"status":"PROMOTED","artifact_ref":artifact_ref}
 def list_memory(self,*,reader_id:str,compartments:set[str],limit:int=100)->list[dict]:
  if not 1<=limit<=200:raise ValueError("limit must be 1–200")
  with closing(sqlite3.connect(self.database)) as db, db:
   rows=db.execute("SELECT memory_id,version,proposal_id,visibility,compartment,artifact_ref,artifact_hash,created_at FROM memory_versions WHERE active=1 ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
  return [{"memory_id":r[0],"version":r[1],"proposal_id":r[2],"visibility":r[3],"compartment":r[4],
   "artifact_ref":r[5],"artifact_hash":r[6],"created_at":r[7]} for r in rows
   if r[3]=="SHARED" and r[4] in compartments or r[3]=="PRIVATE" and r[4] in compartments and r[2] and self.get(r[2])["author_id"]==reader_id]
 def summary(self)->dict:
  with closing(sqlite3.connect(self.database)) as db, db:
   proposals=db.execute("SELECT status,COUNT(*) FROM learning_proposals GROUP BY status").fetchall()
   active=db.execute("SELECT COUNT(*) FROM memory_versions WHERE active=1").fetchone()[0]
  counts={status:count for status,count in proposals}
  return {"proposals":sum(counts.values()),"proposed":counts.get("PROPOSED",0),"under_review":counts.get("UNDER_REVIEW",0),"ready_for_owner":counts.get("READY_FOR_OWNER",0),"promoted":counts.get("PROMOTED",0),"rejected":counts.get("REJECTED",0),"active_memory_versions":active}
