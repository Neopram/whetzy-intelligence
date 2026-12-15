"""Owner-only read model for Opportunity & Revenue Intelligence Mission Control.

This is a projection over canonical registries. It creates no duplicate records and
never starts pilots, contacts buyers, calls providers, spends, or moves money.
"""
from __future__ import annotations
from contextlib import closing

import json
import sqlite3
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class CommercialWorkspaceDenied(PermissionError):
    """Owner authentication failed for the commercial workspace."""


class CommercialOpportunityWorkspace:
    def __init__(self, database: str | Path, *, owner_sessions: Any, commercial_ledger: Any = None, owner_id: str = "FGT"):
        if owner_id != "FGT":
            raise ValueError("Commercial workspace is bound to constitutional Owner FGT")
        if owner_sessions is not None and not callable(getattr(owner_sessions, "verify", None)):
            raise ValueError("OwnerSessionAuthority is invalid")
        self.database = str(Path(database).resolve())
        if owner_sessions is not None:
            authority_database = getattr(owner_sessions, "database", None)
            if authority_database is None or Path(authority_database).resolve() != Path(self.database).resolve():
                raise ValueError("Commercial workspace and OwnerSessionAuthority must share one canonical SQLite database")
        if commercial_ledger is not None:
            ledger_database = getattr(commercial_ledger, "database", None)
            if ledger_database is not None and Path(ledger_database).resolve() != Path(self.database).resolve():
                raise ValueError("Commercial workspace and commercial evidence ledger must share one canonical SQLite database")
        self.owner_sessions = owner_sessions
        self.commercial_ledger = commercial_ledger
        self.owner_id = owner_id

    def _owner(self, token: str, *, _connection: sqlite3.Connection) -> str:
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise CommercialWorkspaceDenied("Commercial workspace authorization requires the consuming read transaction")
        if self.owner_sessions is None:
            raise CommercialWorkspaceDenied("Owner session authority is not configured")
        try:
            identity = self.owner_sessions.verify(token, _connection=_connection)
        except Exception as exc:
            raise CommercialWorkspaceDenied("Authenticated FGT Owner session required") from exc
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise CommercialWorkspaceDenied("Only constitutional Owner FGT may view commercial records")
        return identity.owner_id

    @staticmethod
    def _tables(db: sqlite3.Connection) -> set[str]:
        return {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}

    def snapshot(self, *, owner_token: str, limit: int = 50) -> dict[str, Any]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 200:
            raise ValueError("limit must be between 1 and 200")
        as_of = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_token, _connection=db)
            db.row_factory = sqlite3.Row
            tables = self._tables(db)
            opportunities = []
            if {"opportunity_records", "opportunity_review_events"} <= tables:
                rows = db.execute("""SELECT o.opportunity_id,o.category,o.title,o.jurisdiction,
                    o.source_ref,o.source_sha256,o.expires_at,
                    (SELECT state FROM opportunity_review_events e WHERE e.opportunity_id=o.opportunity_id
                     ORDER BY event_id DESC LIMIT 1) AS state,
                    (SELECT decision_ref FROM opportunity_review_events e WHERE e.opportunity_id=o.opportunity_id
                     ORDER BY event_id DESC LIMIT 1) AS decision_ref,
                    (SELECT matrix_json FROM opportunity_review_events e WHERE e.opportunity_id=o.opportunity_id
                     ORDER BY event_id DESC LIMIT 1) AS eligibility_matrix_json
                    FROM opportunity_records o ORDER BY o.created_at DESC LIMIT ?""", (limit,)).fetchall()
                opportunities = []
                for row in rows:
                    item = dict(row)
                    try:
                        item["eligibility_matrix"] = json.loads(item.pop("eligibility_matrix_json") or "{}")
                    except (TypeError, json.JSONDecodeError):
                        item["eligibility_matrix"] = {"integrity_state": "MALFORMED_REVIEW_MATRIX"}
                        item.pop("eligibility_matrix_json", None)
                    opportunities.append(item)

            experiments = []
            buyer_evidence = []
            buyer_pipeline = {}
            if {"commercial_experiments", "commercial_experiment_evaluations",
                "commercial_experiment_outcomes", "commercial_experiment_measurements"} <= tables:
                experiment_rows = db.execute("""SELECT e.experiment_id,e.venture_id,e.title,e.hypothesis,
                    e.target_buyer,e.metric,e.cohort,e.stop_rule,e.currency,e.max_cost_minor,e.state,
                    (SELECT v.result FROM commercial_experiment_evaluations v
                     WHERE v.experiment_id=e.experiment_id ORDER BY v.created_at DESC LIMIT 1) AS latest_evaluation,
                    (SELECT o.decision FROM commercial_experiment_outcomes o
                     WHERE o.experiment_id=e.experiment_id ORDER BY o.created_at DESC LIMIT 1) AS final_outcome,
                    (SELECT COUNT(*) FROM commercial_experiment_measurements m
                     WHERE m.experiment_id=e.experiment_id) AS measurement_count
                    FROM commercial_experiments e ORDER BY e.created_at DESC LIMIT ?""",
                    (limit,)).fetchall()
                for row in experiment_rows:
                    item = dict(row)
                    item["unit_economics"] = None
                    item["unit_economics_status"] = "UNAVAILABLE"
                    if self.commercial_ledger is not None:
                        try:
                            item["unit_economics"] = self.commercial_ledger.metrics(item["experiment_id"])
                            item["unit_economics_status"] = "RECORDED_EVIDENCE_ONLY"
                        except Exception as exc:
                            item["unit_economics_status"] = "INTEGRITY_ERROR"
                            item["unit_economics_error"] = type(exc).__name__
                    experiments.append(item)

            if {"commercial_buyers", "commercial_evidence"} <= tables:
                buyer_rows = db.execute("""SELECT pipeline_state,COUNT(*) AS count
                    FROM commercial_buyers GROUP BY pipeline_state ORDER BY pipeline_state""").fetchall()
                buyer_pipeline = {row["pipeline_state"]: row["count"] for row in buyer_rows}
                if "commercial_evidence_reviews" in tables:
                    evidence_rows = db.execute("""SELECT e.evidence_id,e.experiment_id,e.evidence_type,
                        e.source_ref,e.source_sha256,e.consent_ref,e.amount_minor,e.currency,e.created_at,
                        (SELECT r.review_state FROM commercial_evidence_reviews r
                         WHERE r.evidence_id=e.evidence_id ORDER BY r.created_at DESC LIMIT 1) AS latest_review_state,
                        (SELECT r.confidence FROM commercial_evidence_reviews r
                         WHERE r.evidence_id=e.evidence_id ORDER BY r.created_at DESC LIMIT 1) AS latest_review_confidence,
                        (SELECT COUNT(*) FROM commercial_evidence_reviews r
                         WHERE r.evidence_id=e.evidence_id) AS review_count
                        FROM commercial_evidence e ORDER BY e.created_at DESC LIMIT ?""", (limit,)).fetchall()
                    buyer_evidence = [dict(row) for row in evidence_rows]

            quotes = []
            if {"commercial_quotes", "commercial_quote_events"} <= tables:
                rows = db.execute("""SELECT q.quote_id,q.offer_id,q.offer_revision,q.buyer_ref_hash,
                    q.currency,q.amount_minor,q.expires_at,
                    (SELECT event_type FROM commercial_quote_events e WHERE e.quote_id=q.quote_id
                     ORDER BY occurred_at DESC,quote_event_id DESC LIMIT 1) AS latest_event,
                    q.created_at FROM commercial_quotes q ORDER BY q.created_at DESC LIMIT ?""",
                    (limit,)).fetchall()
                for row in rows:
                    item = dict(row)
                    expired = datetime.fromisoformat(item["expires_at"]) <= datetime.now(timezone.utc)
                    item["status"] = "EXPIRED" if expired else (
                        "OWNER_APPROVED_NOT_SENT" if item["latest_event"] == "OWNER_APPROVED_NOT_SENT"
                        else "DRAFT_NOT_SENT")
                    item["external_contact_performed"] = False
                    quotes.append(item)

            orders = []
            if "commercial_orders" in tables:
                rows = db.execute("""SELECT order_id,quote_id,offer_id,offer_revision,provider,
                    currency,amount_minor,status,created_at FROM commercial_orders
                    ORDER BY created_at DESC LIMIT ?""", (limit,)).fetchall()
                orders = [dict(row) for row in rows]

            settlements = []
            totals = defaultdict(lambda: {"gross_minor": 0, "fee_minor": 0, "net_minor": 0, "count": 0})
            if "commercial_settlements" in tables:
                if {"commercial_settlement_reconciliations","commercial_settlement_accounting_events",
                    "commercial_bank_statement_reviews"} <= tables:
                    settlement_sql = """SELECT s.settlement_id,s.order_id,s.provider,s.currency,
                        s.gross_minor,s.fee_minor,s.net_minor,s.reconciled_at,
                        (SELECT r.match_state FROM commercial_settlement_reconciliations r
                         WHERE r.settlement_id=s.settlement_id LIMIT 1) AS bank_match_state,
                        (SELECT br.review_state FROM commercial_settlement_reconciliations r
                         JOIN commercial_bank_statement_reviews br ON br.statement_line_id=r.statement_line_id
                         WHERE r.settlement_id=s.settlement_id ORDER BY br.reviewed_at DESC LIMIT 1) AS bank_statement_review_state,
                        (SELECT CASE WHEN EXISTS(SELECT 1 FROM commercial_settlement_accounting_events a
                           JOIN commercial_settlement_reconciliations r2 ON r2.reconciliation_id=a.reconciliation_id
                           WHERE r2.settlement_id=s.settlement_id AND a.event_type='JOURNAL_POSTED')
                           THEN 'JOURNAL_POSTED'
                           WHEN EXISTS(SELECT 1 FROM commercial_settlement_accounting_events a
                           JOIN commercial_settlement_reconciliations r2 ON r2.reconciliation_id=a.reconciliation_id
                           WHERE r2.settlement_id=s.settlement_id AND a.event_type='DRAFT_CREATED')
                           THEN 'DRAFT_CREATED' ELSE 'NOT_LINKED' END) AS accounting_transfer_state
                        FROM commercial_settlements s ORDER BY s.reconciled_at DESC LIMIT ?"""
                else:
                    settlement_sql = """SELECT s.settlement_id,s.order_id,s.provider,s.currency,
                        s.gross_minor,s.fee_minor,s.net_minor,s.reconciled_at,
                        NULL AS bank_match_state,NULL AS bank_statement_review_state,
                        'NOT_LINKED' AS accounting_transfer_state
                        FROM commercial_settlements s ORDER BY s.reconciled_at DESC LIMIT ?"""
                rows = db.execute(settlement_sql, (limit,)).fetchall()
                for row in rows:
                    item = dict(row) | {"bank_verified": False}
                    settlements.append(item)
                    total = totals[item["currency"]]
                    total["gross_minor"] += item["gross_minor"]
                    total["fee_minor"] += item["fee_minor"]
                    total["net_minor"] += item["net_minor"]
                    total["count"] += 1

            ventures = []
            if "ventures" in tables:
                rows = db.execute("""SELECT venture_id,title,stage,cost_ceiling_eur,
                    prototype_ref,audit_ref,updated_at FROM ventures ORDER BY updated_at DESC LIMIT ?""",
                    (limit,)).fetchall()
                ventures = [dict(row) for row in rows]

            decisions = []
            if "governance_decision_journal" in tables:
                rows = db.execute("""SELECT entry_id,docket_id,event_type,actor_id,at,payload_json
                    FROM governance_decision_journal ORDER BY at DESC LIMIT ?""", (limit,)).fetchall()
                decisions = [{"entry_id": row["entry_id"], "docket_id": row["docket_id"],
                    "event_type": row["event_type"], "actor_id": row["actor_id"],
                    "at": row["at"], "payload": json.loads(row["payload_json"])} for row in rows]

            pilots = []
            if "read_only_pilots" in tables:
                rows = db.execute("""SELECT pilot_id,status,principal_ids_json,capabilities_json,
                    approval_ref,created_at,completed_at,reviewer_id,owner_accepted_at
                    FROM read_only_pilots ORDER BY created_at DESC LIMIT ?""", (limit,)).fetchall()
                pilots = [{"pilot_id": row["pilot_id"], "status": row["status"],
                    "principal_count": len(json.loads(row["principal_ids_json"])),
                    "capabilities": json.loads(row["capabilities_json"]),
                    "approval_ref": row["approval_ref"], "created_at": row["created_at"],
                    "completed_at": row["completed_at"], "reviewer_id": row["reviewer_id"],
                    "owner_accepted_at": row["owner_accepted_at"],
                    "execution_started": False} for row in rows]

        return {
            "as_of": as_of,
            "owner_id": self.owner_id,
            "read_only": True,
            "counts": {
                "opportunities": len(opportunities),
                "eligible_opportunities": sum(1 for x in opportunities if x["state"] == "ELIGIBLE"),
                "experiments": len(experiments),
                "active_experiments": sum(1 for x in experiments if x["state"] == "ACTIVE"),
                "buyer_evidence_records": len(buyer_evidence),
                "buyer_evidence_reviewed": sum(1 for x in buyer_evidence if x["latest_review_state"] == "SOURCE_REFERENCE_REVIEWED"),
                "quotes": len(quotes),
                "approved_quotes_not_sent": sum(1 for x in quotes if x["status"] == "OWNER_APPROVED_NOT_SENT"),
                "orders": len(orders), "payout_records": len(settlements),
                "reviewed_statement_matches": sum(1 for x in settlements if x["bank_match_state"]),
                "posted_payout_transfers": sum(1 for x in settlements if x["accounting_transfer_state"] == "JOURNAL_POSTED"),
                "owner_accepted_pilots": sum(1 for x in pilots if x["status"] == "OWNER_ACCEPTED"),
                "ventures": len(ventures), "pilots": len(pilots),
            },
            "opportunities": opportunities,
            "experiments": experiments,
            "buyer_pipeline": buyer_pipeline,
            "buyer_evidence": buyer_evidence,
            "quotes": quotes,
            "orders": orders,
            "payout_records": settlements,
            "payout_totals_by_currency": dict(totals),
            "ventures": ventures,
            "decision_journal": decisions,
            "read_only_pilots": pilots,
            "controls": {
                "budget_ceiling_eur": 0,
                "buyer_contact_enabled": False,
                "payment_provider_configured": False,
                "bank_connection_configured": False,
                "external_effects_enabled": False,
                "financial_actions_enabled": False,
                "pilot_execution_started": False,
                "bank_verified": False,
                "revenue_recognition_inferred": False,
            },
            "limitations": [
                "Payout totals are recorded settlement evidence, not verified bank receipts or recognized revenue.",
                "Statement-reference matches are not bank-authenticity verification.",
                "Quotes are Owner-approved but NOT_SENT; no buyer contact is performed.",
                "Read-only pilot records are governance records; this workspace does not execute agents or pilots.",
            ],
        }
