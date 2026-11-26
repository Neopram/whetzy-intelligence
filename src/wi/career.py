"""Evidence-linked agent career history and institutional CV projections.

Career rank/position/skills are intentionally separate from clearance and permissions.
The append-only ledger remains the source of historical truth.
"""
from __future__ import annotations
from collections import defaultdict
from pathlib import Path
from typing import Any
from .ledger import EventLedger

CAREER_EVENTS={
 "career.state.changed","career.position.appointed","career.position.ended",
 "career.skill.proposed","career.skill.practiced","career.skill.verified",
 "career.skill.revalidated","career.skill.staled","career.achievement.recorded",
 "career.mentorship.recorded","career.audit.recorded","career.appeal.recorded",
 "career.runtime.migrated","career.retired","career.reactivated",
}
STATES={"CANDIDATE","INCUBATING","APPRENTICE","ASSOCIATE","SPECIALIST","SENIOR_SPECIALIST",
        "PRINCIPAL","FELLOW","EXECUTIVE_CANDIDATE","EXECUTIVE","SABBATICAL","DORMANT","RETIRED","ARCHIVED"}
EVIDENCE_STATUS={"DECLARED","OBSERVED","VERIFIED","DISPUTED","SUPERSEDED","UNKNOWN"}

class CareerService:
    def __init__(self,ledger:EventLedger):
        self.ledger=ledger

    @staticmethod
    def _required(data:dict[str,Any],*keys:str)->None:
        missing=[k for k in keys if not isinstance(data.get(k),str) or not data[k].strip()]
        if missing:raise ValueError("Required fields missing    def _validate_record(self,*,agent_id:str,event_type:str,actor_id:str,actor_version:str,
                         department:str,payload:dict[str,Any])->None:
        self._required({"agent_id":agent_id,"actor_id":actor_id,
            "actor_version":actor_version,"department":department},"agent_id","actor_id",
            "actor_version","department")
        if event_type not in CAREER_EVENTS:raise ValueError("Unsupported career event")
        if not isinstance(payload,dict):raise ValueError("payload must be a dictionary")
        if event_type=="career.state.changed":
            self._required(payload,"state","reason")
            if payload["state"] not in STATES:raise ValueError("Unknown career state")
        elif event_type=="career.skill.verified":
            self._required(payload,"skill_id","rubric_version","benchmark_version",
                           "evidence_ref","assessor_id","runtime_version")
            if payload.get("status","VERIFIED")!="VERIFIED":raise ValueError("Verified skill event must be VERIFIED")
            if payload.get("assessor_id")==agent_id:raise ValueError("Self-certification is prohibited")
            if int(payload.get("sample_size",0))<1:raise ValueError("sample_size must be positive")
        elif event_type=="career.position.appointed":
            self._required(payload,"position_id","mandate_id","start_at","approving_council")
            if payload.get("clearance") or payload.get("permissions"):
                raise ValueError("Career appointment cannot grant clearance or permissions")
        elif event_type=="career.runtime.migrated":
            self._required(payload,"from_runtime","to_runtime","migration_suite","result","evidence_ref")
            if payload["result"]!="PASS":raise ValueError("Runtime migration must pass before promotion")
        elif event_type=="career.retired":
            self._required(payload,"reason","credential_revocation_ref")

    def record(self,*,agent_id:str,event_type:str,actor_id:str,actor_version:str,
               department:str,payload:dict[str,Any]):
        self._validate_record(agent_id=agent_id,event_type=event_type,actor_id=actor_id,
            actor_version=actor_version,department=department,payload=payload)
        return self.ledger.append(actor_id=actor_id,actor_version=actor_version,domain=department,
            event_type=event_type,aggregate_id=agent_id,correlation_id=agent_id,payload=payload)

    def record_in_transaction(self,db,*,agent_id:str,event_type:str,actor_id:str,
                              actor_version:str,department:str,payload:dict[str,Any]):
        """Append a validated career event within a caller-owned domain transaction."""
        if not db.in_transaction:
            raise ValueError("CareerService requires an active caller-owned transaction")
        actual_database=db.execute("PRAGMA database_list").fetchone()[2]
        if not actual_database or Path(actual_database).resolve()!=Path(self.ledger.database).resolve():
            raise ValueError("CareerService and caller transaction must share one database")
        self._validate_record(agent_id=agent_id,event_type=event_type,actor_id=actor_id,
            actor_version=actor_version,department=department,payload=payload)
        return self.ledger.append_in_transaction(db,actor_id=actor_id,actor_version=actor_version,
            domain=department,event_type=event_type,aggregate_id=agent_id,
            correlation_id=agent_id,payload=payload)
gent_id,payload=payload)

    def institutional_cv(self,agent_id:str)->dict[str,Any]:
        events=self.ledger.list_events(aggregate_id=agent_id,limit=10000)
        timeline=[]
        skills={}
        positions=[]
        runtime_generations=[]
        for event in events:
            p=event.payload
            item={"event_id":event.event_id,"at":event.timestamp_utc,"event_type":event.event_type,
                  "actor_id":event.actor_id,"actor_version":event.actor_version,"evidence_status":"OBSERVED",
                  "payload":p}
            timeline.append(item)
            if event.event_type=="career.skill.verified":
                skills[p["skill_id"]]={"status":"VERIFIED","rubric_version":p["rubric_version"],
                    "benchmark_version":p["benchmark_version"],"evidence_ref":p["evidence_ref"],
                    "assessor_id":p["assessor_id"],"runtime_version":p["runtime_version"],
                    "sample_size":p["sample_size"],"event_id":event.event_id}
            elif event.event_type=="career.position.appointed":positions.append(item)
            elif event.event_type=="career.runtime.migrated":runtime_generations.append(item)
            elif event.event_type=="career.skill.staled":
                if p.get("skill_id") in skills:skills[p["skill_id"]]["status"]="STALE"
            elif event.event_type=="career.skill.revalidated":
                if p.get("skill_id") in skills:skills[p["skill_id"]]["status"]="VERIFIED"
        latest_state=next((e.payload["state"] for e in reversed(events) if e.event_type=="career.state.changed"),"UNKNOWN")
        return {"agent_id":agent_id,"career_state":latest_state,"event_count":len(events),
            "verified_skills":skills,"positions":positions,"runtime_generations":runtime_generations,
            "timeline":timeline,"source":"append_only_event_ledger",
            "note":"CV is an evidence-linked projection; event history is authoritative. No permissions are implied."}
