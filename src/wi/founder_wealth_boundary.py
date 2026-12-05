"""W10.1 constitutional boundary between Founder personal assets and WI research."""
from __future__ import annotations
from typing import Any


class FounderWealthBoundaryError(ValueError):
    pass


class FounderWealthBoundary:
    """Fail-closed authority boundary; personal data is not an Agent capability."""
    OWNER_ID = "FGT"
    PERSONAL = "FOUNDER_PERSONAL"
    INSTITUTIONAL = "WI_INSTITUTIONAL_RESEARCH"

    def __init__(self, *, owner_sessions: Any, owner_id: str = "FGT"):
        if (owner_sessions is None or owner_id != self.OWNER_ID
                or getattr(owner_sessions, "owner_id", None) != self.OWNER_ID):
            raise ValueError("Constitutional FGT Owner session authority is required")
        self.owner_sessions = owner_sessions
        self.owner_id = owner_id

    def _owner(self, owner_session: str) -> None:
        identity = self.owner_sessions.verify(owner_session)
        if getattr(identity, "owner_id", None) != self.OWNER_ID:
            raise PermissionError("Constitutional FGT Owner authorization required")

    @classmethod
    def authorize(cls, *, actor_id: str, role: str, compartment: str, action: str) -> dict[str, Any]:
        if compartment not in {cls.PERSONAL, cls.INSTITUTIONAL}:
            raise FounderWealthBoundaryError("Unknown wealth-intelligence compartment")
        if action not in {"READ_POLICY", "READ_DATA", "WRITE_DATA", "EXPORT", "DELETE"}:
            raise FounderWealthBoundaryError("Unsupported compartment action")
        if actor_id != cls.OWNER_ID or role != "OWNER":
            raise PermissionError("Wealth-intelligence compartments are Owner-only by default")
        if action != "READ_POLICY":
            raise PermissionError("Wealth-intelligence data operations are not implemented in W10.1")
        return {"authorized": True, "actor_id": cls.OWNER_ID, "compartment": compartment,
                "action": action, "data_access": False}

    def snapshot(self, *, owner_session: str) -> dict[str, Any]:
        self._owner(owner_session)
        return {
            "wave": "W10.1",
            "status": "BOUNDARY_POLICY_IMPLEMENTED_DATA_SERVICES_NOT_STARTED",
            "owner_id": self.OWNER_ID,
            "compartments": {
                self.PERSONAL: {
                    "classification": "RESTRICTED_FOUNDER_PERSONAL", "owner_access": "FGT_ONLY",
                    "agent_access": "DENIED", "shared_memory": "DENIED",
                    "model_prompt_inclusion": "DENIED", "ordinary_logs": "DENIED",
                    "wi_operating_ledger": "DENIED", "whetzy": "DENIED",
                    "connectors": "DISABLED", "data_intake": "OWNER_ONLY_ENCRYPTED_INTAKE_IMPLEMENTED_PROVIDER_GATED",
                    "storage": "SEPARATE_DATABASE_AND_ENCRYPTED_ARTIFACT_ROOT",
                    "retention_export_deletion": "RETENTION_EXPIRY_RECORDED_EXPORT_AND_DELETION_CONTROLS_NOT_IMPLEMENTED",
                },
                self.INSTITUTIONAL: {
                    "classification": "WI_INSTITUTIONAL_RESEARCH",
                    "permitted_sources": "PUBLIC_OR_LICENSED_RESEARCH_ONLY",
                    "owner_access": "FGT_ONLY", "agent_access": "DENIED_BY_DEFAULT",
                    "founder_personal_data": "DENIED", "wi_operating_ledger": "DENIED",
                    "whetzy": "DENIED", "paid_data_providers": "DISABLED",
                    "external_connectors": "DISABLED",
                },
            },
            "cross_compartment": {
                "record_join": "FORBIDDEN", "balance_netting": "FORBIDDEN",
                "ledger_transfer": "FORBIDDEN", "shared_underlying_records": "FORBIDDEN",
                "combined_personal_institutional_metrics": "FORBIDDEN",
            },
            "financial_authority": {
                "brokerage": "DISABLED", "banking": "DISABLED", "wallets": "DISABLED",
                "custody": "DISABLED", "signing": "DISABLED", "orders": "DISABLED",
                "transfers": "DISABLED", "tax_or_legal_conclusions": "NOT_ASSESSED",
            },
            "personal_data_present": False, "portfolio_services_operational": False,
            "research_pipeline_operational": False, "tests_executed": False,
        }
