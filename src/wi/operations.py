"""Governed cross-department operations planning and venture pipeline primitives.

This module stores plans and opportunity evidence; it does not launch workers, approve
missions, spend money, publish externally or mutate connected products.
"""
from __future__ import annotations
import json,re,sqlite3
from pathlib import Path
from typing import Any
from .ledger import EventLedger,canonical_json,utc_now
from contextlib import closing

_ID=re.compile(r"^[a-z0-9][a-z0-9._-]{1,79}$")
_STAGE_ORDER=("DISCOVERY","PROBLEM_VALIDATION","SOLUTION_VALIDATION","MVP","PILOT","COMMERCIAL","SCALE","REJECTED","PARKED")
_ACTIVE_STAGES=set(_STAGE_ORDER[:-2])

class OperationsStore:
    def __init__(self,database:str|Path,ledger:EventLedger,*,owner_id:str,department_catalog:str|Path):
        if not owner_id.strip(): raise ValueError("owner_id is required")
        self.database=str(Path(database).resolve());self.ledger=ledger;self.owner_id=owner_id
        if Path(ledger.database).resolve()!=Path(self.database).resolve():
            raise ValueError("OperationsStore and EventLedger must share one database")
        catalog=json.loads(Path(department_catalog).read_text(encoding="utf-8"))
        self.departments={d["id"]:d for d in catalog.get("departments",[]) if isinstance(d,dict) and d.get("id")}
        if not self.departments: raise ValueError("Department catalog is empty")
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS operation_plans(
                plan_id TEXT PRIMARY KEY,title TEXT NOT NULL,objective TEXT NOT NULL,
                owner_id TEXT NOT NULL,status TEXT NOT NULL,plan_json TEXT NOT NULL,
                created_at TEXT NOT NULL,updated_at TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS venture_opportunities(
                opportunity_id TEXT PRIMARY KEY,name TEXT NOT NULL,problem TEXT NOT NULL,
                buyer TEXT NOT NULL,department TEXT NOT NULL,stage TEXT NOT NULL,
                evidence_json TEXT NOT NULL,assumptions_json TEXT NOT NULL,
                owner_decision TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL)""")

    def department_inventory(self)->dict[str,Any]:
        return {"total":len(self.departments),"departments":[
            {"id":d["id"],"name":d.get("name",d["id"]),"status":d.get("status","unspecified"),
             "council":d.get("council"),"compartment":d.get("compartment"),
             "teams":len(d.get("teams",[])),"purpose":d.get("purpose","")}
            for d in self.departments.values()]}

    def create_plan(self,*,plan_id:str,title:str,objective:str,tasks:list[dict[str,Any]],actor_id:str)->dict[str,Any]:
        if actor_id!=self.owner_id: raise PermissionError("Only the Owner can create an institution-wide execution plan")
        if not _ID.fullmatch(plan_id) or not title.strip() or not objective.strip(): raise ValueError("Invalid plan identity")
        if not isinstance(tasks,list) or not tasks or len(tasks)>100: raise ValueError("Plan requires 1–100 tasks")
        seen=set();normalized=[]
        for task in tasks:
            if not isinstance(task,dict): raise ValueError("Each task must be an object")
            tid=task.get("id");dept=task.get("department");deps=task.get("depends_on",[])
            if not isinstance(tid,str) or not _ID.fullmatch(tid) or tid in seen: raise ValueError("Task IDs must be unique safe identifiers")
            if dept not in self.departments: raise ValueError(f"Unknown department: {dept}")
            if not isinstance(deps,list) or any(not isinstance(x,str) for x in deps): raise ValueError("depends_on must be a list of task IDs")
            if any(not isinstance(task.get(k),str) or not task[k].strip() for k in ("title","objective","acceptance")):
                raise ValueError("Each task requires title, objective and acceptance criteria")
            seen.add(tid);normalized.append({"id":tid,"department":dept,"title":task["title"],
                "objective":task["objective"],"acceptance":task["acceptance"],"depends_on":deps,
                "status":"BLOCKED" if deps else "PLANNED"})
        for t in normalized:
            if any(dep not in seen or dep==t["id"] for dep in t["depends_on"]): raise ValueError("Unknown or self-referential dependency")
        graph={t["id"]:t["depends_on"] for t in normalized};visiting=set();visited=set()
        def visit(node):
            if node in visiting: raise ValueError("Task dependency cycle detected")
            if node in visited:return
            visiting.add(node)
            for dep in graph[node]:visit(dep)
            visiting.remove(node);visited.add(node)
        for node in graph:visit(node)
        now=utc_now();payload={"schema_version":"1.0.0","tasks":normalized,"approval_state":"OWNER_APPROVAL_REQUIRED"}
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT INTO operation_plans VALUES (?,?,?,?,?,?,?,?)",
                (plan_id,title,objective,actor_id,"DRAFT",canonical_json(payload),now,now))
            ev=self.ledger.append_in_transaction(db,actor_id=actor_id,actor_version="owner",domain="core",
                event_type="operations.plan.created",aggregate_id=plan_id,correlation_id=plan_id,
                payload={"task_count":len(normalized),"departments":sorted({t["department"] for t in normalized}),
                         "approval_state":"OWNER_APPROVAL_REQUIRED"})
        return self.get_plan(plan_id)|{"event_id":ev.event_id}

    def get_plan(self,plan_id:str)->dict[str,Any]:
        with closing(sqlite3.connect(self.database)) as db, db:
            row=db.execute("SELECT plan_id,title,objective,owner_id,status,plan_json,created_at,updated_at FROM operation_plans WHERE plan_id=?",(plan_id,)).fetchone()
        if not row: raise KeyError(plan_id)
        return {"id":row[0],"title":row[1],"objective":row[2],"owner_id":row[3],"status":row[4],
                "plan":json.loads(row[5]),"created_at":row[6],"updated_at":row[7]}

    def list_plans(self,limit:int=50)->list[dict[str,Any]]:
        if not 1<=limit<=100: raise ValueError("limit must be 1–100")
        with closing(sqlite3.connect(self.database)) as db, db:
            ids=[r[0] for r in db.execute("SELECT plan_id FROM operation_plans ORDER BY updated_at DESC LIMIT ?",(limit,))]
        return [self.get_plan(x) for x in ids]

    def record_opportunity(self,*,opportunity_id:str,name:str,problem:str,buyer:str,department:str,
                           evidence:list[dict[str,str]],assumptions:list[str],actor_id:str)->dict[str,Any]:
        if actor_id!=self.owner_id: raise PermissionError("Opportunity registration requires Owner authorization")
        if not _ID.fullmatch(opportunity_id) or department not in self.departments: raise ValueError("Invalid opportunity identity or department")
        if any(not isinstance(x,str) or not x.strip() for x in (name,problem,buyer)): raise ValueError("Name, problem and buyer are required")
        if not isinstance(evidence,list) or len(evidence)>100 or any(not isinstance(e,dict) or set(e)-{"ref","type","note"} or not all(isinstance(e.get(k),str) and e[k].strip() for k in ("ref","type")) for e in evidence):
            raise ValueError("Evidence must contain safe references and types, not raw unverified claims")
        if not isinstance(assumptions,list) or len(assumptions)>100 or any(not isinstance(x,str) or not x.strip() for x in assumptions): raise ValueError("Invalid assumptions")
        now=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT INTO venture_opportunities VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (opportunity_id,name,problem,buyer,department,"DISCOVERY",canonical_json(evidence),
                 canonical_json(assumptions),"NOT_DECIDED",now,now))
            self.ledger.append_in_transaction(db,actor_id=actor_id,actor_version="owner",domain=department,
                event_type="venture.opportunity.registered",aggregate_id=opportunity_id,correlation_id=opportunity_id,
                payload={"stage":"DISCOVERY","evidence_count":len(evidence),"assumption_count":len(assumptions),
                         "owner_decision":"NOT_DECIDED"})
        return self.get_opportunity(opportunity_id)

    def get_opportunity(self,opportunity_id:str)->dict[str,Any]:
        with closing(sqlite3.connect(self.database)) as db, db:
            r=db.execute("SELECT opportunity_id,name,problem,buyer,department,stage,evidence_json,assumptions_json,owner_decision,created_at,updated_at FROM venture_opportunities WHERE opportunity_id=?",(opportunity_id,)).fetchone()
        if not r:raise KeyError(opportunity_id)
        return {"id":r[0],"name":r[1],"problem":r[2],"buyer":r[3],"department":r[4],"stage":r[5],
                "evidence":json.loads(r[6]),"assumptions":json.loads(r[7]),"owner_decision":r[8],"created_at":r[9],"updated_at":r[10]}

    def advance_opportunity(self,*,opportunity_id:str,next_stage:str,actor_id:str,decision_evidence:list[str])->dict[str,Any]:
        if actor_id!=self.owner_id: raise PermissionError("Only Owner can advance venture stage gates")
        if next_stage not in _STAGE_ORDER: raise ValueError("Unknown venture stage")
        if not decision_evidence or any(not isinstance(x,str) or not x.strip() for x in decision_evidence): raise ValueError("Stage transition requires evidence references")
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            current=db.execute("SELECT department,stage FROM venture_opportunities WHERE opportunity_id=?",(opportunity_id,)).fetchone()
            if current is None:raise KeyError(opportunity_id)
            current_department,current_stage=current
            idx=_STAGE_ORDER.index(current_stage)
            if next_stage not in {"REJECTED","PARKED"} and _STAGE_ORDER.index(next_stage)!=idx+1:
                raise ValueError("Venture stages must advance one gate at a time")
            if current_stage in {"REJECTED","PARKED","SCALE"}: raise ValueError("Terminal venture stage cannot advance")
            changed=db.execute("UPDATE venture_opportunities SET stage=?,owner_decision=?,updated_at=? WHERE opportunity_id=? AND stage=?",
                (next_stage,"OWNER_APPROVED_WITH_EVIDENCE",utc_now(),opportunity_id,current_stage)).rowcount
            if changed!=1:raise ValueError("Venture stage changed concurrently; reload and retry")
            self.ledger.append_in_transaction(db,actor_id=actor_id,actor_version="owner",domain=current_department,
                event_type="venture.stage.advanced",aggregate_id=opportunity_id,correlation_id=opportunity_id,
                payload={"from":current_stage,"to":next_stage,"decision_evidence":decision_evidence})
        return self.get_opportunity(opportunity_id)

    def list_opportunities(self,limit:int=100)->list[dict[str,Any]]:
        if not 1<=limit<=200:raise ValueError("limit must be 1–200")
        with closing(sqlite3.connect(self.database)) as db, db:
            ids=[r[0] for r in db.execute("SELECT opportunity_id FROM venture_opportunities ORDER BY updated_at DESC LIMIT ?",(limit,))]
        return [self.get_opportunity(x) for x in ids]
