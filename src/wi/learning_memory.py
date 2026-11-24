"""Versioned evidence-gated learning and institutional memory promotion."""
from __future__ import annotations
import json,sqlite3,re
from pathlib import Path
from typing import Any
from .ledger import EventLedger,utc_now

_HASH=re.compile(r"^[a-f0-9]{64}$")
class LearningMemory:
 def __init__(self,database:str|Path,ledger:EventLedger,*,owner_id:str):
  if not owner_id.strip():raise ValueError("owner_id is required")
  self.database=str(database);self.ledger=ledger;self.owner_id=owner_id
  Path(self.database).parent.mkdir(parents=True,exist_ok=True)
  with sqlite3.connect(self.database) as db:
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
  with sqlite3.connect(self.database) as db:
   db.execute("INSERT INTO learning_proposals VALUES(?,?,?,?,?,?,?,?,?,?,'PROPOSED',?,NULL,NULL)",
    (proposal_id,author_id,topic,proposal_type,visibility,compartment,summary,artifact_ref,artifact_hash,json.dumps(evidence_refs),now))
  self.ledger.append(actor_id=author_id,actor_version="learning-v1",domain=compartment,event_type="learning.proposal.created",
   aggregate_id=proposal_id,correlation_id=proposal_id,payload={"topic":topic,"proposal_type":proposal_type,
   "visibility":visibility,"artifact_hash":artifact_hash,"evidence_count":len(evidence_refs)})
  return self.get(proposal_id)
 def get(self,proposal_id:str)->dict:
  with sqlite3.connect(self.database) as db:
   db.row_factory=sqlite3.Row;row=db.execute("SELECT * FROM learning_proposals WHERE proposal_id=?",(proposal_id,)).fetchone()
   if not row:raise KeyError(proposal_id)
   item=dict(row);item["evidence_refs"]=json.loads(item.pop("evidence_json"))
   item["reviews"]=[dict(r) for r in db.execute("SELECT reviewer_id,decision,evaluation_ref,created_at FROM learning_reviews WHERE proposal_id=? ORDER BY created_at",(proposal_id,))]
  return item
 def review(self,*,proposal_id:str,reviewer_id:str,decision:str,evaluation_ref:str)->dict:
  proposal=self.get(proposal_id)
  if reviewer_id==proposal["author_id"]:raise PermissionError("Authors cannot review their own learning proposal")
  if decision not in {"ACCEPT","REJECT"} or not evaluation_ref.strip():raise ValueError("Review decision and evaluation evidence are required")
  if proposal["status"] not in {"PROPOSED","UNDER_REVIEW"}:raise ValueError("Proposal is no longer reviewable")
  now=utc_now()
  with sqlite3.connect(self.database) as db:
   db.execute("INSERT INTO learning_reviews VALUES(?,?,?,?,?)",(proposal_id,reviewer_id,decision,evaluation_ref,now))
   rows=db.execute("SELECT decision FROM learning_reviews WHERE proposal_id=?",(proposal_id,)).fetchall()
   status="REJECTED" if any(x[0]=="REJECT" for x in rows) else "READY_FOR_OWNER" if len(rows)>=2 and all(x[0]=="ACCEPT" for x in rows) else "UNDER_REVIEW"
   db.execute("UPDATE learning_proposals SET status=? WHERE proposal_id=?",(status,proposal_id))
  self.ledger.append(actor_id=reviewer_id,actor_version="learning-review-v1",domain=proposal["compartment"],
   event_type="learning.proposal.reviewed",aggregate_id=proposal_id,correlation_id=proposal_id,
   payload={"decision":decision,"reviewer_count":len(rows),"status":status})
  return self.get(proposal_id)
 def promote(self,*,proposal_id:str,memory_id:str,approval_ref:str,owner_id:str)->dict:
  if owner_id!=self.owner_id:raise PermissionError("Only Owner may promote institutional memory")
  proposal=self.get(proposal_id)
  if proposal["status"]!="READY_FOR_OWNER":raise PermissionError("Two independent positive reviews are required")
  if not approval_ref.strip() or not memory_id.strip():raise ValueError("Owner approval reference and memory ID are required")
  with sqlite3.connect(self.database) as db:
   row=db.execute("SELECT MAX(version) FROM memory_versions WHERE memory_id=?",(memory_id,)).fetchone()
   version=(row[0] or 0)+1
   db.execute("INSERT INTO memory_versions VALUES(?,?,?,?,?,?,?,?,?)",(memory_id,version,proposal_id,
    proposal["visibility"],proposal["compartment"],proposal["artifact_ref"],proposal["artifact_hash"],1,utc_now()))
   db.execute("UPDATE memory_versions SET active=0 WHERE memory_id=? AND version<>?",(memory_id,version))
   db.execute("UPDATE learning_proposals SET status='PROMOTED',promoted_at=?,approval_ref=? WHERE proposal_id=?",
    (utc_now(),approval_ref,proposal_id))
  self.ledger.append(actor_id=owner_id,actor_version="owner",domain=proposal["compartment"],
   event_type="learning.memory.promoted",aggregate_id=memory_id,correlation_id=proposal_id,
   payload={"version":version,"artifact_hash":proposal["artifact_hash"],"approval_ref":approval_ref})
  return {"memory_id":memory_id,"version":version,"status":"PROMOTED","artifact_ref":proposal["artifact_ref"]}
 def list_memory(self,*,reader_id:str,compartments:set[str],limit:int=100)->list[dict]:
  if not 1<=limit<=200:raise ValueError("limit must be 1–200")
  with sqlite3.connect(self.database) as db:
   rows=db.execute("SELECT memory_id,version,proposal_id,visibility,compartment,artifact_ref,artifact_hash,created_at FROM memory_versions WHERE active=1 ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
  return [{"memory_id":r[0],"version":r[1],"proposal_id":r[2],"visibility":r[3],"compartment":r[4],
   "artifact_ref":r[5],"artifact_hash":r[6],"created_at":r[7]} for r in rows
   if r[3]=="SHARED" and r[4] in compartments or r[3]=="PRIVATE" and r[4] in compartments and r[2] and self.get(r[2])["author_id"]==reader_id]

    def summary(self)->dict:
        with sqlite3.connect(self.database) as db:
            proposals=db.execute("SELECT status,COUNT(*) FROM learning_proposals GROUP BY status").fetchall()
            active=db.execute("SELECT COUNT(*) FROM memory_versions WHERE active=1").fetchone()[0]
        counts={status:count for status,count in proposals}
        return {"proposals":sum(counts.values()),"proposed":counts.get("PROPOSED",0),"under_review":counts.get("UNDER_REVIEW",0),"ready_for_owner":counts.get("READY_FOR_OWNER",0),"promoted":counts.get("PROMOTED",0),"rejected":counts.get("REJECTED",0),"active_memory_versions":active}
