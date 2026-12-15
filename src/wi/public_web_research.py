"""Owner-invoked public web research intake with quota, provenance and quarantine."""
from __future__ import annotations
import hashlib,json,math,sqlite3
from pathlib import Path
from urllib.parse import urlsplit
from .ledger import EventLedger,utc_now
from contextlib import closing

class PublicWebResearch:
 def __init__(self,database:str|Path,ledger:EventLedger,*,daily_limit:int=30,owner_sessions=None,owner_id="FGT"):
  if isinstance(daily_limit,bool) or not 1<=daily_limit<=100:raise ValueError("daily_limit must be 1–100")
  self.database=str(Path(database).resolve());self.ledger=ledger;self.daily_limit=daily_limit;self.owner_sessions=owner_sessions;self.owner_id=owner_id
  if owner_sessions is not None and hasattr(owner_sessions,"database") and Path(owner_sessions.database).resolve()!=Path(self.database).resolve():
   raise ValueError("PublicWebResearch and OwnerSessionAuthority must share one database")
  if Path(ledger.database).resolve()!=Path(self.database).resolve():
   raise ValueError("PublicWebResearch and EventLedger must share one database")
  Path(self.database).parent.mkdir(parents=True,exist_ok=True)
  with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   db.execute("CREATE TABLE IF NOT EXISTS web_research_quota(day TEXT PRIMARY KEY,requests INTEGER NOT NULL)")
   db.execute("""CREATE TABLE IF NOT EXISTS web_research_runs(
    search_id TEXT PRIMARY KEY,actor_id TEXT NOT NULL,query_hash TEXT NOT NULL,query_text TEXT NOT NULL,
    result_count INTEGER NOT NULL,results_json TEXT NOT NULL,results_hash TEXT NOT NULL,status TEXT NOT NULL,
    created_at TEXT NOT NULL)""")
 def search(self,*,query:str,actor_id:str,adapter,owner_session:str|None=None)->dict:
  if not isinstance(query,str) or not query.strip() or len(query)>1000:raise ValueError("Public query must be 1–1000 characters")
  if not isinstance(actor_id,str) or not actor_id.strip():raise ValueError("Authenticated actor is required")
  day=utc_now()[:10]
  with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   if owner_session is not None:self._authorize_owner_read(db,owner_session)
   elif self.owner_sessions is not None:raise PermissionError("Owner session required for public web research")
   row=db.execute("SELECT requests FROM web_research_quota WHERE day=?",(day,)).fetchone()
   used=row[0] if row else 0
   if used>=self.daily_limit:raise PermissionError("WI daily public research budget exhausted")
   db.execute("INSERT INTO web_research_quota VALUES(?,1) ON CONFLICT(day) DO UPDATE SET requests=requests+1",(day,))
  result=adapter.search(query=query,max_results=10)
  cleaned=[];seen=set()
  for item in result.get("results",[]):
   url=item.get("url","")
   try:
    parsed=urlsplit(url)
    if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or len(url)>2048:continue
   except Exception:continue
   canonical=parsed._replace(fragment="").geturl()
   if canonical in seen:continue
   seen.add(canonical)
   score=item.get("score")
   if isinstance(score,bool) or not isinstance(score,(int,float)) or not math.isfinite(score):score=None
   cleaned.append({"title":str(item.get("title",""))[:500],"url":canonical,
    "publisher_domain":parsed.hostname.lower(),"snippet":str(item.get("snippet",""))[:4000],
    "search_score":score,"published_date":item.get("published_date"),
    "editorial_perspective":"NOT_ASSESSED","claim_status":"UNVERIFIED",
    "ingestion_status":"QUARANTINED_UNREVIEWED"})
  search_id=hashlib.sha256((actor_id+day+query+utc_now()).encode()).hexdigest()[:32]
  payload=json.dumps(cleaned,ensure_ascii=False,sort_keys=True,separators=(",",":"))
  digest=hashlib.sha256(payload.encode()).hexdigest()
  with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
   db.execute("BEGIN IMMEDIATE")
   if owner_session is not None:self._authorize_owner_read(db,owner_session)
   elif self.owner_sessions is not None:raise PermissionError("Owner session required for public web research")
   db.execute("INSERT INTO web_research_runs VALUES(?,?,?,?,?,?,?,?,?)",
    (search_id,actor_id,hashlib.sha256(query.encode()).hexdigest(),query.strip(),len(cleaned),payload,digest,"QUARANTINED",utc_now()))
   self.ledger.append_in_transaction(db,actor_id=actor_id,actor_version="public-web-search-v1",domain="knowledge-source",
    event_type="research.web_search.completed",aggregate_id=search_id,correlation_id=search_id,
    payload={"query_hash":hashlib.sha256(query.encode()).hexdigest(),"result_count":len(cleaned),"results_hash":digest,"status":"QUARANTINED"})
  return self.get_authenticated(search_id,owner_token=owner_session) if owner_session is not None else self.get(search_id)
 def _authorize_owner_read(self,db,owner_token):
  if self.owner_sessions is None:
   from .owner_auth import verify_owner_token
   owner_id=verify_owner_token(owner_token)["actor_id"]
  else:owner_id=self.owner_sessions.verify(owner_token,_connection=db).owner_id
  if owner_id!=self.owner_id:raise PermissionError("Authenticated session is not the configured PublicWebResearch Owner")
  return owner_id
 def get_authenticated(self,search_id:str,*,owner_token:str)->dict:
  with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
   db.execute("BEGIN")
   self._authorize_owner_read(db,owner_token)
   row=db.execute("SELECT search_id,actor_id,query_text,result_count,results_hash,status,created_at,results_json FROM web_research_runs WHERE search_id=?",(search_id,)).fetchone()
  if not row:raise KeyError(search_id)
  return {"search_id":row[0],"actor_id":row[1],"query":row[2],"result_count":row[3],
   "results_hash":row[4],"status":row[5],"created_at":row[6],"results":json.loads(row[7])}
 def get(self,search_id:str)->dict:
  with closing(sqlite3.connect(self.database)) as db, db:
   row=db.execute("SELECT search_id,actor_id,query_text,result_count,results_hash,status,created_at,results_json FROM web_research_runs WHERE search_id=?",(search_id,)).fetchone()
  if not row:raise KeyError(search_id)
  return {"search_id":row[0],"actor_id":row[1],"query":row[2],"result_count":row[3],
   "results_hash":row[4],"status":row[5],"created_at":row[6],"results":json.loads(row[7])}
 def list_authenticated(self,*,owner_token:str,limit:int=30)->list[dict]:
  if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=100:raise ValueError("limit must be 1–100")
  with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
   db.execute("BEGIN")
   self._authorize_owner_read(db,owner_token)
   rows=db.execute("SELECT search_id,query_text,result_count,results_hash,status,created_at FROM web_research_runs ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
  return [{"search_id":r[0],"query":r[1],"result_count":r[2],"results_hash":r[3],"status":r[4],"created_at":r[5]} for r in rows]
 def list(self,*,limit:int=30)->list[dict]:
  if not 1<=limit<=100:raise ValueError("limit must be 1–100")
  with closing(sqlite3.connect(self.database)) as db, db:
   rows=db.execute("SELECT search_id,query_text,result_count,results_hash,status,created_at FROM web_research_runs ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
  return [{"search_id":r[0],"query":r[1],"result_count":r[2],"results_hash":r[3],"status":r[4],"created_at":r[5]} for r in rows]
