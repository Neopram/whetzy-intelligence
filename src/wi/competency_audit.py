"""Evidence-aware audit of institutional agent skill coverage.

Roster specialties are declared interests, not demonstrated competence. This module
creates assessment plans and never self-certifies proficiency or changes permissions.
"""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any

UNIVERSAL_CORE={
 "research":["source-evaluation","systematic-review","reproducibility","calibrated-uncertainty"],
 "security":["prompt-injection-defense","privacy-engineering","secret-management","incident-response"],
 "communication":["written-communication","collaboration","handoff-quality","decision-documentation"],
 "execution":["task-planning","testing","quality-assurance","risk-escalation"],
 "business":["customer-discovery","unit-economics","decision-analysis","project-management"]
}
def audit_agent_competencies(*,agents_path:str|Path,skills_path:str|Path,departments_path:str|Path)->dict[str,Any]:
 roster=json.loads(Path(agents_path).read_text(encoding="utf-8"))
 taxonomy=json.loads(Path(skills_path).read_text(encoding="utf-8"))
 departments=json.loads(Path(departments_path).read_text(encoding="utf-8"))
 known={skill for domain in taxonomy.get("domains",[]) for skill in domain.get("skills",[])}
 declared={d["id"]:d for d in departments.get("departments",[])}
 results=[]
 for agent in roster:
  dept=agent.get("department","")
  profile=agent.get("profile",{})
  specialties=profile.get("specialties","")
  learning=agent.get("learning_plan",{}).get("initial_goals",[])
  declared_terms=set()
  if isinstance(specialties,str):
   declared_terms.update(x.strip().lower().replace(" ","-") for x in specialties.split(";") if x.strip())
  for item in learning:
   if isinstance(item,str): declared_terms.add(item.strip().lower().replace(" ","-"))
  missing={group:[s for s in skills if s in known] for group,skills in UNIVERSAL_CORE.items()}
  relevant=declared.get(dept,{})
  results.append({"agent_id":agent.get("agent_id"),"department":dept,
   "department_registered":dept in declared,"role":agent.get("role"),
   "declared_specialties":specialties,"universal_core_assessment":"UNASSESSED",
   "department_assessment":"UNASSESSED","required_core_domains":list(missing),
   "assessment_plan":[{"domain":group,"skills":[s for s in skills if s in known],"status":"NOT_ASSESSED"} for group,skills in missing.items()],
   "department_purpose":relevant.get("purpose","Unknown department")})
 return {"status":"AUDIT_PLAN_ONLY","registered_agents":len(roster),
  "registered_departments":len(declared),"agents":results,
  "policy":"Declared specialties, profile labels, XP and rank are not evidence of proficiency or permissions."}
