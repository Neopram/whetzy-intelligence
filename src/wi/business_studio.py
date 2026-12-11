"""Owner-only, read-only Business Studio projection over canonical W6 registries.

No duplicate records are created and no asset, offer, listing, subscription, support
case, provider, job, payment, deployment or publication action is performed.
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class BusinessStudioDenied(PermissionError):
    """The caller is not an authenticated constitutional Owner."""


class BusinessStudioWorkspace:
    def __init__(self, database: str | Path, *, owner_sessions: Any, owner_id: str = "FGT"):
        if owner_id != "FGT":
            raise ValueError("Business Studio is bound to constitutional Owner FGT")
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise ValueError("Trusted OwnerSessionAuthority is required")
        self.database = str(Path(database).resolve())
        authority_database = getattr(owner_sessions, "database", None)
        if authority_database is None or Path(authority_database).resolve() != Path(self.database).resolve():
            raise ValueError("Business Studio and OwnerSessionAuthority must share one canonical SQLite database")
        self.owner_sessions = owner_sessions
        self.owner_id = owner_id

    def _owner(self, token: str, *, _connection: sqlite3.Connection) -> None:
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise BusinessStudioDenied("Business Studio authorization requires the consuming read transaction")
        try:
            identity = self.owner_sessions.verify(token, _connection=_connection)
        except Exception as exc:
            raise BusinessStudioDenied("Authenticated FGT Owner session required") from exc
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise BusinessStudioDenied("Only constitutional Owner FGT may view Business Studio")

    @staticmethod
    def _tables(db: sqlite3.Connection) -> set[str]:
        return {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}

    def snapshot(self, *, owner_token: str, limit: int = 50) -> dict[str, Any]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise ValueError("limit must be between 1 and 200")
        as_of = datetime.now(timezone.utc).isoformat(timespec="seconds")
        result: dict[str, Any] = {
            "as_of": as_of, "owner_id": self.owner_id, "read_only": True,
            "assets": [], "ventures": [], "development_plans": [], "product_versions": [],
            "review_cases": [], "release_approvals": [], "offers": [], "channels": [],
            "channel_listings": [], "subscriptions": [], "support_cases": [],
            "external_providers": [], "provider_capabilities": [], "marketplace_jobs": [],
            "marketplace_submissions": [], "marketplace_disputes": [],
        }
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_token, _connection=db)
            db.row_factory = sqlite3.Row
            tables = self._tables(db)
            total_counts: dict[str, int] = {}
            table_counts = {
                "assets": "institutional_assets", "ventures": "ventures",
                "development_plans": "asset_development_plans", "product_versions": "product_versions",
                "review_cases": "asset_review_cases", "release_approvals": "owner_release_approvals",
                "offers": "commercial_offers", "channels": "commercial_channels",
                "channel_listings": "commercial_channel_listings",
                "subscriptions": "commercial_subscriptions", "support_cases": "support_cases",
                "external_providers": "external_provider_dossiers",
                "provider_capabilities": "external_provider_capabilities",
                "marketplace_jobs": "marketplace_job_contracts",
                "marketplace_submissions": "marketplace_submissions",
                "marketplace_disputes": "marketplace_disputes",
            }
            for key, table in table_counts.items():
                if table in tables:
                    total_counts[key] = int(db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0])
                else:
                    total_counts[key] = 0
            total_counts["assets_approved_or_connected"] = (
                int(db.execute("SELECT COUNT(*) FROM institutional_assets WHERE lifecycle_state IN ('APPROVED','CONNECTED','HEALTHY')").fetchone()[0])
                if "institutional_assets" in tables else 0
            )
            total_counts["release_approvals_not_published"] = (
                int(db.execute("SELECT COUNT(*) FROM owner_release_approvals WHERE status='OWNER_RELEASE_APPROVED_NOT_PUBLISHED'").fetchone()[0])
                if "owner_release_approvals" in tables else 0
            )
            total_counts["active_subscriptions"] = (
                int(db.execute("SELECT COUNT(*) FROM commercial_subscriptions WHERE status='ACTIVE'").fetchone()[0])
                if "commercial_subscriptions" in tables else 0
            )
            total_counts["support_cases_escalation_required"] = (
                int(db.execute("SELECT COUNT(*) FROM support_cases WHERE severity IN ('HIGH','CRITICAL') OR category IN ('PRIVACY','COMPLAINT')").fetchone()[0])
                if "support_cases" in tables else 0
            )
            total_counts["capabilities_owner_approved_not_authorized"] = (
                int(db.execute("SELECT COUNT(*) FROM external_provider_capabilities WHERE status='OWNER_APPROVED_NOT_AUTHORIZED'").fetchone()[0])
                if "external_provider_capabilities" in tables else 0
            )
            total_counts["jobs_not_activated"] = (
                int(db.execute("SELECT COUNT(*) FROM marketplace_job_contracts WHERE status IN ('DRAFT_NOT_AUTHORIZED','OWNER_APPROVED_NOT_ACTIVATED')").fetchone()[0])
                if "marketplace_job_contracts" in tables else 0
            )
            total_counts["open_marketplace_disputes"] = (
                int(db.execute("SELECT COUNT(*) FROM marketplace_disputes WHERE status='OPEN'").fetchone()[0])
                if "marketplace_disputes" in tables else 0
            )
            settlement_tables = {"commercial_settlement_reconciliations","commercial_bank_statement_lines"}
            total_counts["w5_settlement_evidence_records"] = sum(
                int(db.execute("SELECT COUNT(*) FROM " + table).fetchone()[0])
                for table in settlement_tables.intersection(tables)
            )

            if "institutional_assets" in tables:
                rows = db.execute("""SELECT asset_id,asset_type,name,owner_id,lifecycle_state,
                    approval_ref,created_at,updated_at,last_verified_at,version
                    FROM institutional_assets ORDER BY updated_at DESC LIMIT ?""", (limit,)).fetchall()
                result["assets"] = [dict(row) for row in rows]

            if "ventures" in tables:
                rows = db.execute("""SELECT venture_id,title,stage,cost_ceiling_eur,
                    prototype_ref,audit_ref,updated_at FROM ventures ORDER BY updated_at DESC LIMIT ?""",
                    (limit,)).fetchall()
                result["ventures"] = [dict(row) for row in rows]

            if "asset_development_plans" in tables:
                rows = db.execute("""SELECT plan_id,asset_id,asset_version,owner_id,status,
                    plan_sha256,created_at,updated_at FROM asset_development_plans
                    ORDER BY updated_at DESC LIMIT ?""", (limit,)).fetchall()
                result["development_plans"] = [dict(row) for row in rows]

            if "product_versions" in tables:
                rows = db.execute("""SELECT version_id,asset_id,product_version,
                    asset_registry_version,development_plan_id,artifact_sha256,metadata_sha256,
                    owner_id,recorded_at FROM product_versions ORDER BY recorded_at DESC LIMIT ?""",
                    (limit,)).fetchall()
                result["product_versions"] = [dict(row) for row in rows]

            if "asset_review_cases" in tables:
                if "asset_review_decisions" in tables:
                    rows = db.execute("""SELECT c.case_id,c.asset_id,c.version_id,c.product_version,
                        c.artifact_sha256,c.author_id,c.status,c.created_at,
                        (SELECT COUNT(*) FROM asset_review_decisions d WHERE d.case_id=c.case_id) AS decision_count,
                        (SELECT COUNT(DISTINCT category) FROM asset_review_decisions d
                         WHERE d.case_id=c.case_id AND d.decision='APPROVED') AS approved_categories
                        FROM asset_review_cases c ORDER BY c.created_at DESC LIMIT ?""", (limit,)).fetchall()
                else:
                    rows = db.execute("""SELECT case_id,asset_id,version_id,product_version,
                        artifact_sha256,author_id,status,created_at,0 AS decision_count,
                        0 AS approved_categories FROM asset_review_cases
                        ORDER BY created_at DESC LIMIT ?""", (limit,)).fetchall()
                result["review_cases"] = [dict(row) for row in rows]

            if "owner_release_approvals" in tables:
                rows = db.execute("""SELECT approval_id,asset_id,version_id,artifact_sha256,
                    review_case_id,owner_id,approved_at,status FROM owner_release_approvals
                    ORDER BY approved_at DESC LIMIT ?""", (limit,)).fetchall()
                result["release_approvals"] = [dict(row) for row in rows]

            if "commercial_offers" in tables:
                rows = db.execute("""SELECT offer_id,offer_revision,asset_id,version_id,
                    release_approval_id,product_type,title,currency,amount_minor,billing_interval,
                    fulfillment_type,owner_id,created_at FROM commercial_offers
                    ORDER BY created_at DESC LIMIT ?""", (limit,)).fetchall()
                result["offers"] = [dict(row) for row in rows]

            if "commercial_channels" in tables:
                rows = db.execute("""SELECT channel_id,channel_type,provider_name,jurisdiction,
                    currency,owner_id,created_at FROM commercial_channels ORDER BY created_at DESC LIMIT ?""",
                    (limit,)).fetchall()
                result["channels"] = [dict(row) for row in rows]

            if "commercial_channel_listings" in tables:
                rows = db.execute("""SELECT listing_id,channel_id,offer_id,offer_revision,status
                    FROM commercial_channel_listings ORDER BY listing_id DESC LIMIT ?""", (limit,)).fetchall()
                result["channel_listings"] = [dict(row) for row in rows]

            if "commercial_subscriptions" in tables:
                rows = db.execute("""SELECT subscription_id,order_id,offer_id,currency,amount_minor,
                    interval,status,current_period_end,created_at,updated_at
                    FROM commercial_subscriptions ORDER BY created_at DESC LIMIT ?""", (limit,)).fetchall()
                result["subscriptions"] = [dict(row) for row in rows]

            if "support_cases" in tables:
                rows = db.execute("""SELECT case_id,order_id,category,severity,status,created_at,updated_at
                    FROM support_cases ORDER BY updated_at DESC LIMIT ?""", (limit,)).fetchall()
                result["support_cases"] = [dict(row) for row in rows]

            if "external_provider_dossiers" in tables:
                rows = db.execute("""SELECT provider_id,display_label,jurisdiction_code,
                    data_processing_role,status,created_at,updated_at FROM external_provider_dossiers
                    ORDER BY created_at DESC LIMIT ?""", (limit,)).fetchall()
                result["external_providers"] = [dict(row) for row in rows]
            if "external_provider_capabilities" in tables:
                rows = db.execute("""SELECT capability_id,provider_id,capability_name,version,
                    expires_at,status,created_at,updated_at FROM external_provider_capabilities
                    ORDER BY created_at DESC LIMIT ?""", (limit,)).fetchall()
                result["provider_capabilities"] = [dict(row) for row in rows]
            if "marketplace_job_contracts" in tables:
                rows = db.execute("""SELECT job_id,provider_id,capability_id,capability_version,title,
                    deadline,budget_minor,currency,status,created_at,updated_at
                    FROM marketplace_job_contracts ORDER BY created_at DESC LIMIT ?""", (limit,)).fetchall()
                result["marketplace_jobs"] = [dict(row) for row in rows]
            if "marketplace_submissions" in tables:
                rows = db.execute("""SELECT submission_id,job_id,provider_id,capability_id,
                    artifact_sha256,status,recorded_at FROM marketplace_submissions
                    ORDER BY recorded_at DESC LIMIT ?""", (limit,)).fetchall()
                result["marketplace_submissions"] = [dict(row) for row in rows]
            if "marketplace_disputes" in tables:
                rows = db.execute("""SELECT dispute_id,submission_id,category,status,resolution,created_at,resolved_at
                    FROM marketplace_disputes ORDER BY created_at DESC LIMIT ?""", (limit,)).fetchall()
                result["marketplace_disputes"] = [dict(row) for row in rows]

        result["counts"] = total_counts
        result["marketplace"] = {
            "external_provider_identities": total_counts.get("external_providers", 0),
            "verified_external_capabilities": 0,
            "capability_dossiers": total_counts.get("provider_capabilities", 0),
            "scoped_jobs": total_counts.get("marketplace_jobs", 0),
            "submitted_deliverables": total_counts.get("marketplace_submissions", 0),
            "open_disputes": total_counts.get("open_marketplace_disputes", 0),
            "w5_settlement_evidence_records": total_counts.get("w5_settlement_evidence_records", 0),
            "status": "FOUNDATIONS_IMPLEMENTED_NOT_OPERATIONAL",
        }
        result["controls"] = {
            "budget_ceiling_eur": 0,
            "external_provider_onboarding_enabled": False,
            "external_provider_authentication_enabled": False,
            "external_capability_activation_enabled": False,
            "external_agent_runtime_access_enabled": False,
            "job_activation_enabled": False,
            "external_work_dispatch_enabled": False,
            "public_listing_enabled": False,
            "payment_provider_configured": False,
            "subscription_provider_configured": False,
            "customer_contact_enabled": False,
            "deployment_enabled": False,
            "financial_actions_enabled": False,
            "publication_enabled": False,
        }
        result["limitations"] = [
            "Asset lifecycle and health fields are recorded governance evidence, not live provisioning or health checks.",
            "Owner release approval is NOT_PUBLISHED and does not imply a public release or deployment.",
            "Offer and channel records are drafts/governance records; no provider listing is published.",
            "Subscription records are state evidence; no provider is charged, renewed or cancelled.",
            "Support projections omit customer pseudonyms and case summaries by default.",
            "External provider, capability, zero-budget job and assurance records are internal evidence only; no provider is authenticated, legally verified or activated. Job activation and work dispatch are disabled.",
            "Marketplace settlement is only a read-only reference to W5 reconciliation evidence; no marketplace payable, escrow, payment or settlement ledger is created.",
        ]
        return result
