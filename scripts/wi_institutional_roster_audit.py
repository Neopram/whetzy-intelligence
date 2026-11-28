#!/usr/bin/env python3
"""Read-only integrity audit for WI agent roster, Academy paths and venture staffing."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def _load(root: Path, relative: str, errors: list[str]) -> Any:
    path = root / relative
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        errors.append(f"{relative}: {type(exc).__name__}: {exc}")
        return None


def audit(root: Path) -> dict[str, Any]:
    root = root.resolve()
    errors: list[str] = []
    warnings: list[str] = []
    agents = _load(root, "config/agents.json", errors)
    departments = _load(root, "config/departments.json", errors)
    taxonomy = _load(root, "config/skill_taxonomy.json", errors)
    curricula = _load(root, "config/academy_curriculum.json", errors)
    paths = _load(root, "config/agent_academy_learning_paths.json", errors)
    divisions = _load(root, "config/institutional_divisions.json", errors)
    staffing = _load(root, "config/venture_studio_staffing.json", errors)
    mission_templates = _load(root, "config/venture_studio_mission_templates.json", errors)
    principals = _load(root, "config/runtime_principals.json", errors)
    presence = _load(root, "config/headquarters_presence_assignments.json", errors)
    models = _load(root, "config/model_catalog.json", errors)
    office = _load(root, "config/office_layout.json", errors)

    if not all(x is not None for x in (agents, departments, taxonomy, curricula, paths,
                                       divisions, staffing, mission_templates, principals, presence, models, office)):
        return {
            "schema_version": "1.0.0",
            "tool": "wi_institutional_roster_audit",
            "mode": "READ_ONLY",
            "summary": {"agents": 0, "curricula": 0, "studios": 0, "errors": len(errors)},
            "errors": errors,
            "warnings": warnings,
            "limitations": ["One or more required registries could not be loaded."],
        }

    if not isinstance(agents, list):
        errors.append("config/agents.json must contain an array")
        agents = []
    departments_list = departments.get("departments", []) if isinstance(departments, dict) else []
    department_ids = {d.get("id") for d in departments_list if isinstance(d, dict)}
    profiles = {a.get("agent_id"): a for a in agents if isinstance(a, dict) and a.get("agent_id")}
    if len(profiles) != len(agents):
        errors.append("Agent IDs are missing or duplicated")
    skill_ids = {
        skill for domain in taxonomy.get("domains", [])
        if isinstance(domain, dict) for skill in domain.get("skills", [])
    }
    curriculum_list = curricula.get("curricula", []) if isinstance(curricula, dict) else []
    course_by_id = {c.get("curriculum_id"): c for c in curriculum_list
                    if isinstance(c, dict) and c.get("curriculum_id")}
    if len(course_by_id) != len(curriculum_list):
        errors.append("Curriculum IDs are missing or duplicated")

    for course in curriculum_list:
        cid = course.get("curriculum_id", "<unknown>")
        if course.get("department") not in department_ids:
            errors.append(f"Curriculum {cid} references an unknown department")
        skills = course.get("skill_ids")
        if not isinstance(skills, list) or len(skills) != 1 or skills[0] not in skill_ids:
            errors.append(f"Curriculum {cid} must certify exactly one known skill")
        for prerequisite in course.get("prerequisites", []):
            if not any(c.get("certification_id") == prerequisite for c in curriculum_list):
                errors.append(f"Curriculum {cid} has unknown prerequisite certification {prerequisite}")

    path_list = paths.get("agent_paths", []) if isinstance(paths, dict) else []
    path_by_agent = {p.get("agent_id"): p for p in path_list if isinstance(p, dict) and p.get("agent_id")}
    if len(path_by_agent) != len(path_list):
        errors.append("Academy learning-path agent IDs are missing or duplicated")
    if set(path_by_agent) != set(profiles):
        missing = sorted(set(profiles) - set(path_by_agent))
        extra = sorted(set(path_by_agent) - set(profiles))
        errors.append(f"Academy paths must cover the roster exactly; missing={missing}, extra={extra}")

    for agent_id, path in path_by_agent.items():
        profile = profiles.get(agent_id)
        if profile is None:
            continue
        if path.get("home_department") != profile.get("department"):
            errors.append(f"Academy path department mismatch for {agent_id}")
        curriculum_ids = path.get("curriculum_ids")
        if not isinstance(curriculum_ids, list) or not curriculum_ids:
            errors.append(f"Academy path for {agent_id} has no curriculum")
            continue
        for cid in curriculum_ids:
            course = course_by_id.get(cid)
            if course is None:
                errors.append(f"Academy path for {agent_id} references unknown curriculum {cid}")
            elif course.get("department") != profile.get("department"):
                errors.append(f"Academy path for {agent_id} crosses home department via {cid}")
        for skill in path.get("role_skill_targets", []):
            if skill not in skill_ids:
                errors.append(f"Academy path for {agent_id} references unknown target skill {skill}")
        mentor = path.get("proposed_role_mentor")
        if mentor != "FGT" and mentor not in profiles:
            errors.append(f"Academy path for {agent_id} references unknown mentor {mentor}")
        if path.get("enrollment_state") != "NOT_ENROLLED":
            errors.append(f"Academy path for {agent_id} must remain NOT_ENROLLED before activation approval")
        if path.get("qualification_state") != "NOT_ASSESSED":
            errors.append(f"Academy path for {agent_id} must remain NOT_ASSESSED without evidence")
        if path.get("assignment_state") != "PROFILE_ONLY" or path.get("permissions_changed") is not False:
            errors.append(f"Academy path for {agent_id} cannot assign staff or change permissions")

    division_list = divisions.get("divisions", []) if isinstance(divisions, dict) else []
    division_by_id = {d.get("id"): d for d in division_list if isinstance(d, dict) and d.get("id")}
    if len(division_by_id) != len(division_list):
        errors.append("Institutional division IDs are missing or duplicated")
    for division in division_list:
        for department_id in division.get("department_ids", []) + division.get("shared_service_department_ids", []):
            if department_id not in department_ids:
                errors.append(f"Division {division.get('id')} references unknown department {department_id}")
    commercial = division_by_id.get("wi-business-ventures-revenue")
    if not commercial:
        errors.append("WI Business Ventures & Revenue division is missing")
    elif commercial.get("department_ids") != []:
        errors.append("Business Ventures & Revenue must remain an overlay; do not duplicate department IDs")

    portfolio = {x.get("id"): x for x in divisions.get("portfolio_businesses", []) if isinstance(x, dict)}
    whetzy = portfolio.get("whetzy")
    if not whetzy or whetzy.get("status") != "INDEPENDENT_PORTFOLIO_BUSINESS" or whetzy.get("compartment") != "WHETZY":
        errors.append("Whetzy must remain a separately compartmentalized portfolio business")

    studio_list = staffing.get("studios", []) if isinstance(staffing, dict) else []
    studio_by_id = {s.get("studio_id"): s for s in studio_list if isinstance(s, dict) and s.get("studio_id")}
    if len(studio_by_id) != len(studio_list):
        errors.append("Studio IDs are missing or duplicated")
    expected_studios = {
        "ai-automation-studio", "market-intelligence", "digital-solutions-studio",
        "creative-growth-studio", "business-intelligence-as-a-service",
        "digital-products-micro-saas",
    }
    if set(studio_by_id) != expected_studios:
        errors.append(f"Business Ventures studio set mismatch: expected={sorted(expected_studios)}, actual={sorted(studio_by_id)}")
    if staffing.get("current_assignments") != []:
        errors.append("Current studio assignments must stay empty until Owner ratification")

    mission_list = mission_templates.get("mission_templates", []) if isinstance(mission_templates, dict) else []
    mission_ids = [m.get("mission_template_id") for m in mission_list if isinstance(m, dict)]
    if len(mission_list) != 6 or len(mission_ids) != len(set(mission_ids)):
        errors.append("Business Ventures must define exactly six uniquely identified draft mission templates")
    if set(m.get("studio_id") for m in mission_list if isinstance(m, dict)) != set(studio_by_id):
        errors.append("Commercial mission templates must cover the six studios exactly once")
    for mission in mission_list:
        mid = mission.get("mission_template_id", "<unknown>")
        if mission.get("status") != "DRAFT_PROPOSAL" or mission.get("budget_eur") != 0:
            errors.append(f"Mission template {mid} must remain a zero-budget DRAFT_PROPOSAL")
        controls = mission.get("controls", {})
        for flag in ("customer_contact", "external_publication", "paid_spend",
                     "contract_commitment", "production_deployment"):
            if controls.get(flag) is not False:
                errors.append(f"Mission template {mid} must keep {flag} disabled")
        if controls.get("whetzy_access") != "NONE":
            errors.append(f"Mission template {mid} must not access Whetzy")
    global_mission_controls = mission_templates.get("global_controls", {})
    for flag in ("customer_contact_enabled", "external_publication_enabled", "paid_spend_enabled",
                 "contract_commitment_enabled", "production_deployment_enabled",
                 "whetzy_data_access_enabled", "whetzy_production_write_enabled"):
        if global_mission_controls.get(flag) is not False:
            errors.append(f"Global commercial mission control {flag} must remain disabled")
    if staffing.get("division_lead", {}).get("assigned_agent_id") is not None:
        errors.append("Commercial Director position cannot be silently assigned")
    if staffing.get("staffing_policy", {}).get("default_assigned_agent_ids") != []:
        errors.append("Default staffing policy must not pre-authorize agents")
    for studio_id, studio in studio_by_id.items():
        if studio.get("lead_agent_id") is not None:
            errors.append(f"Studio lead {studio_id} must remain vacant")
        for department_id in studio.get("capability_department_ids", []):
            if department_id not in department_ids:
                errors.append(f"Studio {studio_id} references unknown capability department {department_id}")
        if studio.get("academy_curriculum_id") not in course_by_id:
            errors.append(f"Studio {studio_id} references unknown Academy curriculum")
        for candidate in studio.get("talent_pool_profile_ids", []):
            if candidate not in profiles:
                errors.append(f"Studio {studio_id} references unknown talent-pool profile {candidate}")

    if principals.get("principals") != []:
        errors.append("Runtime principals are non-empty; this candidate has no approved agent-activation tranche")
    if presence.get("assignments") != {}:
        errors.append("Headquarters presence assignments are non-empty before verified runtime activation")
    model_list = models.get("models", []) if isinstance(models, dict) else []
    enabled_models = [m.get("model_id") for m in model_list if m.get("enabled") or m.get("available")]
    if enabled_models:
        errors.append(f"Model catalog has enabled/unverified runtime candidates: {enabled_models}")

    room_ids = {
        room.get("id")
        for floor in office.get("floors", {}).values()
        for room in floor.get("rooms", [])
        if isinstance(room, dict)
    }
    for agent_id, profile in profiles.items():
        room = profile.get("office_room")
        if room and room not in room_ids:
            errors.append(f"Agent {agent_id} references unknown Headquarters room {room}")
        avatar = profile.get("avatar", {})
        if avatar.get("asset_status") == "BRIEF_ONLY_NOT_RENDERED":
            warnings.append(f"Avatar not rendered yet: {agent_id}")

    return {
        "schema_version": "1.0.0",
        "tool": "wi_institutional_roster_audit",
        "mode": "READ_ONLY",
        "summary": {
            "agents": len(profiles),
            "departments": len(department_ids),
            "curricula": len(course_by_id),
            "academy_paths": len(path_by_agent),
            "divisions": len(division_by_id),
            "studios": len(studio_by_id),
            "mission_templates": len(mission_list),
            "talent_pool_references": sum(len(s.get("talent_pool_profile_ids", [])) for s in studio_by_id.values()),
            "runtime_principals": len(principals.get("principals", [])),
            "headquarters_presence_assignments": len(presence.get("assignments", {})),
            "enabled_models": len(enabled_models),
            "avatar_briefs_not_rendered": len(warnings),
            "errors": len(errors),
            "warnings": len(warnings),
        },
        "errors": errors,
        "warnings": warnings,
        "limitations": [
            "This is static configuration integrity, not a runtime or competence assessment.",
            "Talent-pool references are non-binding candidates, not staffed positions or permission grants.",
            "Academy learning paths are not enrollments, certificates or verified skills.",
            "No database state, provider availability, model quality, legal status or customer outcome is verified.",
            "A clean audit does not replace the exact-SHA unit, HTTP, integration or browser E2E suites."
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args()
    report = audit(args.root)
    print(json.dumps(report, ensure_ascii=False, indent=2 if args.pretty else None, sort_keys=True))
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
