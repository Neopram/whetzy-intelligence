import hashlib
import json
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from wi.accounting import DoubleEntryBook
from wi.commercial_orders import CommercialOrderService
from wi.commercial_reconciliation import (
    CommercialReconciliationDenied,
    CommercialReconciliationError,
    CommercialSettlementReconciliation,
)
from wi.owner_auth import OwnerSessionAuthority
from wi.ledger import EventLedger
from wi.runtime import AgentPrincipal, SessionAuthority


class FakeVerifier:
    def verify(self, *, provider, raw_body, signature, headers):
        if signature != "valid":
            raise ValueError("invalid signature")
        return json.loads(raw_body)


class CommercialSettlementReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "wi.sqlite"
        with sqlite3.connect(self.database) as db:
            db.executescript("""
                CREATE TABLE commercial_offers(
                    offer_id TEXT,offer_revision INTEGER,asset_id TEXT,version_id TEXT,
                    currency TEXT,amount_minor INTEGER,fulfillment_type TEXT,fulfillment_ref TEXT
                );
                CREATE TABLE commercial_offer_events(offer_id TEXT,event_type TEXT);
                INSERT INTO commercial_offers VALUES(
                    'offer-1',1,'asset-1','version-1','EUR',1999,'NONE','none'
                );
                INSERT INTO commercial_offer_events VALUES(
                    'offer-1','OFFER_APPROVED_FOR_CHANNEL_CONFIGURATION'
                );
            """)
        self.ledger = EventLedger(self.database)
        self.owner_sessions = OwnerSessionAuthority(
            b"o" * 32, self.database, owner_id="FGT",
        )
        self.owner_token = self.owner_sessions.issue()
        self.orders = CommercialOrderService(
            self.database, payment_verifier=FakeVerifier(),
            owner_sessions=self.owner_sessions, owner_id="FGT", ledger=self.ledger,
        )
        buyer_hash=hashlib.sha256(b"pseudonymous-buyer").hexdigest()
        quote=self.orders.create_quote(
            owner_token=self.owner_token,offer_id="offer-1",buyer_ref_hash=buyer_hash,
            source_evidence_ref="quote-request:reconciliation-fixture",source_sha256="9"*64,
            expires_at=(datetime.now(timezone.utc)+timedelta(days=7)).isoformat(),
        )
        self.orders.approve_quote_not_sent(
            owner_token=self.owner_token,quote_id=quote["quote_id"],
            approval_evidence_ref="owner:quote-approval-fixture",
        )
        self.order = self.orders.create_order(
            owner_token=self.owner_token, offer_id="offer-1", provider="test-provider", provider_order_ref="checkout-1",
            buyer_ref_hash=buyer_hash, quote_id=quote["quote_id"],
        )
        body = json.dumps({
            "provider_event_ref": "event-captured-1", "provider_order_ref": "checkout-1",
            "event_type": "PAYMENT_CAPTURED", "currency": "EUR", "amount_minor": 1999,
        }).encode()
        self.orders.receive_payment_event(
            provider="test-provider", raw_body=body, signature="valid", headers={},
        )
        self.settlement = self.orders.reconcile_settlement(
            owner_token=self.owner_token, order_id=self.order["order_id"], provider="test-provider", payout_ref="payout-1",
            currency="EUR", gross_minor=1999, fee_minor=100, net_minor=1899,
            evidence_ref="provider-payout:sha256:" + "a" * 64,
        )
        reviewer = AgentPrincipal(
            "finance-reviewer", "finance-review-v1", ("finance-operations",),
            ("accounting", "review"),
        )
        self.runtime_sessions = SessionAuthority(
            b"r" * 32, [reviewer], database=self.database,
        )
        self.reviewer_token = self.runtime_sessions.issue("finance-reviewer")
        self.book = DoubleEntryBook(self.database)
        self.book.create_account("1000", "Bank", "ASSET")
        self.book.create_account("1100", "Provider clearing", "ASSET")
        self.service = CommercialSettlementReconciliation(
            self.database, accounting=self.book, owner_sessions=self.owner_sessions,
            runtime_sessions=self.runtime_sessions, owner_id="FGT", ledger=self.ledger,
        )

    def test_authenticated_reconciliation_requires_event_ledger(self):
        with self.assertRaisesRegex(ValueError,"canonical EventLedger"):
            CommercialSettlementReconciliation(
                self.database,accounting=self.book,owner_sessions=self.owner_sessions,
                runtime_sessions=self.runtime_sessions,owner_id="FGT",
            )

    def test_complete_commercial_reconciliation_cycle_is_centrally_correlated(self):
        match=self.reviewed_match()
        draft=self.service.prepare_accounting_draft(
            owner_token=self.owner_token,reconciliation_id=match["reconciliation_id"],
            provider_clearing_account_code="1100",
        )
        posted=self.service.post_accounting_draft(
            owner_token=self.owner_token,reconciliation_id=match["reconciliation_id"],
        )
        events=self.ledger.list_events()
        event_types=[event.event_type for event in events]
        expected={
            "COMMERCIAL_QUOTE_CREATED","COMMERCIAL_QUOTE_APPROVED_NOT_SENT",
            "COMMERCIAL_ORDER_CREATED","COMMERCIAL_PAYMENT_EVENT_ACCEPTED",
            "COMMERCIAL_SETTLEMENT_RECORDED","COMMERCIAL_BANK_STATEMENT_LINE_RECORDED",
            "COMMERCIAL_BANK_STATEMENT_LINE_REVIEWED","COMMERCIAL_SETTLEMENT_MATCHED",
            "COMMERCIAL_ACCOUNTING_DRAFT_PREPARED","COMMERCIAL_ACCOUNTING_JOURNAL_POSTED",
        }
        self.assertTrue(expected.issubset(set(event_types)))
        review_event=next(event for event in events
            if event.event_type=="COMMERCIAL_BANK_STATEMENT_LINE_REVIEWED")
        self.assertEqual("finance-reviewer",review_event.actor_id)
        self.assertEqual("finance-review-v1",review_event.actor_version)
        self.assertEqual("commercial",review_event.domain)
        self.assertFalse(draft["revenue_recognition_performed"])
        self.assertFalse(posted["bank_verified"])
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_event_ledger_failure_rolls_back_statement_line(self):
        before=len(self.ledger.list_events())
        with patch.object(self.ledger,"append_in_transaction",
                          side_effect=RuntimeError("injected ledger append failure")):
            with self.assertRaisesRegex(RuntimeError,"ledger append failure"):
                self.record_line()
        with sqlite3.connect(self.database) as db:
            self.assertEqual(0,db.execute(
                "SELECT COUNT(*) FROM commercial_bank_statement_lines"
            ).fetchone()[0])
        self.assertEqual(before,len(self.ledger.list_events()))

    def _revoke_owner_after_preflight(self, token):
        original=self.owner_sessions.verify
        def verify(value,*,_connection=None):
            identity=original(value,_connection=_connection)
            if value==token and _connection is None:
                self.owner_sessions.revoke(value)
            return identity
        return verify

    def _revoke_reviewer_after_preflight(self, token):
        original=self.runtime_sessions.verify
        def verify(value,*,_connection=None):
            result=original(value,_connection=_connection)
            if value==token and _connection is None:
                self.runtime_sessions.revoke_session(value)
            return result
        return verify

    def record_line(self, *, amount=1899, currency="EUR", external_reference="payout-1"):
        booked = (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat()
        return self.service.record_statement_line(
            owner_token=self.owner_token,
            statement_ref="statement:november-2026",
            source_sha256="b" * 64,
            bank_account_ref_hash=hashlib.sha256(b"bank-account-pseudonym").hexdigest(),
            bank_account_code="1000", line_ref="line-" + hashlib.sha256(
                f"{amount}:{currency}:{external_reference}".encode()
            ).hexdigest()[:16], external_reference=external_reference,
            currency=currency, amount_minor=amount, booked_at=booked,
        )

    def reviewed_match(self):
        line = self.record_line()
        review_view=self.service.get_statement_line_for_review(
            agent_token=self.reviewer_token,statement_line_id=line["statement_line_id"],
        )
        self.assertEqual("RECORDED_REFERENCE_AND_METADATA_ONLY",review_view["review_scope"])
        self.assertFalse(review_view["source_bytes_available"])
        self.assertFalse(review_view["external_bank_authenticity_verified"])
        self.service.review_statement_line(
            agent_token=self.reviewer_token, statement_line_id=line["statement_line_id"],
            review_state="APPROVED", rationale_ref="review:source-reference-check-1",
        )
        return self.service.approve_match(
            owner_token=self.owner_token, settlement_id=self.settlement["settlement_id"],
            statement_line_id=line["statement_line_id"],
        )

    def test_constructor_rejects_session_authorities_on_other_databases(self):
        other_database = Path(self.temp.name) / "other.sqlite"
        other_owner = OwnerSessionAuthority(b"x" * 32, other_database, owner_id="FGT")
        with self.assertRaises(ValueError):
            CommercialSettlementReconciliation(
                self.database, accounting=self.book, owner_sessions=other_owner,
                runtime_sessions=self.runtime_sessions, owner_id="FGT",
            )

        other_runtime = SessionAuthority(
            b"y" * 32,
            [AgentPrincipal(
                "finance-reviewer", "finance-review-v1", ("finance-operations",),
                ("accounting", "review"),
            )],
            database=other_database,
        )
        with self.assertRaises(ValueError):
            CommercialSettlementReconciliation(
                self.database, accounting=self.book, owner_sessions=self.owner_sessions,
                runtime_sessions=other_runtime, owner_id="FGT",
            )

    def test_reviewer_revocation_before_statement_evidence_read_is_fenced(self):
        line = self.record_line()
        token = self.runtime_sessions.issue("finance-reviewer")
        with patch.object(
            self.runtime_sessions, "verify",
            side_effect=self._revoke_reviewer_after_preflight(token),
        ):
            with self.assertRaises(CommercialReconciliationDenied):
                self.service.get_statement_line_for_review(
                    agent_token=token, statement_line_id=line["statement_line_id"],
                )

    def test_owner_revocation_before_reconciliation_read_is_fenced(self):
        reconciliation = self.reviewed_match()
        token = self.owner_sessions.issue()
        with patch.object(
            self.owner_sessions, "verify",
            side_effect=self._revoke_owner_after_preflight(token),
        ):
            with self.assertRaises(CommercialReconciliationDenied):
                self.service.get_reconciliation(
                    owner_token=token, reconciliation_id=reconciliation["reconciliation_id"],
                )


    def test_owner_revocation_between_preflight_and_statement_write_is_fenced(self):
        token=self.owner_sessions.issue()
        with patch.object(self.owner_sessions,"verify",side_effect=self._revoke_owner_after_preflight(token)):
            with self.assertRaises(CommercialReconciliationDenied):
                self.service.record_statement_line(owner_token=token,
                    statement_ref="statement:revoked",source_sha256="a"*64,
                    bank_account_ref_hash="b"*64,bank_account_code="1000",
                    line_ref="line-revoked",external_reference="payout-revoked",
                    currency="EUR",amount_minor=1899,
                    booked_at=(datetime.now(timezone.utc)+timedelta(minutes=1)).isoformat())
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM commercial_bank_statement_lines WHERE statement_ref='statement:revoked'").fetchone()[0],0)

    def test_reviewer_revocation_between_preflight_and_review_write_is_fenced(self):
        line=self.record_line()
        token=self.runtime_sessions.issue("finance-reviewer")
        with patch.object(self.runtime_sessions,"verify",side_effect=self._revoke_reviewer_after_preflight(token)):
            with self.assertRaises(CommercialReconciliationDenied):
                self.service.review_statement_line(agent_token=token,
                    statement_line_id=line["statement_line_id"],review_state="APPROVED",
                    rationale_ref="review:revoked")
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM commercial_bank_statement_reviews WHERE statement_line_id=?",
                (line["statement_line_id"],)).fetchone()[0],0)

    def test_owner_revocation_between_preflight_and_match_write_is_fenced(self):
        line=self.record_line()
        self.service.review_statement_line(agent_token=self.reviewer_token,
            statement_line_id=line["statement_line_id"],review_state="APPROVED",
            rationale_ref="review:approved")
        token=self.owner_sessions.issue()
        with patch.object(self.owner_sessions,"verify",side_effect=self._revoke_owner_after_preflight(token)):
            with self.assertRaises(CommercialReconciliationDenied):
                self.service.approve_match(owner_token=token,
                    settlement_id=self.settlement["settlement_id"],
                    statement_line_id=line["statement_line_id"])
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM commercial_settlement_reconciliations").fetchone()[0],0)

    def test_owner_revocation_between_preflight_and_accounting_draft_is_fenced(self):
        reconciliation=self.reviewed_match()
        token=self.owner_sessions.issue()
        with patch.object(self.owner_sessions,"verify",side_effect=self._revoke_owner_after_preflight(token)):
            with self.assertRaises(CommercialReconciliationDenied):
                self.service.prepare_accounting_draft(owner_token=token,
                    reconciliation_id=reconciliation["reconciliation_id"],
                    provider_clearing_account_code="1100")
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM commercial_settlement_accounting_drafts").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM journal_entries WHERE idempotency_key=?",
                (f"commercial-payout-transfer:{self.settlement['settlement_id']}",)).fetchone()[0],0)

    def test_owner_revocation_between_preflight_and_accounting_posting_is_fenced(self):
        reconciliation=self.reviewed_match()
        draft=self.service.prepare_accounting_draft(owner_token=self.owner_token,
            reconciliation_id=reconciliation["reconciliation_id"],
            provider_clearing_account_code="1100")
        token=self.owner_sessions.issue()
        with patch.object(self.owner_sessions,"verify",side_effect=self._revoke_owner_after_preflight(token)):
            with self.assertRaises(CommercialReconciliationDenied):
                self.service.post_accounting_draft(owner_token=token,
                    reconciliation_id=reconciliation["reconciliation_id"])
        self.assertEqual(self.book.get_journal(draft["journal_entry_id"])["status"],"DRAFT")
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("""SELECT COUNT(*) FROM commercial_settlement_accounting_events
                WHERE reconciliation_id=? AND event_type='JOURNAL_POSTED'""",
                (reconciliation["reconciliation_id"],)).fetchone()[0],0)

    def test_reviewed_exact_match_is_explicitly_not_bank_verified(self):
        line = self.record_line()
        with self.assertRaises(CommercialReconciliationError):
            self.service.approve_match(
                owner_token=self.owner_token, settlement_id=self.settlement["settlement_id"],
                statement_line_id=line["statement_line_id"],
            )
        self.service.review_statement_line(
            agent_token=self.reviewer_token, statement_line_id=line["statement_line_id"],
            review_state="APPROVED", rationale_ref="review:source-reference-check-1",
        )
        result = self.service.approve_match(
            owner_token=self.owner_token, settlement_id=self.settlement["settlement_id"],
            statement_line_id=line["statement_line_id"],
        )
        self.assertEqual(
            result["status"], "OWNER_MATCHED_TO_REVIEWED_REFERENCE_NOT_BANK_VERIFIED",
        )
        self.assertFalse(result["bank_verified"])

    def test_amount_currency_and_payout_reference_must_all_match(self):
        for kwargs in (
            {"amount": 1898},
            {"currency": "USD"},
            {"external_reference": "different-payout"},
        ):
            with self.subTest(kwargs=kwargs):
                line = self.record_line(**kwargs)
                self.service.review_statement_line(
                    agent_token=self.reviewer_token, statement_line_id=line["statement_line_id"],
                    review_state="APPROVED", rationale_ref="review:exact-match-check",
                )
                with self.assertRaises(CommercialReconciliationError):
                    self.service.approve_match(
                        owner_token=self.owner_token, settlement_id=self.settlement["settlement_id"],
                        statement_line_id=line["statement_line_id"],
                    )

    def test_non_owner_cannot_record_or_approve_statement_matches(self):
        with self.assertRaises(CommercialReconciliationDenied):
            self.service.record_statement_line(
                owner_token=self.reviewer_token, statement_ref="s", source_sha256="b" * 64,
                bank_account_ref_hash="c" * 64, bank_account_code="1000",
                line_ref="l", external_reference="payout-1",
                currency="EUR", amount_minor=1899,
                booked_at=datetime.now(timezone.utc).isoformat(),
            )

    def test_review_requires_independent_qualified_runtime_agent(self):
        line = self.record_line()
        with self.assertRaises(CommercialReconciliationDenied):
            self.service.review_statement_line(
                agent_token=self.owner_token, statement_line_id=line["statement_line_id"],
                review_state="APPROVED", rationale_ref="review:1",
            )

    def test_statement_evidence_and_reviews_are_immutable(self):
        line = self.record_line()
        self.service.review_statement_line(
            agent_token=self.reviewer_token, statement_line_id=line["statement_line_id"],
            review_state="APPROVED", rationale_ref="review:1",
        )
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(
                    "UPDATE commercial_bank_statement_lines SET amount_minor=1 WHERE statement_line_id=?",
                    (line["statement_line_id"],),
                )
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute(
                    "DELETE FROM commercial_bank_statement_reviews WHERE statement_line_id=?",
                    (line["statement_line_id"],),
                )

    def test_accounting_draft_reads_journal_from_the_caller_transaction(self):
        match = self.reviewed_match()
        original = self.book.get_journal

        def require_shared_transaction(entry_id, *, _connection=None):
            self.assertIsNotNone(_connection)
            self.assertTrue(_connection.in_transaction)
            return original(entry_id, _connection=_connection)

        with patch.object(self.book, "get_journal", side_effect=require_shared_transaction):
            draft = self.service.prepare_accounting_draft(
                owner_token=self.owner_token,
                reconciliation_id=match["reconciliation_id"],
                provider_clearing_account_code="1100",
            )
        self.assertEqual(draft["journal_status"], "DRAFT")

    def test_accounting_bridge_creates_and_owner_posts_only_payout_transfer(self):
        match = self.reviewed_match()
        draft = self.service.prepare_accounting_draft(
            owner_token=self.owner_token, reconciliation_id=match["reconciliation_id"],
            provider_clearing_account_code="1100",
        )
        self.assertEqual(draft["journal_status"], "DRAFT")
        self.assertFalse(draft["revenue_recognition_performed"])
        journal = self.book.get_journal(draft["journal_entry_id"])
        self.assertEqual(
            {(line["account_code"], line["side"], line["amount_minor"]) for line in journal["lines"]},
            {("1000", "DEBIT", 1899), ("1100", "CREDIT", 1899)},
        )
        posted = self.service.post_accounting_draft(
            owner_token=self.owner_token, reconciliation_id=match["reconciliation_id"],
        )
        self.assertEqual(posted["journal_status"], "POSTED")
        self.assertFalse(posted["bank_verified"])
        self.assertFalse(posted["revenue_recognition_performed"])
        again = self.service.post_accounting_draft(
            owner_token=self.owner_token, reconciliation_id=match["reconciliation_id"],
        )
        self.assertEqual(again["journal_entry_id"], draft["journal_entry_id"])

    def test_posting_rejects_mutated_draft_account_mapping(self):
        match = self.reviewed_match()
        draft = self.service.prepare_accounting_draft(
            owner_token=self.owner_token, reconciliation_id=match["reconciliation_id"],
            provider_clearing_account_code="1100",
        )
        with sqlite3.connect(self.database) as db:
            db.execute("""UPDATE journal_lines SET account_code='1100'
                WHERE entry_id=? AND side='DEBIT'""", (draft["journal_entry_id"],))
        with self.assertRaises(CommercialReconciliationError):
            self.service.post_accounting_draft(
                owner_token=self.owner_token, reconciliation_id=match["reconciliation_id"],
            )

    def test_accounting_draft_requires_distinct_active_asset_accounts(self):
        match = self.reviewed_match()
        with self.assertRaises(CommercialReconciliationError):
            self.service.prepare_accounting_draft(
                owner_token=self.owner_token, reconciliation_id=match["reconciliation_id"],
                provider_clearing_account_code="1000",
            )

    def test_invalid_timezone_and_unhashed_bank_identity_are_rejected(self):
        with self.assertRaises(CommercialReconciliationError):
            self.service.record_statement_line(
                owner_token=self.owner_token, statement_ref="s", source_sha256="b" * 64,
                bank_account_ref_hash="raw-bank-account", bank_account_code="1000", line_ref="l",
                external_reference="payout-1", currency="EUR", amount_minor=1899,
                booked_at="2026-11-25T12:00:00",
            )


if __name__ == "__main__":
    unittest.main()
