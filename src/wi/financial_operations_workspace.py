"""Read-only financial operations projection over canonical WI ledgers.

No second ledger is created. This projection never authenticates a bank, recognizes
revenue, classifies tax, estimates distributable profit or moves money.
"""
from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import Any
from contextlib import closing


class FinancialOperationsWorkspaceError(ValueError): pass


class FinancialOperationsWorkspace:
    def __init__(self, database: str | Path, *, owner_sessions: Any, accounting: Any,
                 revenue_assurance: Any, order_service: Any, owner_id: str = "FGT"):
        if owner_sessions is None or accounting is None or revenue_assurance is None or order_service is None or owner_id != "FGT":
            raise ValueError("FGT Owner, accounting, revenue and order services are required")
        canonical_database = str(Path(database).resolve())
        if Path(accounting.database).resolve() != Path(canonical_database).resolve():
            raise ValueError("Financial workspace must reuse the canonical accounting database")
        authority_database = getattr(owner_sessions, "database", None)
        if authority_database is None or Path(authority_database).resolve() != Path(canonical_database).resolve():
            raise ValueError("Financial workspace and OwnerSessionAuthority must share one canonical SQLite database")
        for label, service in (("RevenueAssurance", revenue_assurance),
                               ("CommercialOrderService", order_service)):
            service_database = getattr(service, "database", None)
            if service_database is None or Path(service_database).resolve() != Path(canonical_database).resolve():
                raise ValueError(f"Financial workspace and {label} must share one canonical SQLite database")
        self.database=canonical_database;self.owner_sessions=owner_sessions
        self.accounting=accounting;self.revenue=revenue_assurance;self.orders=order_service;self.owner_id=owner_id

    def _owner(self, token: str, *, _connection: sqlite3.Connection) -> None:
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Financial workspace authorization requires the consuming read transaction")
        identity=self.owner_sessions.verify(token,_connection=_connection)
        if getattr(identity,"owner_id",None)!=self.owner_id:
            raise PermissionError("Constitutional FGT Owner authorization required")

    @staticmethod
    def _exists(db, table: str) -> bool:
        return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone() is not None

    def snapshot(self, *, owner_session: str, limit: int = 100) -> dict[str, Any]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:
            raise FinancialOperationsWorkspaceError("limit must be between 1 and 200")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_session,_connection=db)
            db.row_factory=sqlite3.Row
            accounts=[dict(x) for x in db.execute("SELECT account_code,name,account_type,normal_balance,active FROM accounts ORDER BY account_code LIMIT ?",(limit,)).fetchall()]
            journals=[dict(x) for x in db.execute("SELECT entry_id,currency,status,effective_date,created_at,posted_at,source_reference FROM journal_entries ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()]
            journal_counts=[dict(x) for x in db.execute("SELECT currency,status,COUNT(*) AS count FROM journal_entries GROUP BY currency,status ORDER BY currency,status").fetchall()]
            documents=[dict(x) for x in db.execute("SELECT document_id,document_type,currency,source_stated_gross_minor,source_stated_tax_minor,tax_treatment,accounting_treatment,status,due_date,created_at FROM accounting_documents ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()] if self._exists(db,"accounting_documents") else []
            payment_evidence_count=db.execute("SELECT COUNT(*) FROM accounting_document_payment_evidence").fetchone()[0] if self._exists(db,"accounting_document_payment_evidence") else 0
            orders=[dict(x) for x in db.execute("SELECT order_id,offer_id,currency,amount_minor,status,created_at,updated_at FROM commercial_orders ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()] if self._exists(db,"commercial_orders") else []
            settlement_totals=[dict(x) for x in db.execute("SELECT currency,COUNT(*) AS count,SUM(gross_minor) AS gross_minor,SUM(fee_minor) AS fee_minor,SUM(net_minor) AS net_minor FROM commercial_settlements GROUP BY currency ORDER BY currency").fetchall()] if self._exists(db,"commercial_settlements") else []
            recon_counts=[dict(x) for x in db.execute("SELECT match_state,COUNT(*) AS count FROM commercial_settlement_reconciliations GROUP BY match_state").fetchall()] if self._exists(db,"commercial_settlement_reconciliations") else []
            bank_evidence_count=db.execute("SELECT COUNT(*) FROM commercial_bank_statement_lines").fetchone()[0] if self._exists(db,"commercial_bank_statement_lines") else 0
            opening_counts=[dict(x) for x in db.execute("SELECT status,COUNT(*) AS count FROM accounting_opening_balances GROUP BY status").fetchall()] if self._exists(db,"accounting_opening_balances") else []
            period_locks=[dict(x) for x in db.execute("SELECT period,status,evidence_ref,updated_at FROM accounting_period_locks ORDER BY period DESC LIMIT 60").fetchall()] if self._exists(db,"accounting_period_locks") else []
            policy_counts=[dict(x) for x in db.execute("SELECT status,COUNT(*) AS count FROM accounting_entity_policies GROUP BY status").fetchall()] if self._exists(db,"accounting_entity_policies") else []
            chart_counts=[dict(x) for x in db.execute("SELECT status,COUNT(*) AS count FROM accounting_chart_templates GROUP BY status").fetchall()] if self._exists(db,"accounting_chart_templates") else []
            applied_charts=db.execute("SELECT COUNT(*) FROM accounting_applied_charts").fetchone()[0] if self._exists(db,"accounting_applied_charts") else 0
            currency_codes=sorted({x["currency"] for x in journals if x.get("currency")})
            trial_balances={currency:self.accounting.trial_balance(
                currency=currency,_connection=db) for currency in currency_codes}
            verification=self.accounting.verify(_connection=db)
            order_summaries=[]
            for order in orders:
                try:
                    summary=self.revenue.order_summary(order_id=order["order_id"],_connection=db)
                    order_summaries.append({
                        "order_id":order["order_id"],"currency":summary["currency"],
                        "order_amount_minor":summary["order_amount_minor"],
                        "settlement_recorded":summary["settlement_recorded"],
                        "captured_or_settled_gross_minor":summary["captured_or_settled_gross_minor"],
                        "provider_fee_minor":summary["provider_fee_minor"],
                        "reconciled_net_minor":summary["reconciled_net_minor"],
                        "reconciliation_status":summary["reconciliation_status"],
                        "bank_match_state":summary["bank_match_state"],
                        "accounting_transfer_state":summary["accounting_transfer_state"],
                        "verified_settlement":False,"bank_verified":False})
                except Exception:
                    order_summaries.append({"order_id":order["order_id"],"projection_state":"UNAVAILABLE_NOT_INFERRED"})
        return {
            "read_only":True,"entity_compartment":"WI_OPERATING_ONLY",
            "accounts":accounts,"journal_entries":journals,"journal_counts":journal_counts,
            "trial_balances":trial_balances,"accounting_verification":verification,
            "accounting_policies":policy_counts,"chart_templates":chart_counts,
            "applied_chart_count":applied_charts,"opening_balance_counts":opening_counts,
            "period_locks":period_locks,"documents":documents,
            "payment_evidence_count":payment_evidence_count,"orders":orders,
            "order_settlement_summaries":order_summaries,"settlement_totals":settlement_totals,
            "reconciliation_counts":recon_counts,"bank_statement_evidence_count":bank_evidence_count,
            "payment_event_verifier":"CONFIGURED" if getattr(self.orders,"payment_verifier",None) is not None else "NOT_CONFIGURED",
            "bank_authenticity":"NOT_VERIFIED","actual_cash_position":"NOT_VERIFIED",
            "revenue_recognition":"NOT_ASSESSED","tax_vat":"UNASSESSED",
            "statutory_accounting":"NOT_CERTIFIED","distributable_profit":"NOT_COMPUTED",
            "cash_movement":"DISABLED","payment_execution":"DISABLED",
            "limitations":[
                "This is a read-only projection of existing canonical ledgers, not a statutory financial statement",
                "Source document hashes and statement references are supplied evidence metadata, not authenticity verification",
                "Settlement and payout references are not proof of bank receipt",
                "No tax/VAT, revenue recognition, profit distribution or cash-position conclusion is made",
                "Whetzy and Founder-personal finances are excluded"
            ]
        }
