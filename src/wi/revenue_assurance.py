"""Evidence-based revenue summaries; no tax opinion, accounting posting or cash movement."""
from __future__ import annotations
from contextlib import closing

import sqlite3
from pathlib import Path
from typing import Any


class RevenueAssuranceError(ValueError):
    """A revenue or cost projection violates the evidence contract."""


class RevenueAssurance:
    """Read-only summary; a settlement row is recorded evidence, not bank verification."""

    MAX_MINOR_UNITS = (1 << 63) - 1
    MAX_COST_ITEMS = 200

    def __init__(self, database: str | Path):
        self.database = str(database)
        if self.database == ":memory:":
            raise ValueError("Revenue assurance requires a file-backed database")

    @classmethod
    def _minor_units(cls, value: Any, field: str, *, allow_zero: bool = True) -> int:
        if (isinstance(value, bool) or not isinstance(value, int)
                or value < (0 if allow_zero else 1) or value > cls.MAX_MINOR_UNITS):
            raise RevenueAssuranceError(
                f"{field} must be a bounded non-negative integer minor-unit amount"
            )
        return value

    @staticmethod
    def _currency(value: Any) -> str:
        if not isinstance(value, str) or len(value) != 3 or not value.isalpha() or not value.isascii():
            raise RevenueAssuranceError("Currency must be a three-letter ISO-style code")
        return value.upper()

    def order_summary(
        self, *, order_id: str, cost_items: list[dict[str, Any]] | None = None,
        _connection: sqlite3.Connection | None = None
    ) -> dict[str, Any]:
        if not isinstance(order_id, str) or not order_id.strip() or len(order_id) > 128:
            raise RevenueAssuranceError("A bounded order identifier is required")
        if cost_items is None:
            cost_items = []
        if not isinstance(cost_items, list) or len(cost_items) > self.MAX_COST_ITEMS:
            raise RevenueAssuranceError("Cost items must be a bounded list")

        if _connection is not None:
            if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
                raise RevenueAssuranceError("Shared order summaries require an active caller transaction")
            row = _connection.execute(
                """SELECT o.currency,o.amount_minor,o.status,
                          s.gross_minor,s.fee_minor,s.net_minor,s.evidence_ref
                   FROM commercial_orders o
                   LEFT JOIN commercial_settlements s ON s.order_id=o.order_id
                   WHERE o.order_id=?""",
                (order_id,),
            ).fetchone()
        else:
            with closing(sqlite3.connect(self.database)) as db, db:
                row = db.execute(
                    """SELECT o.currency,o.amount_minor,o.status,
                              s.gross_minor,s.fee_minor,s.net_minor,s.evidence_ref
                       FROM commercial_orders o
                       LEFT JOIN commercial_settlements s ON s.order_id=o.order_id
                       WHERE o.order_id=?""",
                    (order_id,),
                ).fetchone()
        if row is None:
            raise RevenueAssuranceError("Unknown order")

        currency = self._currency(row[0])
        order_amount = self._minor_units(row[1], "Order amount")
        if not isinstance(row[2], str) or not row[2].strip():
            raise RevenueAssuranceError("Order status is missing")

        total = 0
        refs: list[str] = []
        for item in cost_items:
            if not isinstance(item, dict):
                raise RevenueAssuranceError("Each cost item must be an object")
            amount = self._minor_units(item.get("amount_minor"), "Cost amount")
            if self._currency(item.get("currency")) != currency:
                raise RevenueAssuranceError("Every cost must use the order currency")
            evidence_ref = item.get("evidence_ref")
            if (not isinstance(evidence_ref, str) or not evidence_ref.strip()
                    or len(evidence_ref) > 512):
                raise RevenueAssuranceError("Every cost requires a bounded evidence reference")
            if total > self.MAX_MINOR_UNITS - amount:
                raise RevenueAssuranceError("Aggregated cost exceeds the supported minor-unit range")
            total += amount
            refs.append(evidence_ref.strip())

        settlement_recorded = row[5] is not None
        if settlement_recorded:
            gross = self._minor_units(row[3], "Settlement gross")
            fee = self._minor_units(row[4], "Provider fee")
            net = self._minor_units(row[5], "Settlement net")
            if gross < fee or gross - fee != net:
                raise RevenueAssuranceError("Settlement gross, fee and net do not reconcile")
            settlement_ref = row[6]
            if not isinstance(settlement_ref, str) or not settlement_ref.strip() or len(settlement_ref) > 512:
                raise RevenueAssuranceError("Settlement evidence reference is missing or invalid")
            reconciliation_status = "RECORDED_EVIDENCE_REFERENCE_NOT_INDEPENDENTLY_VERIFIED"
            provisional_contribution = net - total
        else:
            gross = fee = net = None
            settlement_ref = row[6]
            reconciliation_status = "NO_SETTLEMENT_RECORD"
            provisional_contribution = None

        bank_match = {
            "bank_match_recorded": False,
            "bank_match_state": "NO_REVIEWED_STATEMENT_MATCH",
            "bank_statement_review_state": None,
            "accounting_transfer_state": "NOT_LINKED",
            "bank_verified": False,
        }
        if settlement_recorded:
            try:
                if _connection is not None:
                    bank_row = _connection.execute(
                        """SELECT r.match_state,
                                  (SELECT review_state FROM commercial_bank_statement_reviews
                                   WHERE statement_line_id=r.statement_line_id
                                   ORDER BY reviewed_at DESC LIMIT 1),
                                  CASE WHEN EXISTS(
                                      SELECT 1 FROM commercial_settlement_accounting_events e
                                      WHERE e.reconciliation_id=r.reconciliation_id
                                        AND e.event_type='JOURNAL_POSTED')
                                  THEN 'JOURNAL_POSTED'
                                  WHEN EXISTS(
                                      SELECT 1 FROM commercial_settlement_accounting_events e
                                      WHERE e.reconciliation_id=r.reconciliation_id
                                        AND e.event_type='DRAFT_CREATED')
                                  THEN 'DRAFT_CREATED' ELSE 'NOT_LINKED' END
                           FROM commercial_settlement_reconciliations r
                           JOIN commercial_settlements s ON s.settlement_id=r.settlement_id
                           WHERE s.order_id=?""",
                        (order_id,),
                    ).fetchone()
                else:
                    with closing(sqlite3.connect(self.database)) as db, db:
                        bank_row = db.execute(
                            """SELECT r.match_state,
                                      (SELECT review_state FROM commercial_bank_statement_reviews
                                       WHERE statement_line_id=r.statement_line_id
                                       ORDER BY reviewed_at DESC LIMIT 1),
                                      CASE WHEN EXISTS(
                                          SELECT 1 FROM commercial_settlement_accounting_events e
                                          WHERE e.reconciliation_id=r.reconciliation_id
                                            AND e.event_type='JOURNAL_POSTED')
                                      THEN 'JOURNAL_POSTED'
                                      WHEN EXISTS(
                                          SELECT 1 FROM commercial_settlement_accounting_events e
                                          WHERE e.reconciliation_id=r.reconciliation_id
                                            AND e.event_type='DRAFT_CREATED')
                                      THEN 'DRAFT_CREATED' ELSE 'NOT_LINKED' END
                               FROM commercial_settlement_reconciliations r
                               JOIN commercial_settlements s ON s.settlement_id=r.settlement_id
                               WHERE s.order_id=?""",
                            (order_id,),
                        ).fetchone()
                if bank_row is not None:
                    bank_match = {
                        "bank_match_recorded": True,
                        "bank_match_state": bank_row[0],
                        "bank_statement_review_state": bank_row[1],
                        "accounting_transfer_state": bank_row[2],
                        "bank_verified": False,
                    }
            except sqlite3.OperationalError:
                # Older/minimal test and historical databases may not have W5.8 tables yet.
                pass

        return {
            "order_id": order_id,
            "currency": currency,
            "order_amount_minor": order_amount,
            "order_status": row[2],
            "captured_or_settled_gross_minor": gross,
            "provider_fee_minor": fee,
            "reconciled_net_minor": net,
            "settlement_evidence_ref": settlement_ref,
            "settlement_recorded": settlement_recorded,
            "verified_settlement": False,
            "reconciliation_status": reconciliation_status,
            **bank_match,
            "documented_cost_minor": total,
            "provisional_contribution_before_tax_minor": provisional_contribution,
            "cost_evidence_refs": refs,
            "limitations": [
                "Settlement evidence reference is not independently verified",
                "Bank statement reference matching is not proof of bank authenticity",
                "No independently authenticated bank connection or bank verification",
                "No VAT/tax determination",
                "Any payout-transfer journal is not revenue recognition or statutory accounting",
                "No cash-distribution calculation",
            ],
        }
