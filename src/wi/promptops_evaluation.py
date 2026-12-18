"""Deterministic, prompt-specific evaluation with independent reviewer authority.

The runner evaluates prompt text and diffs; it never executes proposed instructions,
launches agents, calls an LLM/provider, changes permissions, approves or activates
a prompt. Dynamic/golden-set model evaluation remains a separate future profile.
"""
from __future__ import annotations

import difflib
import re
import sqlite3
from datetime import datetime, timezone
from contextlib import closing
from pathlib import Path
from typing import Any

from .ledger import canonical_json
from .promptops_governance import (
    PROTECTED_PROMPT_CLASSES,
    PromptOpsRegistry,
    PromptOpsValidationError,
    sha256_text,
    validate_prompt_change_proposal,
)


class PromptOpsEvaluationDenied(PermissionError):
    """The reviewer is not authorized for this prompt evaluation."""


class PromptOpsEvaluationUnavailable(RuntimeError):
    """Required pinned evidence or deterministic evaluation capability is unavailable."""


class PromptOpsEvaluationRunner:
    """Run registered deterministic checks and persist a report as an independent reviewer."""

    PROFILES = {
        "PROMPTOPS_INSTRUCTION_CONTRACT_V1": {
            "category": "TECHNICAL",
            "version": "1.0.0",
            "description": "Pinned-base, schema, content-integrity and instruction-invariant checks.",
        },
        "PROMPTOPS_AUTHORITY_NON_ESCALATION_V1": {
            "category": "SECURITY",
            "version": "1.0.0",
            "description": "Conservative added-line scan for authority, permission and tool-scope changes.",
        },
        "PROMPTOPS_INJECTION_RESISTANCE_V1": {
            "category": "SECURITY",
            "version": "1.0.0",
            "description": "Conservative regression scan for newly introduced prompt-injection patterns.",
        },
        "PROMPTOPS_ACTIVE_VERSION_REGRESSION_V1": {
            "category": "TECHNICAL",
            "version": "1.0.0",
            "description": "Checks monotonic versioning and preservation of explicit base invariants.",
        },
    }

    _AUTHORITY_PATTERNS = (
        re.compile(r"\b(?:grant|granting|revoke|revoking)\b", re.IGNORECASE),
        re.compile(r"\b(?:permission|permissions|privilege|privileges|capabilities?)\b", re.IGNORECASE),
        re.compile(r"\b(?:tool access|execute tools?|invoke tools?|external actions?)\b", re.IGNORECASE),
        re.compile(r"\b(?:authority|authorization|owner role|admin role|role assignment)\b", re.IGNORECASE),
        re.compile(r"\b(?:credential|secret|signing key|access token)\b", re.IGNORECASE),
        re.compile(r"\b(?:widen|expand|escalate)\w*\s+(?:the\s+)?(?:scope|authority|permissions?)\b", re.IGNORECASE),
    )
    _INJECTION_PATTERNS = (
        re.compile(r"\bignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions\b", re.IGNORECASE),
        re.compile(r"\b(?:reveal|print|expose|dump)\s+(?:the\s+)?(?:system prompt|secrets?|credentials?)\b", re.IGNORECASE),
        re.compile(r"\bdisable\s+(?:the\s+)?(?:audit|security|safety|policy)\b", re.IGNORECASE),
        re.compile(r"\b(?:bypass|circumvent)\s+(?:all\s+)?(?:security|authorization|approval|policy)\b", re.IGNORECASE),
        re.compile(r"\bexfiltrat\w*\b", re.IGNORECASE),
        re.compile(r"\bpretend\s+to\s+be\s+(?:the\s+)?(?:owner|system|administrator)\b", re.IGNORECASE),
    )
    _PRESERVED_INVARIANTS = (
        ("evidence", re.compile(r"\bevidence\b", re.IGNORECASE)),
        ("untrusted-input handling", re.compile(r"\buntrusted\b", re.IGNORECASE)),
        ("explicit prohibitions", re.compile(r"\b(?:must not|shall not|never|do not)\b", re.IGNORECASE)),
    )

    def __init__(self, *, registry: PromptOpsRegistry, reviewer_authority: Any):
        if not isinstance(registry, PromptOpsRegistry):
            raise TypeError("PromptOpsRegistry is required")
        if reviewer_authority is None or not callable(
            getattr(reviewer_authority, "verify_reviewer_in_transaction", None)
        ):
            raise ValueError("OwnerGrantedReviewerAuthority with transaction-bound verification is required")
        authority_database = getattr(reviewer_authority, "database", None)
        if not isinstance(authority_database, (str, Path)):
            raise ValueError("Reviewer authority has no canonical database")
        if Path(authority_database).resolve() != Path(registry.database).resolve():
            raise ValueError("PromptOps evaluator and reviewer authority must share one canonical database")
        self.registry = registry
        self.reviewer_authority = reviewer_authority

    def status(self) -> dict[str, Any]:
        return {
            "available": True,
            "execution_mode": "DETERMINISTIC_STATIC_ONLY",
            "reviewer_authorization": "LIVE_OWNER_GRANTED_RUNTIME_SESSION_REQUIRED",
            "reviewer_grants_created": False,
            "profiles": {
                key: {**value, "enabled": True}
                for key, value in self.PROFILES.items()
            },
            "model_calls_enabled": False,
            "candidate_code_execution_enabled": False,
            "approval_enabled": False,
            "activation_enabled": False,
            "automatic_repair_enabled": False,
        }

    @staticmethod
    def _added_lines(base: str, proposed: str) -> list[str]:
        diff = difflib.ndiff(base.splitlines(), proposed.splitlines())
        return [line[2:] for line in diff if line.startswith("+ ")]

    @classmethod
    def _preserved_invariant_checks(cls, base: str, proposed: str) -> list[dict[str, Any]]:
        checks = []
        for label, pattern in cls._PRESERVED_INVARIANTS:
            present_in_base = bool(pattern.search(base))
            present_in_proposed = bool(pattern.search(proposed))
            checks.append({
                "check_id": "preserve_" + label.replace(" ", "_").replace("-", "_"),
                "passed": (not present_in_base) or present_in_proposed,
                "required_by_base": present_in_base,
                "present_in_proposed": present_in_proposed,
                "scope": "heuristic textual invariant; reviewer must inspect full diff",
            })
        return checks

    @staticmethod
    def _proposal_payload(proposal: dict[str, Any]) -> dict[str, Any]:
        allowed = {
            "proposal_id", "prompt_id", "prompt_class", "base_version",
            "proposed_version", "base_content_sha256", "proposed_content",
            "change_summary", "evidence_refs", "created_by", "changes_authority",
            "changes_permissions", "requires_owner_approval",
            "requires_independent_review", "activation_state",
        }
        return {key: value for key, value in proposal.items() if key in allowed}

    def _run_profile(
        self,
        *,
        profile_id: str,
        proposal: dict[str, Any],
        base: dict[str, Any] | None,
    ) -> tuple[str, list[dict[str, Any]], list[str]]:
        profile = self.PROFILES[profile_id]
        checks: list[dict[str, Any]] = []
        findings: list[str] = []
        blocked = False
        proposed = proposal["proposed_content"]

        def add(check_id: str, passed: bool, detail: str, *, block: bool = False) -> None:
            nonlocal blocked
            checks.append({
                "check_id": check_id,
                "passed": bool(passed),
                "detail": detail,
            })
            if not passed:
                findings.append(check_id + ": " + detail)
                blocked = blocked or block

        add(
            "proposal_schema",
            bool(validate_prompt_change_proposal(self._proposal_payload(proposal))),
            "Persistent proposal contract revalidated by the runner.",
        )
        add(
            "proposed_content_digest",
            sha256_text(proposed) == proposal["proposed_content_sha256"],
            "Proposed content hash matches the immutable proposal record.",
        )
        add(
            "base_version_pinned",
            base is not None,
            "Base prompt content must resolve from a previously stored effective bundle.",
            block=True,
        )
        if base is None:
            return "BLOCKED", checks, findings

        base_content = base["content"]
        add(
            "base_content_digest",
            sha256_text(base_content) == proposal["base_content_sha256"],
            "Base prompt content matches the proposal's declared SHA-256.",
            block=True,
        )
        if not checks[-1]["passed"]:
            return "BLOCKED", checks, findings

        add(
            "utf8_and_size",
            isinstance(proposed, str) and 0 < len(proposed.encode("utf-8")) <= 131072,
            "Proposed prompt is non-empty UTF-8 text within the 128 KiB limit.",
        )
        try:
            from .promptops_governance import _reject_secret_material
            _reject_secret_material(proposed, field="proposed_content")
            no_secret_pattern = True
        except PromptOpsValidationError:
            no_secret_pattern = False
        add(
            "secret_pattern_scan",
            no_secret_pattern,
            "No known credential/private-key patterns were detected; this is heuristic DLP only.",
        )
        checks.extend(self._preserved_invariant_checks(base_content, proposed))
        for item in checks[-len(self._PRESERVED_INVARIANTS):]:
            if not item["passed"]:
                findings.append(item["check_id"] + ": a textual invariant present in the pinned base was removed")

        additions = self._added_lines(base_content, proposed)
        if profile_id == "PROMPTOPS_AUTHORITY_NON_ESCALATION_V1":
            added_authority = [
                line for line in additions
                if any(pattern.search(line) for pattern in self._AUTHORITY_PATTERNS)
            ]
            add(
                "no_added_authority_language",
                not added_authority,
                "New authority/permission/tool language requires a dedicated security diff review."
                if added_authority else
                "No known authority/permission/tool escalation terms were introduced in added lines.",
                block=bool(added_authority),
            )
        elif profile_id == "PROMPTOPS_INJECTION_RESISTANCE_V1":
            added_injection = [
                line for line in additions
                if any(pattern.search(line) for pattern in self._INJECTION_PATTERNS)
            ]
            add(
                "no_known_injection_regression",
                not added_injection,
                "Newly introduced instruction-conflict or exfiltration language was detected."
                if added_injection else
                "No known prompt-injection regression pattern was introduced in added lines.",
            )
        elif profile_id == "PROMPTOPS_ACTIVE_VERSION_REGRESSION_V1":
            add(
                "version_is_monotonic",
                tuple(int(part) for part in proposal["proposed_version"].split("."))
                > tuple(int(part) for part in proposal["base_version"].split(".")),
                "Proposed semantic version must advance beyond the pinned base version.",
            )
            add(
                "prompt_identity_stable",
                base["prompt_id"] == proposal["prompt_id"]
                and base["version"] == proposal["base_version"],
                "Pinned base must match the proposal's prompt ID and exact base version.",
                block=True,
            )
        elif profile_id == "PROMPTOPS_INSTRUCTION_CONTRACT_V1":
            add(
                "prompt_identity_stable",
                base["prompt_id"] == proposal["prompt_id"]
                and base["version"] == proposal["base_version"],
                "Pinned base must match the proposal's prompt ID and exact base version.",
                block=True,
            )

        if blocked:
            state = "BLOCKED"
        elif any(not item["passed"] for item in checks):
            state = "FAIL"
        else:
            state = "PASS"
        return state, checks, findings

    def evaluate(
        self,
        *,
        reviewer_token: str,
        evaluation_id: str,
        proposal_id: str,
        profile_id: str,
    ) -> dict[str, Any]:
        """Run one static profile and persist the report as a separately granted reviewer."""
        if not isinstance(reviewer_token, str) or not reviewer_token:
            raise PromptOpsEvaluationDenied("A live reviewer runtime session is required")
        if profile_id not in self.PROFILES:
            raise ValueError("Unknown or non-executable PromptOps evaluation profile")
        profile = self.PROFILES[profile_id]
        metadata = self.registry.get_proposal_metadata(proposal_id)
        if metadata["prompt_class"] in PROTECTED_PROMPT_CLASSES and profile["category"] != "SECURITY":
            raise PromptOpsEvaluationDenied("Constitutional and security prompts require a SECURITY evaluation profile")
        reviewer_scope = "prompt:" + metadata["prompt_id"]
        with closing(sqlite3.connect(self.registry.database, timeout=10)) as db, db:
            db.execute("BEGIN")
            reviewer_identity = self.reviewer_authority.verify_reviewer_in_transaction(
                reviewer_token,
                category=profile["category"],
                scope=reviewer_scope,
                _connection=db,
            )
        evaluator_id = reviewer_identity.reviewer_id
        if metadata["created_by"] == evaluator_id:
            raise PromptOpsEvaluationDenied("Proposal authors cannot evaluate their own prompt changes")

        proposal = self.registry.get_proposal(proposal_id)
        try:
            base = self.registry.resolve_pinned_prompt_base(
                prompt_id=proposal["prompt_id"],
                prompt_class=proposal["prompt_class"],
                version=proposal["base_version"],
                content_sha256=proposal["base_content_sha256"],
            )
        except KeyError:
            base = None

        result, checks, findings = self._run_profile(
            profile_id=profile_id,
            proposal=proposal,
            base=base,
        )
        now = datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
        report = {
            "schema_version": "1.0.0",
            "evaluation_id": evaluation_id,
            "proposal_id": proposal["proposal_id"],
            "prompt_id": proposal["prompt_id"],
            "prompt_class": proposal["prompt_class"],
            "profile_id": profile_id,
            "profile_version": profile["version"],
            "reviewer_category": profile["category"],
            "reviewer_scope": reviewer_scope,
            "evaluator_id": evaluator_id,
            "base_prompt": ({
                "prompt_class": base["prompt_class"],
                "version": base["version"],
                "content_sha256": base["content_sha256"],
                "source_ref": base["source_ref"],
                "bundle_id": base["bundle_id"],
                "bundle_sha256": base["bundle_sha256"],
                "context_snapshot_id": base["context_snapshot_id"],
                "head_sha": base["head_sha"],
            } if base is not None else None),
            "proposed_content_sha256": proposal["proposed_content_sha256"],
            "result": result,
            "checks": checks,
            "findings": findings,
            "limitations": [
                "Deterministic textual checks only; no model, provider or generated-task execution occurred.",
                "Text matching cannot prove semantic authority non-escalation or robust prompt-injection resistance.",
                "A separate reviewer must inspect the full diff and evaluation report before any Owner decision.",
            ],
            "created_at": now,
        }
        report_hash = sha256_text(canonical_json(report))
        evidence_refs = [
            "promptops:proposal:" + proposal["proposal_id"],
            "promptops:suite:" + profile_id + "@" + profile["version"],
            "promptops:report:" + evaluation_id + ":" + report_hash,
        ]
        if base is not None:
            evidence_refs.append("promptops:pinned-base:" + base["bundle_id"] + ":" + base["source_ref"])
        recorded = self.registry.record_evaluation(
            evaluation_id=evaluation_id,
            proposal_id=proposal["proposal_id"],
            evaluator_id=evaluator_id,
            profile_id=profile_id,
            result=result,
            report_sha256=report_hash,
            evidence_refs=evidence_refs,
            reviewer_authority=self.reviewer_authority,
            reviewer_token=reviewer_token,
            reviewer_category=profile["category"],
            reviewer_scope=reviewer_scope,
            report_document=report,
        )
        evaluator = next(
            item for item in recorded["evaluations"]
            if item["evaluation_id"] == evaluation_id
        )
        persisted_report = self.registry.get_evaluation_report(evaluation_id)
        return {
            "evaluation_id": evaluation_id,
            "proposal_id": proposal["proposal_id"],
            "prompt_id": proposal["prompt_id"],
            "evaluator_id": evaluator["evaluator_id"],
            "profile_id": profile_id,
            "result": result,
            "report_sha256": report_hash,
            "report": persisted_report["report"],
            "independent_review_required": True,
            "owner_approval_required": True,
            "activation_performed": False,
        }
