"""Owner-only integrated token-readiness overview. All launch capabilities are hard-disabled."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class TokenReadinessOverview:
    TABLES = {
        "proposals": "token_readiness_proposals",
        "legal_dossiers": "token_readiness_legal_dossiers",
        "issuer_dossiers": "token_readiness_issuer_dossiers",
        "tokenomics_scenarios": "tokenomics_scenarios",
        "contract_specifications": "token_contract_specs",
        "internal_reviews": "token_readiness_reviews",
        "agent_declarations": "token_agent_interest_declarations",
        "paper_markets": "token_paper_markets",
        "paper_orders": "token_paper_orders",
        "disclosure_drafts": "token_disclosure_drafts",
        "disclosure_reviews": "token_disclosure_reviews",
    }

    KILL_SWITCHES = {
        "token_issuance": "DISABLED",
        "contract_compilation": "DISABLED",
        "contract_signing": "DISABLED",
        "wallet_connection": "DISABLED",
        "custody": "DISABLED",
        "chain_rpc": "DISABLED",
        "token_minting": "DISABLED",
        "token_transfer": "DISABLED",
        "exchange_connectivity": "DISABLED",
        "live_orders": "DISABLED",
        "publication": "DISABLED",
        "promotion": "DISABLED",
        "investor_solicitation": "DISABLED",
        "fundraising": "DISABLED",
        "public_sale": "DISABLED",
        "listing": "DISABLED",
        "distribution": "DISABLED",
        "payments": "DISABLED",
    }

    def __init__(self, database: str | Path, *, owner_sessions: Any, owner_id: str = "FGT"):
        if owner_sessions is None:
            raise ValueError("FGT Owner session authority is required")
        self.database = str(Path(database).resolve())
        self.owner_sessions = owner_sessions
        self.owner_id = owner_id
        authority_database = getattr(owner_sessions, "database", None)
        if authority_database is not None and Path(authority_database).resolve() != Path(self.database).resolve():
            raise ValueError("Token readiness overview and OwnerSessionAuthority must share one canonical database")

    def _owner(self, token: str, *, _connection: sqlite3.Connection) -> None:
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Owner authorization requires the active token-overview transaction")
        try:
            identity = self.owner_sessions.verify(token, _connection=_connection)
        except Exception as exc:
            raise PermissionError("Valid FGT Owner session required") from exc
        if getattr(identity, "owner_id", None) != self.owner_id or self.owner_id != "FGT":
            raise PermissionError("Constitutional FGT Owner authorization required")

    def snapshot(self, *, owner_session: str) -> dict[str, Any]:
        counts: dict[str, int] = {}
        with sqlite3.connect(self.database) as db:
            db.execute("BEGIN")
            self._owner(owner_session, _connection=db)
            existing = {r[0] for r in db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            for key, table in self.TABLES.items():
                if table not in existing:
                    counts[key] = 0
                else:
                    # Table names come only from the static allowlist above.
                    counts[key] = int(db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
        blockers = [
            "No qualified external legal opinion is recorded or verified.",
            "No legal issuer or beneficial ownership is verified.",
            "No independent smart-contract security audit is recorded.",
            "No qualified independent tokenomics review is recorded.",
            "Authored regression tests have not been executed on a trusted runner.",
            "Paper market data provenance and timestamp freshness are not independently verified.",
            "No independent communications/legal review has approved any public disclosure.",
            "No legal entity, explicit FGT launch mandate or production readiness decision exists.",
        ]
        return {
            "program": "WI_TOKEN_READINESS_RESEARCH_ONLY",
            "counts": counts,
            "blockers": blockers,
            "launch_eligibility": "BLOCKED",
            "readiness_decision": "NONE",
            "founder_decisions_supported": ["NO_GO", "DEFER", "DESIGN_ONLY"],
            "kill_switches": dict(self.KILL_SWITCHES),
            "kill_switches_all_disabled": all(v == "DISABLED" for v in self.KILL_SWITCHES.values()),
            "external_legal_clearance": "NOT_PROVIDED",
            "external_security_audit": "NOT_PROVIDED",
            "publication": "DISABLED",
            "fundraising": "DISABLED",
            "live_market_activity": "DISABLED",
            "wallets": "DISABLED",
            "custody": "DISABLED",
            "actual_cash": "NONE",
            "actual_tokens": "NONE",
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
