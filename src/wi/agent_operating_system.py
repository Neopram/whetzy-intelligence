"""WI-AOS proposal primitives: evidence-aware teams and reproducible context manifests.

These functions are deliberately side-effect free. They do not authenticate a principal,
retrieve/decrypt context, issue an approval, grant authority, dispatch work, call a model,
or execute a tool. Canonical WI policy, runtime, scheduler, and Owner approval remain
the only sources of execution authority.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any

_DATA_CLASS = {"PUBLIC": 0, "INTERNAL": 1, "CONFIDENTIAL": 2, "RESTRICTED": 3}
_RISK = {"R0": 0, "R1": 1, "R2": 2, "R3": 3, "R4": 4}
_HASH = re.compile(r"^[a-f0-9]{64}$")
_SECRET_KEYS = {
    "password", "secret", "api_key", "apikey", "access_token", "refresh_token",
    "private_key", "client_secret", "authorization", "cookie", "seed_phrase",
    "wallet_signature",
}


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _text(value: Any, name: str, limit: int = 256) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{name} must be a non-empty bounded string")
    return value.strip()


def _timestamp(value: Any, name: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"{name} must be an ISO-8601 timestamp") from None
    if parsed.tzinfo is None:
        raise ValueError(f"{name} must include a timezone")
    return parsed.astimezone(timezone.utc)


def _positive_int(value: Any, name: str, maximum: int = 1_000_000) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= maximum:
        raise ValueError(f"{name} must be a positive bounded integer")
    return value


def _reject_secrets(value: Any, path: str = "value") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = str(key).strip().lower().replace("-", "_")
            wrapped = "_" + normalized + "_"
            sensitive = any(
                normalized == secret or normalized.startswith(secret + "_")
                or normalized.endswith("_" + secret) or ("_" + secret + "_") in wrapped
                for secret in _SECRET_KEYS
            )
            if sensitive:
                raise ValueError(f"Secret-bearing field is prohibited: {path}.{key}")
            _reject_secrets(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _reject_secrets(child, f"{path}[{index}]")


def _skill_evidence(
    candidate: dict[str, Any],
    skill_id: str,
    generation: str,
    now: datetime,
    minimum_samples: int,
) -> dict[str, Any] | None:
    rows = candidate.get("skill_evidence")
    if not isinstance(rows, list):
        return None
    for row in rows:
        if not isinstance(row, dict) or row.get("skill_id") != skill_id:
            continue
        if row.get("verification_status") != "VERIFIED":
            continue
        evidence_ref = row.get("evidence_ref")
        rubric = row.get("rubric_version")
        benchmark = row.get("benchmark_version")
        if not all(isinstance(item, str) and item.strip() for item in (evidence_ref, rubric, benchmark)):
            continue
        samples = row.get("sample_size")
        if isinstance(samples, bool) or not isinstance(samples, int) or samples < minimum_samples:
            continue
        lower = row.get("confidence_lower_bound")
        if isinstance(lower, bool) or not isinstance(lower, (int, float)) or not 0 <= lower <= 1:
            continue
        expiry = row.get("valid_until")
        if expiry is not None:
            try:
                if _timestamp(expiry, "valid_until") <= now:
                    continue
            except ValueError:
                continue
        direct = row.get("configuration_generation") == generation
        transfer = (
            row.get("transfer_to_generation") == generation
            and isinstance(row.get("transfer_evidence_ref"), str)
            and bool(row["transfer_evidence_ref"].strip())
        )
        if not (direct or transfer):
            continue
        return {
            "skill_id": skill_id,
            "evidence_ref": evidence_ref,
            "rubric_version": rubric,
            "benchmark_version": benchmark,
            "sample_size": samples,
            "confidence_lower_bound": float(lower),
            "generation_match": "DIRECT" if direct else "TRANSFER_VALIDATED",
            "transfer_evidence_ref": row.get("transfer_evidence_ref") if transfer else None,
        }
    return None


def build_team_proposal(
    *,
    mission_id: str,
    tasks: list[dict[str, Any]],
    candidates: list[dict[str, Any]],
    configuration_generation: str,
    now: str,
    minimum_sample_size: int = 3,
    high_risk_sample_size: int = 10,
    max_team_size: int = 12,
) -> dict[str, Any]:
    """Build a bounded team proposal from trusted, already-authorized projections.

    Candidate task eligibility and reviewer eligibility must be derived by canonical WI
    policy outside this function. The function rechecks evidence, capacity, classification,
    department/compartment labels and independence metadata, but cannot create authority.
    It never returns AUTHORIZED_TEAM.
    """
    mission_id = _text(mission_id, "mission_id")
    if not isinstance(configuration_generation, str) or not _HASH.fullmatch(configuration_generation):
        raise ValueError("configuration_generation must be a SHA-256 fingerprint")
    now_dt = _timestamp(now, "now")
    minimum_sample_size = _positive_int(minimum_sample_size, "minimum_sample_size")
    high_risk_sample_size = _positive_int(high_risk_sample_size, "high_risk_sample_size")
    max_team_size = _positive_int(max_team_size, "max_team_size", 100)
    if not isinstance(tasks, list) or not 1 <= len(tasks) <= 100:
        raise ValueError("tasks must contain between 1 and 100 entries")
    if not isinstance(candidates, list) or len(candidates) > 500:
        raise ValueError("candidates must be a bounded list")

    candidate_by_id: dict[str, dict[str, Any]] = {}
    for candidate in candidates:
        if not isinstance(candidate, dict):
            raise ValueError("Every candidate must be an object")
        agent_id = _text(candidate.get("agent_id"), "candidate.agent_id")
        if agent_id in candidate_by_id:
            raise ValueError("Candidate agent IDs must be unique")
        candidate_by_id[agent_id] = candidate

    parsed: dict[str, dict[str, Any]] = {}
    options: dict[str, list[tuple[float, str, list[dict[str, Any]]]]] = {}
    for task in tasks:
        if not isinstance(task, dict):
            raise ValueError("Every task must be an object")
        task_id = _text(task.get("task_id"), "task.task_id")
        if task_id in parsed:
            raise ValueError("Task IDs must be unique")
        department = _text(task.get("department"), "task.department")
        compartment = _text(task.get("compartment"), "task.compartment")
        risk = _text(task.get("risk_level"), "task.risk_level")
        data_class = _text(task.get("data_class"), "task.data_class")
        if risk not in _RISK:
            raise ValueError("Risk must be R0-R4; R5 is prohibited")
        if data_class not in _DATA_CLASS:
            raise ValueError("Unsupported data classification")
        skills = task.get("required_skills")
        if skills is None:
            skills = [task.get("required_skill")]
        if not isinstance(skills, list) or not 1 <= len(skills) <= 20:
            raise ValueError("Each task requires 1-20 skill identifiers")
        skills = [_text(skill, "required_skill") for skill in skills]
        if len(set(skills)) != len(skills):
            raise ValueError("Required skills must be unique")
        effort = _positive_int(task.get("estimated_effort_units", 1), "estimated_effort_units", 100_000)
        review_required = task.get("review_required", _RISK[risk] >= 3)
        if not isinstance(review_required, bool):
            raise ValueError("review_required must be boolean")
        review_skill = _text(task.get("review_skill", skills[0]), "review_skill")
        author_id = task.get("author_agent_id")
        if author_id is not None:
            author_id = _text(author_id, "author_agent_id")
        author_group = task.get("author_independence_group")
        if author_group is not None:
            author_group = _text(author_group, "author_independence_group")
        parsed[task_id] = {
            "task_id": task_id, "department": department, "compartment": compartment,
            "risk_level": risk, "data_class": data_class, "required_skills": skills,
            "estimated_effort_units": effort, "review_required": review_required,
            "review_skill": review_skill, "author_agent_id": author_id,
            "author_independence_group": author_group,
        }
        floor = high_risk_sample_size if _RISK[risk] >= 3 else minimum_sample_size
        eligible = []
        for agent_id, candidate in candidate_by_id.items():
            if task_id not in candidate.get("policy_eligible_task_ids", []):
                continue
            if candidate.get("runtime_available") is not True:
                continue
            if department not in candidate.get("department_ids", []):
                continue
            if compartment not in candidate.get("compartments", []):
                continue
            if data_class not in candidate.get("data_classes", []):
                continue
            if risk not in candidate.get("risk_levels", []):
                continue
            capacity = candidate.get("capacity_units")
            load = candidate.get("current_load_units", 0)
            if (isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 1
                    or isinstance(load, bool) or not isinstance(load, int) or load < 0
                    or load + effort > capacity):
                continue
            proof = [_skill_evidence(candidate, skill, configuration_generation, now_dt, floor)
                     for skill in skills]
            if any(item is None for item in proof):
                continue
            quality = min(item["confidence_lower_bound"] for item in proof if item is not None)
            remaining = 1.0 - (load + effort) / capacity
            eligible.append((0.85 * quality + 0.15 * remaining, agent_id, proof))
        options[task_id] = eligible

    order = sorted(parsed, key=lambda task_id: (
        len(options[task_id]), -_RISK[parsed[task_id]["risk_level"]],
        -len(parsed[task_id]["required_skills"]), task_id,
    ))
    load = {agent_id: candidate.get("current_load_units", 0)
            for agent_id, candidate in candidate_by_id.items()}
    assignments: dict[str, dict[str, Any]] = {}
    team: set[str] = set()
    for task_id in order:
        task = parsed[task_id]
        viable = []
        for score, agent_id, proof in options[task_id]:
            if agent_id not in team and len(team) >= max_team_size:
                continue
            capacity = candidate_by_id[agent_id]["capacity_units"]
            projected = (load[agent_id] + task["estimated_effort_units"]) / capacity
            if projected > 1.0:
                continue
            group = candidate_by_id[agent_id].get("independence_group")
            correlated = group and any(
                candidate_by_id[member].get("independence_group") == group for member in team
            )
            viable.append((score - 0.10 * projected - (0.03 if correlated else 0.0),
                           projected, agent_id, proof))
        if not viable:
            continue
        score, _, agent_id, proof = sorted(viable, key=lambda item: (-item[0], item[1], item[2]))[0]
        load[agent_id] += task["estimated_effort_units"]
        team.add(agent_id)
        assignments[task_id] = {
            "agent_id": agent_id, "role": "SPECIALIST",
            "required_skills": task["required_skills"], "evidence": proof,
            "selection_score": round(score, 6), "permissions_granted": False,
        }

    reviews: dict[str, dict[str, Any]] = {}
    unresolved_reviews = []
    for task_id in order:
        task = parsed[task_id]
        if not task["review_required"] or task_id not in assignments:
            continue
        author_id = assignments[task_id]["agent_id"]
        author = candidate_by_id[author_id]
        author_group = author.get("independence_group")
        declared_author_group = task["author_independence_group"]
        if (not isinstance(author_group, str) or not author_group.strip()
                or (declared_author_group is not None and declared_author_group != author_group)):
            unresolved_reviews.append(task_id)
            continue
        floor = high_risk_sample_size if _RISK[task["risk_level"]] >= 3 else minimum_sample_size
        reviewers = []
        for reviewer_id, candidate in candidate_by_id.items():
            group = candidate.get("independence_group")
            if (reviewer_id == author_id or reviewer_id == task["author_agent_id"]
                    or not isinstance(group, str) or not group.strip() or group == author_group):
                continue
            if task_id not in candidate.get("review_eligible_task_ids", []):
                continue
            if candidate.get("runtime_available") is not True:
                continue
            if task["department"] not in candidate.get("department_ids", []):
                continue
            if task["compartment"] not in candidate.get("compartments", []):
                continue
            if task["data_class"] not in candidate.get("data_classes", []):
                continue
            if task["risk_level"] not in candidate.get("risk_levels", []):
                continue
            capacity = candidate.get("capacity_units")
            current_load = load.get(reviewer_id, candidate.get("current_load_units", 0))
            if (isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 1
                    or isinstance(current_load, bool) or not isinstance(current_load, int) or current_load < 0
                    or capacity < current_load + 1):
                continue
            evidence = _skill_evidence(candidate, task["review_skill"], configuration_generation, now_dt, floor)
            if evidence is None or (reviewer_id not in team and len(team) >= max_team_size):
                continue
            confidence = evidence["confidence_lower_bound"]
            remaining = 1.0 - (load.get(reviewer_id, 0) + 1) / capacity
            reviewers.append((0.85 * confidence + 0.15 * remaining, reviewer_id, evidence))
        if not reviewers:
            unresolved_reviews.append(task_id)
            continue
        score, reviewer_id, evidence = sorted(reviewers, key=lambda item: (-item[0], item[1]))[0]
        load[reviewer_id] = load.get(reviewer_id, 0) + 1
        team.add(reviewer_id)
        reviews[task_id] = {
            "agent_id": reviewer_id, "role": "INDEPENDENT_REVIEWER",
            "evidence": evidence, "independence_group": candidate_by_id[reviewer_id]["independence_group"],
            "independent_of": author_group, "selection_score": round(score, 6),
            "permissions_granted": False,
        }

    uncovered = sorted(set(parsed) - set(assignments))
    if not assignments:
        status = "NO_ELIGIBLE_AGENT"
    elif uncovered or unresolved_reviews:
        status = "PARTIAL_COVERAGE"
    else:
        status = "PROPOSED_TEAM"
    result = {
        "schema_version": "1.0.0", "mission_id": mission_id,
        "configuration_generation": configuration_generation, "status": status,
        "execution_order": [task_id for task_id in order if task_id in assignments],
        "assignments": assignments, "independent_review_assignments": reviews,
        "uncovered_task_ids": uncovered,
        "unresolved_review_task_ids": sorted(unresolved_reviews),
        "team_members": sorted(team), "team_size": len(team),
        "resource_estimate": {
            "estimated_effort_units": sum(parsed[key]["estimated_effort_units"] for key in assignments),
            "estimated_review_units": len(reviews),
            "load_after_assignment": {agent_id: load[agent_id] for agent_id in sorted(team)},
        },
        "policy_decision": "NOT_EVALUATED_HERE", "owner_approval": "NOT_REQUESTED",
        "authorization_effect": "NONE",
    }
    result["assignment_digest"] = _digest(result)
    return result


def select_context_references(
    *,
    candidates: list[dict[str, Any]],
    max_data_class: str,
    token_budget: int,
    max_references: int = 40,
    relevance_floor: float = 0.05,
) -> dict[str, Any]:
    """Select a bounded, deterministic subset from an ACL-filtered candidate set.

    The caller must retrieve candidate metadata through ContextRegistry and supply
    policy-derived allowed/fresh booleans. This helper never fetches content and
    cannot turn a denied or stale item into an eligible reference. ACL and policy
    must still be rechecked by Runtime immediately before retrieval/use.
    """
    if max_data_class not in _DATA_CLASS:
        raise ValueError("Unsupported maximum data classification")
    token_budget = _positive_int(token_budget, "token_budget", 1_000_000)
    max_references = _positive_int(max_references, "max_references", 200)
    if isinstance(relevance_floor, bool) or not isinstance(relevance_floor, (int, float)) or not 0 <= relevance_floor <= 1:
        raise ValueError("relevance_floor must be between zero and one")
    if not isinstance(candidates, list) or len(candidates) > 1000:
        raise ValueError("candidates must be a bounded list")

    eligible = []
    excluded = []
    seen = set()
    for item in candidates:
        if not isinstance(item, dict):
            raise ValueError("Every context candidate must be an object")
        ref = _text(item.get("ref"), "candidate.ref")
        if ref in seen:
            raise ValueError("Context candidate references must be unique")
        seen.add(ref)
        if item.get("allowed") is not True:
            excluded.append({"ref": ref, "reason": "ACL_OR_POLICY_DENIED"})
            continue
        if item.get("fresh") is not True:
            excluded.append({"ref": ref, "reason": "STALE_OR_EXPIRED"})
            continue
        data_class = item.get("data_class")
        if data_class not in _DATA_CLASS or _DATA_CLASS[data_class] > _DATA_CLASS[max_data_class]:
            excluded.append({"ref": ref, "reason": "DATA_CLASS_EXCEEDS_CEILING"})
            continue
        score = item.get("relevance_score")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 1:
            raise ValueError("relevance_score must be between zero and one")
        if score < relevance_floor:
            excluded.append({"ref": ref, "reason": "BELOW_RELEVANCE_FLOOR"})
            continue
        tokens = _positive_int(item.get("estimated_tokens"), "estimated_tokens", 1_000_000)
        digest = item.get("sha256")
        if not isinstance(digest, str) or not _HASH.fullmatch(digest):
            raise ValueError("Eligible context candidates require a SHA-256 digest")
        kind = _text(item.get("kind"), "kind", 32)
        version = _text(item.get("version"), "version", 128)
        trust = _text(item.get("trust_status"), "trust_status", 48)
        if kind not in {"KNOWLEDGE", "MEMORY", "DECISION", "ARTIFACT", "RESEARCH"}:
            raise ValueError("Unsupported context reference kind")
        if trust not in {"UNTRUSTED_EVIDENCE", "VERIFIED_SOURCE", "OWNER_DECISION", "ASSESSED_MEMORY"}:
            raise ValueError("Unsupported context trust status")
        eligible.append({
            "ref": ref, "sha256": digest, "kind": kind, "version": version,
            "trust_status": trust, "data_class": data_class,
            "estimated_tokens": tokens, "relevance_score": float(score),
        })

    eligible.sort(key=lambda item: (-item["relevance_score"], item["ref"]))
    selected = []
    used_tokens = 0
    for item in eligible:
        if len(selected) >= max_references:
            excluded.append({"ref": item["ref"], "reason": "REFERENCE_LIMIT"})
        elif used_tokens + item["estimated_tokens"] > token_budget:
            excluded.append({"ref": item["ref"], "reason": "TOKEN_BUDGET"})
        else:
            selected.append({key: value for key, value in item.items() if key != "relevance_score"})
            used_tokens += item["estimated_tokens"]

    result = {
        "selected_references": selected,
        "excluded_references": sorted(excluded, key=lambda item: (item["reason"], item["ref"])),
        "token_budget": token_budget,
        "estimated_tokens": used_tokens,
        "selection_policy": "TRUSTED_ACL_AND_FRESHNESS_PREFILTER_REQUIRED",
        "authorization_effect": "NONE",
    }
    result["selection_digest"] = _digest(result)
    return result


def build_context_manifest(
    *,
    mission_id: str,
    task_id: str,
    agent_id: str,
    identity_version: str,
    configuration_generation: str,
    composer_version: str,
    model_configuration: dict[str, Any],
    references: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    policy_constraints: list[str],
    data_classification: str,
    max_data_class: str,
    token_budget: int,
    estimated_tokens: int,
    created_at: str,
) -> dict[str, Any]:
    """Hash a manifest of authorized references; this does not authorize or fetch them."""
    for name, value in (
        ("mission_id", mission_id), ("task_id", task_id), ("agent_id", agent_id),
        ("identity_version", identity_version), ("composer_version", composer_version),
    ):
        _text(value, name)
    if not isinstance(configuration_generation, str) or not _HASH.fullmatch(configuration_generation):
        raise ValueError("configuration_generation must be a SHA-256 fingerprint")
    _timestamp(created_at, "created_at")
    if data_classification not in _DATA_CLASS or max_data_class not in _DATA_CLASS:
        raise ValueError("Unsupported data classification")
    if _DATA_CLASS[data_classification] > _DATA_CLASS[max_data_class]:
        raise ValueError("Manifest classification exceeds authorized data ceiling")
    token_budget = _positive_int(token_budget, "token_budget", 1_000_000)
    if isinstance(estimated_tokens, bool) or not isinstance(estimated_tokens, int) or not 0 <= estimated_tokens <= token_budget:
        raise ValueError("estimated_tokens must be within token_budget")
    if not isinstance(model_configuration, dict):
        raise ValueError("model_configuration must be an object")
    _reject_secrets(model_configuration, "model_configuration")
    if not isinstance(references, list) or len(references) > 200:
        raise ValueError("references must be a bounded list")
    if not isinstance(tools, list) or len(tools) > 100:
        raise ValueError("tools must be a bounded list")
    if not isinstance(policy_constraints, list) or len(policy_constraints) > 100:
        raise ValueError("policy_constraints must be a bounded list")

    normalized_refs = []
    seen_refs = set()
    for item in references:
        if not isinstance(item, dict):
            raise ValueError("Each reference must be an object")
        ref = _text(item.get("ref"), "reference.ref")
        digest = item.get("sha256")
        if not isinstance(digest, str) or not _HASH.fullmatch(digest):
            raise ValueError("Each reference requires a SHA-256 digest")
        source_digest=item.get("source_sha256")
        acl_digest=item.get("acl_policy_hash")
        if source_digest is not None and (not isinstance(source_digest,str) or not _HASH.fullmatch(source_digest)):
            raise ValueError("Optional source_sha256 must be a SHA-256 digest")
        if acl_digest is not None and (not isinstance(acl_digest,str) or not _HASH.fullmatch(acl_digest)):
            raise ValueError("Optional acl_policy_hash must be a SHA-256 digest")
        kind = _text(item.get("kind"), "reference.kind", 32)
        version = _text(item.get("version"), "reference.version", 128)
        trust = _text(item.get("trust_status"), "reference.trust_status", 48)
        data_class = item.get("data_class")
        if ref in seen_refs:
            raise ValueError("Reference IDs must be unique")
        seen_refs.add(ref)
        if kind not in {"KNOWLEDGE", "MEMORY", "DECISION", "ARTIFACT", "RESEARCH"}:
            raise ValueError("Unsupported reference kind")
        if trust not in {"UNTRUSTED_EVIDENCE", "VERIFIED_SOURCE", "OWNER_DECISION", "ASSESSED_MEMORY"}:
            raise ValueError("Unsupported trust status")
        if data_class not in _DATA_CLASS or _DATA_CLASS[data_class] > _DATA_CLASS[max_data_class]:
            raise ValueError("Reference exceeds authorized data ceiling")
        normalized_item={
            "ref": ref, "sha256": digest, "kind": kind, "version": version,
            "trust_status": trust, "data_class": data_class,
        }
        if source_digest is not None:
            normalized_item["source_sha256"]=source_digest
        if acl_digest is not None:
            normalized_item["acl_policy_hash"]=acl_digest
        normalized_refs.append(normalized_item)

    normalized_tools = []
    seen_tools = set()
    for item in tools:
        if not isinstance(item, dict):
            raise ValueError("Each tool manifest item must be an object")
        name = _text(item.get("name"), "tool.name")
        if name in seen_tools:
            raise ValueError("Tool names must be unique")
        seen_tools.add(name)
        schema_hash = item.get("schema_hash")
        description_hash = item.get("description_hash")
        if not isinstance(schema_hash, str) or not _HASH.fullmatch(schema_hash):
            raise ValueError("Tool schema requires a SHA-256 digest")
        if not isinstance(description_hash, str) or not _HASH.fullmatch(description_hash):
            raise ValueError("Tool description requires a SHA-256 digest")
        normalized_tools.append({
            "name": name, "schema_hash": schema_hash, "description_hash": description_hash,
        })
    constraints = [_text(item, "policy_constraint", 128) for item in policy_constraints]
    if len(set(constraints)) != len(constraints):
        raise ValueError("Policy constraint identifiers must be unique")

    manifest = {
        "schema_version": "1.0.0", "mission_id": mission_id, "task_id": task_id,
        "agent_id": agent_id, "identity_version": identity_version,
        "configuration_generation": configuration_generation, "composer_version": composer_version,
        "model_configuration": model_configuration, "references": normalized_refs,
        "tools": normalized_tools, "policy_constraints": constraints,
        "data_classification": data_classification, "max_data_class": max_data_class,
        "token_budget": token_budget, "estimated_tokens": estimated_tokens,
        "created_at": created_at, "authorization_effect": "NONE",
    }
    manifest["manifest_hash"] = _digest(manifest)
    return manifest


def verify_context_manifest(manifest: dict[str, Any]) -> bool:
    """Verify that a manifest is intact and explicitly grants no authority."""
    if not isinstance(manifest, dict) or manifest.get("authorization_effect") != "NONE":
        return False
    digest = manifest.get("manifest_hash")
    if not isinstance(digest, str) or not _HASH.fullmatch(digest):
        return False
    payload = {key: value for key, value in manifest.items() if key != "manifest_hash"}
    try:
        return _digest(payload) == digest
    except (TypeError, ValueError):
        return False


def build_mission_contract(
    *,
    mission_id: str,
    founder_request_id: str,
    founder_request_sha256: str,
    title: str,
    objective: str,
    department: str,
    compartment: str,
    scope_in: list[str],
    scope_out: list[str],
    deliverables: list[dict[str, Any]],
    acceptance_tests: list[str],
    data_classification: str,
    risk_level: str,
    autonomy_tier: str,
    allowed_tools: list[str],
    prohibited_actions: list[str],
    resource_limits: dict[str, Any],
    created_at: str,
    deadline: str | None = None,
    assumptions: list[str] | None = None,
    open_questions: list[str] | None = None,
    reserved_actions: list[str] | None = None,
    work_packages: list[str] | None = None,
) -> dict[str, Any]:
    """Build a deterministic, side-effect-free, non-authorizing Founder MissionContract.

    This validates a proposed interpretation; it does not authenticate FGT, parse
    natural language, query policy, create a mission, approve spend, dispatch tasks,
    grant tool access or call a model. MissionPlanDispatcher remains the only
    dispatch authority.
    """
    for name, value in (
        ("mission_id", mission_id), ("founder_request_id", founder_request_id),
        ("title", title), ("objective", objective), ("department", department),
        ("compartment", compartment),
    ):
        _text(value, name, 2048 if name == "objective" else 256)
    if not isinstance(founder_request_sha256, str) or not _HASH.fullmatch(founder_request_sha256):
        raise ValueError("founder_request_sha256 must be a SHA-256 digest")
    if not isinstance(data_classification,str) or data_classification not in _DATA_CLASS:
        raise ValueError("Unsupported data classification")
    if not isinstance(risk_level,str) or risk_level not in _RISK:
        raise ValueError("Unsupported risk level")
    if not isinstance(autonomy_tier,str) or autonomy_tier not in {"T0", "T1", "T2", "T3", "T4"}:
        raise ValueError("Unsupported autonomy tier")
    created = _timestamp(created_at, "created_at")
    normalized_created = created.isoformat().replace("+00:00", "Z")
    normalized_deadline = None
    if deadline is not None:
        due = _timestamp(deadline, "deadline")
        if due <= created:
            raise ValueError("deadline must be later than created_at")
        normalized_deadline = due.isoformat().replace("+00:00", "Z")

    def text_list(value: Any, name: str, *, minimum: int = 0,
                  maximum: int = 50, item_limit: int = 512) -> list[str]:
        if not isinstance(value, list) or not minimum <= len(value) <= maximum:
            raise ValueError(f"{name} must contain between {minimum} and {maximum} items")
        values = [_text(item, f"{name}[{index}]", item_limit) for index, item in enumerate(value)]
        if len(set(values)) != len(values):
            raise ValueError(f"{name} entries must be unique")
        return values

    normalized_scope_in = text_list(scope_in, "scope_in", minimum=1)
    normalized_scope_out = text_list(scope_out, "scope_out", minimum=1)
    if set(normalized_scope_in) & set(normalized_scope_out):
        raise ValueError("scope_in and scope_out must not contain the same item")
    normalized_acceptance = text_list(acceptance_tests, "acceptance_tests", minimum=1)
    normalized_tools = text_list(allowed_tools, "allowed_tools", maximum=100, item_limit=128)
    if "*" in normalized_tools or "ALL" in {item.upper() for item in normalized_tools}:
        raise ValueError("Wildcard tool grants are prohibited in MissionContract v1")
    normalized_prohibitions = text_list(prohibited_actions, "prohibited_actions")
    normalized_assumptions = text_list(assumptions if assumptions is not None else [], "assumptions")
    normalized_questions = text_list(open_questions if open_questions is not None else [], "open_questions")
    normalized_reserved = text_list(reserved_actions if reserved_actions is not None else [], "reserved_actions")
    normalized_work_packages = text_list(work_packages if work_packages is not None else [], "work_packages", maximum=100)

    if not isinstance(deliverables, list) or not 1 <= len(deliverables) <= 50:
        raise ValueError("deliverables must contain between 1 and 50 items")
    _reject_secrets(deliverables, "deliverables")
    normalized_deliverables = []
    seen_deliverables = set()
    for index, item in enumerate(deliverables):
        if not isinstance(item, dict):
            raise ValueError("Each deliverable must be an object")
        if set(item) - {"deliverable_id", "artifact_type", "description", "acceptance_criteria"}:
            raise ValueError("Deliverable contains unsupported fields")
        deliverable_id = _text(item.get("deliverable_id"), f"deliverables[{index}].deliverable_id", 128)
        if deliverable_id in seen_deliverables:
            raise ValueError("Deliverable identifiers must be unique")
        seen_deliverables.add(deliverable_id)
        artifact_type = _text(item.get("artifact_type", "document"), f"deliverables[{index}].artifact_type", 64)
        description = _text(item.get("description"), f"deliverables[{index}].description", 1024)
        criteria = text_list(item.get("acceptance_criteria"), f"deliverables[{index}].acceptance_criteria",
                             minimum=1, maximum=30)
        normalized_deliverables.append({
            "deliverable_id": deliverable_id, "artifact_type": artifact_type,
            "description": description, "acceptance_criteria": criteria,
        })

    if not isinstance(resource_limits, dict):
        raise ValueError("resource_limits must be an object")
    _reject_secrets(resource_limits, "resource_limits")
    resource_defaults = {
        "max_parallel_tasks": 1,
        "max_model_calls": 0,
        "max_wall_clock_seconds": 600,
        "max_context_tokens": 4096,
        "max_artifact_bytes": 5 * 1024 * 1024,
        "max_eur_spend": 0.0,
    }
    allowed_resource_fields = set(resource_defaults)
    if set(resource_limits) - allowed_resource_fields:
        raise ValueError("resource_limits contains unsupported fields")
    limits = dict(resource_defaults)
    limits.update(resource_limits)
    integer_bounds = {
        "max_parallel_tasks": 32, "max_model_calls": 1000,
        "max_wall_clock_seconds": 86400, "max_context_tokens": 1_000_000,
        "max_artifact_bytes": 100 * 1024 * 1024,
    }
    for key, maximum in integer_bounds.items():
        value = limits[key]
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= maximum:
            raise ValueError(f"{key} must be an integer from zero to {maximum}")
        if key in {"max_parallel_tasks", "max_wall_clock_seconds", "max_artifact_bytes"} and value < 1:
            raise ValueError(f"{key} must be at least one")
    spend = limits["max_eur_spend"]
    if isinstance(spend, bool) or not isinstance(spend, (int, float)) or not 0 <= spend <= 10000:
        raise ValueError("max_eur_spend must be a non-negative EUR amount no greater than 10000")
    # Preserve sub-cent positive values; rounding must never turn a spend request into EUR 0.
    limits["max_eur_spend"] = float(spend)

    invariant_prohibitions = [
        "T4_EXTERNAL_OR_IRREVERSIBLE_ACTIONS_REQUIRE_EXPLICIT_FGT_APPROVAL",
        "NO_LIVE_FINANCIAL_EXECUTION_CUSTODY_SIGNING_OR_FUND_MOVEMENT",
        "NO_OWNER_POLICY_OR_PERMISSION_MUTATION_BY_JARVIS_OR_AGENTS",
        "NO_WHETZY_PRODUCTION_CUSTOMER_OR_SECRET_WRITES_WITHOUT_SEPARATE_GRANT",
        "NO_PAID_RESOURCE_PROVISIONING_WITHOUT_EXACT_COST_APPROVAL",
        "NO_PUBLICATION_CUSTOMER_CONTACT_OR_EXTERNAL_COMMUNICATION_WITHOUT_EXPLICIT_GRANT",
    ]
    all_prohibitions = sorted(set(normalized_prohibitions + invariant_prohibitions))
    hold_reasons = []
    if normalized_questions:
        hold_reasons.append("OPEN_QUESTIONS")
    if normalized_reserved:
        hold_reasons.append("RESERVED_ACTIONS_REQUESTED")
    if autonomy_tier == "T4":
        hold_reasons.append("T4_REQUIRES_EXPLICIT_FGT_DECISION")
    if limits["max_eur_spend"] > 0:
        hold_reasons.append("NON_ZERO_EUR_BUDGET_REQUIRES_SEPARATE_OWNER_APPROVAL")

    contract = {
        "schema_version": "1.0.0",
        "mission_id": mission_id.strip(),
        "founder_request": {
            "request_id": founder_request_id.strip(),
            "request_sha256": founder_request_sha256,
            "channel": "FOUNDER_DIRECT_LINE",
            "requester": "FGT",
            "source_verified": False,
            "source_verification": "UNVERIFIED_BY_PURE_BUILDER",
        },
        "title": title.strip(), "objective": objective.strip(),
        "department": department.strip(), "compartment": compartment.strip(),
        "scope_in": normalized_scope_in, "scope_out": normalized_scope_out,
        "deliverables": normalized_deliverables, "acceptance_tests": normalized_acceptance,
        "data_classification": data_classification, "risk_level": risk_level,
        "proposed_autonomy_tier": autonomy_tier,
        "allowed_tools": sorted(normalized_tools),
        "prohibited_actions": all_prohibitions,
        "resource_limits": limits, "deadline": normalized_deadline,
        "assumptions": normalized_assumptions, "open_questions": normalized_questions,
        "reserved_actions": normalized_reserved, "work_packages": normalized_work_packages,
        "approval_requirements": [
            "FOUNDER_OWNER_APPROVAL", "POLICY_ENGINE_RECHECK",
            "EVIDENCE_BOUND_TEAM_SELECTION", "INDEPENDENT_REVIEW",
        ],
        "hold_reasons": sorted(hold_reasons),
        "status": "HOLD_FOR_CLARIFICATION" if hold_reasons else "READY_FOR_OWNER_REVIEW",
        "owner_approval_required": True, "dispatch_permitted": False,
        "authorization_effect": "NONE", "created_at": normalized_created,
    }
    contract["contract_digest"] = _digest(contract)
    return contract
