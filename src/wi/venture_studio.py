"""Authenticated FGT control plane for the canonical VentureFoundry and asset intake.

The facade derives actor identity from a verified Owner session and never accepts
caller-supplied actor_id. It creates no parallel venture or asset registry.
"""
from __future__ import annotations

import re
from typing import Any


class VentureStudioDenied(PermissionError):
    """The requested venture operation lacks constitutional Owner authority."""


class VentureStudioService:
    ACTIONS = {
        "PROPOSE", "ATTACH_VALIDATION", "ATTACH_PROTOTYPE",
        "TRANSITION", "REGISTER_APPROVED_ASSET", "SUBMIT_ASSET_FOR_REVIEW", "APPROVE_ASSET",
    }

    def __init__(self, *, foundry: Any, asset_intake: Any, owner_sessions: Any,
                 governance: Any, owner_id: str = "FGT"):
        if owner_id != "FGT":
            raise ValueError("Venture Studio authority is bound to constitutional Owner FGT")
        if not callable(getattr(owner_sessions, "verify", None)):
            raise ValueError("Trusted OwnerSessionAuthority is required")
        if not callable(getattr(foundry, "propose", None)) or not callable(getattr(foundry, "transition", None)):
            raise ValueError("Canonical VentureFoundry is required")
        if not callable(getattr(asset_intake, "register_approved_venture", None)):
            raise ValueError("Authenticated VentureAssetIntake is required")
        if not callable(getattr(governance, "require_owner_ratified_resolution", None)):
            raise ValueError("Institutional governance ratification verifier is required")
        self.foundry = foundry
        self.asset_intake = asset_intake
        self.owner_sessions = owner_sessions
        self.governance = governance
        self.owner_id = owner_id

    def _owner(self, token: str) -> str:
        try:
            identity = self.owner_sessions.verify(token)
        except Exception as exc:
            raise VentureStudioDenied("Authenticated FGT Owner session required") from exc
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise VentureStudioDenied("Only constitutional Owner FGT may operate Venture Studio")
        return identity.owner_id

    @staticmethod
    def _identifier(value: Any, field: str) -> str:
        if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{3,80}", value):
            raise ValueError(f"{field} must be a 3-80 character stable identifier")
        return value

    @staticmethod
    def _governance_reference(value: Any, field: str) -> str:
        # Governance docket identifiers are namespaced references (for example,
        # ratified:venture-owner-decision), unlike plain entity identifiers.
        if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{2,255}", value):
            raise ValueError(f"{field} must be a 3-256 character governance reference")
        return value

    @staticmethod
    def _text(value: Any, field: str, maximum: int) -> str:
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
            raise ValueError(f"{field} must be non-empty and at most {maximum} characters")
        return value.strip()

    @classmethod
    def _refs(cls, value: Any, field: str, maximum: int = 20) -> list[str]:
        if not isinstance(value, list) or not 1 <= len(value) <= maximum:
            raise ValueError(f"{field} must contain 1-{maximum} evidence references")
        refs = [cls._text(x, field, 256) for x in value]
        if len(set(refs)) != len(refs):
            raise ValueError(f"{field} must not contain duplicates")
        return refs

    def execute(self, *, owner_token: str, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        owner_id = self._owner(owner_token)
        if action not in self.ACTIONS:
            raise ValueError("Unsupported Venture Studio action")
        if not isinstance(payload, dict):
            raise ValueError("Venture Studio payload must be an object")
        allowed = {
            "PROPOSE": {"venture_id", "title", "problem_statement", "evidence_refs", "cost_ceiling_eur"},
            "ATTACH_VALIDATION": {"venture_id", "validation_plan", "evidence_refs"},
            "ATTACH_PROTOTYPE": {"venture_id", "prototype_ref", "cost_eur"},
            "TRANSITION": {"venture_id", "target", "evidence_ref", "governance_docket_id"},
            "REGISTER_APPROVED_ASSET": {"venture_id", "asset_id", "name", "purpose", "license_status", "approval_evidence_ref"},
            "SUBMIT_ASSET_FOR_REVIEW": {"asset_id", "evidence_refs"},
            "APPROVE_ASSET": {"asset_id", "approval_ref", "evidence_refs"},
        }[action]
        if set(payload) != allowed:
            raise ValueError("Venture Studio payload contains missing or unknown fields")

        if action == "PROPOSE":
            venture_id = self._identifier(payload.get("venture_id"), "venture_id")
            title = self._text(payload.get("title"), "title", 200)
            problem = self._text(payload.get("problem_statement"), "problem_statement", 2000)
            refs = self._refs(payload.get("evidence_refs"), "evidence_refs")
            cost = payload.get("cost_ceiling_eur")
            if isinstance(cost, bool) or cost != 0:
                raise PermissionError("W6 initial venture budget ceiling is EUR 0")
            return self.foundry.propose(
                venture_id=venture_id, title=title, problem_statement=problem,
                evidence_refs=refs, cost_ceiling_eur=0, created_by=owner_id,
                owner_token=owner_token,
            )

        if action == "ATTACH_VALIDATION":
            venture_id = self._identifier(payload.get("venture_id"), "venture_id")
            plan = self._text(payload.get("validation_plan"), "validation_plan", 4000)
            refs = self._refs(payload.get("evidence_refs"), "evidence_refs")
            return self.foundry.attach_validation(
                venture_id=venture_id, validation_plan=plan, actor_id=owner_id,
                evidence_refs=refs, owner_token=owner_token,
            )

        if action == "ATTACH_PROTOTYPE":
            venture_id = self._identifier(payload.get("venture_id"), "venture_id")
            prototype_ref = self._text(payload.get("prototype_ref"), "prototype_ref", 256)
            cost = payload.get("cost_eur")
            if isinstance(cost, bool) or cost != 0:
                raise PermissionError("W6 prototype budget ceiling is EUR 0")
            return self.foundry.attach_prototype(
                venture_id=venture_id, prototype_ref=prototype_ref, actor_id=owner_id,
                cost_eur=0, owner_token=owner_token,
            )

        if action == "TRANSITION":
            venture_id = self._identifier(payload.get("venture_id"), "venture_id")
            target = self._text(payload.get("target"), "target", 40).upper()
            evidence_ref = payload.get("evidence_ref")
            if evidence_ref is not None:
                evidence_ref = self._text(evidence_ref, "evidence_ref", 256)
            governance_docket_id=payload.get("governance_docket_id")
            decision_stages={"OWNER_DECISION","APPROVED_PILOT","REJECTED","PARKED"}
            proof=None
            if target in decision_stages:
                if evidence_ref is None:
                    raise ValueError("A decision evidence reference is required for sensitive venture stages")
                governance_docket_id=self._governance_reference(governance_docket_id,"governance_docket_id")
                proof=self.governance.require_owner_ratified_resolution(
                    owner_token=owner_token,docket_id=governance_docket_id,
                    required_evidence_refs=[f"venture:{venture_id}",f"venture-stage:{target}",
                        f"venture-decision-evidence:{evidence_ref}"])
            elif governance_docket_id is not None:
                raise ValueError("A governance docket is only accepted for a decision stage")
            return self.foundry.transition(
                venture_id, target, actor_id=owner_id, evidence_ref=evidence_ref,
                governance_docket_id=proof["docket_id"] if proof else None,
                governance_decision_digest=proof["decision_digest"] if proof else None,
                owner_token=owner_token,
            )

        if action in {"SUBMIT_ASSET_FOR_REVIEW", "APPROVE_ASSET"}:
            asset_id = self._identifier(payload.get("asset_id"), "asset_id")
            evidence_refs = self._refs(payload.get("evidence_refs"), "evidence_refs")
            registry = getattr(self.asset_intake, "registry", None)
            if registry is None or not callable(getattr(registry, "transition", None)):
                raise RuntimeError("Canonical AssetRegistry is not attached")
            if action == "SUBMIT_ASSET_FOR_REVIEW":
                return registry.transition(
                    actor_id=owner_id, asset_id=asset_id, to_state="UNDER_REVIEW",
                    evidence_refs=evidence_refs, _owner_sessions=self.owner_sessions,
                    _owner_session=owner_token,
                )
            approval_ref = self._text(payload.get("approval_ref"), "approval_ref", 256)
            return registry.transition(
                actor_id=owner_id, asset_id=asset_id, to_state="APPROVED",
                evidence_refs=evidence_refs, approval_ref=approval_ref,
                _owner_sessions=self.owner_sessions, _owner_session=owner_token,
            )

        venture_id = self._identifier(payload.get("venture_id"), "venture_id")
        asset_id = self._identifier(payload.get("asset_id"), "asset_id")
        return self.asset_intake.register_approved_venture(
            owner_session=owner_token, venture_id=venture_id, asset_id=asset_id,
            name=self._text(payload.get("name"), "name", 200),
            purpose=self._text(payload.get("purpose"), "purpose", 1000),
            license_status=self._text(payload.get("license_status"), "license_status", 120),
            approval_evidence_ref=self._text(payload.get("approval_evidence_ref"), "approval_evidence_ref", 256),
        )
