"""Authenticated intake from approved ventures into the institutional asset registry.

This service registers a PROPOSED asset only. It never approves, connects, publishes,
deploys, spends, or asserts legal title. Owner session verification is mandatory.
"""
from __future__ import annotations

from typing import Any

from .asset_registry import AssetRegistry
from .venture import VentureFoundry


class VentureAssetIntakeError(ValueError):
    """The venture dossier is not eligible for asset intake."""


class VentureAssetIntake:
    """Convert an Owner-approved pilot dossier into a proposed asset record."""

    def __init__(self, *, foundry: VentureFoundry, registry: AssetRegistry,
                 owner_sessions: Any, owner_id: str):
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id is required")
        self.foundry = foundry
        self.registry = registry
        self.owner_sessions = owner_sessions
        self.owner_id = owner_id

    def register_approved_venture(
        self, *, owner_session: str, venture_id: str, asset_id: str,
        name: str, purpose: str, license_status: str,
        approval_evidence_ref: str,
    ) -> dict[str, Any]:
        """Register a gated venture as PROPOSED after verifying a live Owner session."""
        identity = self.owner_sessions.verify(owner_session)
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise PermissionError("Only the authenticated configured Owner can register venture assets")
        if not isinstance(approval_evidence_ref, str) or not approval_evidence_ref.strip():
            raise VentureAssetIntakeError("A distinct Owner pilot-approval evidence reference is required")
        venture = self.foundry.get(venture_id)
        if venture["stage"] != "APPROVED_PILOT":
            raise VentureAssetIntakeError("Only an Owner-approved pilot can enter the asset registry")
        if not venture.get("prototype_ref") or not venture.get("audit_ref"):
            raise VentureAssetIntakeError("Prototype and independent audit evidence are required")
        if venture.get("cost_ceiling_eur") != 0:
            raise VentureAssetIntakeError("The current zero-budget policy prohibits paid venture intake")
        refs = list(dict.fromkeys(
            [f"venture:{venture_id}", *venture["evidence_refs"],
             venture["prototype_ref"], venture["audit_ref"], approval_evidence_ref.strip()]
        ))
        return self.registry.register(
            actor_id=self.owner_id,
            asset_id=asset_id,
            asset_type="PRODUCT",
            name=name,
            owner_id=self.owner_id,
            purpose=(purpose.strip() + " | Founder-owned intent; legal title and chain of rights "
                     "must be independently verified before release."),
            license=license_status,
            cost_model="EUR 0 approved initial budget; no external spend authorized",
            quota={"external_operations": 0},
            data_class="INTERNAL",
            permissions={"network": False, "publication": False, "payments": False,
                         "deployment": False},
            dependencies=[f"venture:{venture_id}"],
            sla={"status": "PROPOSED_ONLY", "external_availability": "NOT_APPLICABLE"},
            risk_level="R1",
            evidence_refs=refs,
            rollback_plan="Keep unpublished; disable or retire the proposed asset record with an audit event.",
        )
