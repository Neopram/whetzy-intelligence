import hashlib
import json
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from wi.commercial_orders import CommercialOrderService, OrderIntegrityError, OrderServiceUnavailable
from wi.owner_auth import OwnerSessionAuthority
from wi.ledger import EventLedger


class FakeVerifier:
    def verify(self, *, provider, raw_body, signature, headers):
        if signature != "valid":
            raise ValueError("invalid provider signature")
        return json.loads(raw_body)


class CommercialOrderTests(unittest.TestCase):
    def test_rejects_private_in_memory_database(self):
        with self.assertRaisesRegex(ValueError, "file-backed"):
            CommercialOrderService(":memory:", payment_verifier=FakeVerifier())

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=str(Path(self.tmp.name)/"wi.sqlite")
        with sqlite3.connect(self.db) as db:
            db.executescript("""
            CREATE TABLE commercial_offers(offer_id TEXT,offer_revision INTEGER,asset_id TEXT,
                version_id TEXT,currency TEXT,amount_minor INTEGER,fulfillment_type TEXT,fulfillment_ref TEXT);
            CREATE TABLE commercial_offer_events(offer_id TEXT,event_type TEXT);
            INSERT INTO commercial_offers VALUES('of-1',1,'asset-1','pv-1','EUR',1999,'DOWNLOAD','artifact:1');
            INSERT INTO commercial_offer_events VALUES('of-1','OFFER_APPROVED_FOR_CHANNEL_CONFIGURATION');
            """)
        self.ledger=EventLedger(self.db)
        self.owner_sessions=OwnerSessionAuthority(b"o"*32,self.db,owner_id="FGT")
        self.owner_token=self.owner_sessions.issue()
        self.service=CommercialOrderService(self.db,payment_verifier=FakeVerifier(),
            owner_sessions=self.owner_sessions,owner_id="FGT",ledger=self.ledger)
        self.buyer_hash=hashlib.sha256(b"buyer pseudonym").hexdigest()
        self.quote=self.service.create_quote(owner_token=self.owner_token,offer_id="of-1",
            buyer_ref_hash=self.buyer_hash,source_evidence_ref="quote-request:1",source_sha256="b"*64,
            expires_at=(datetime.now(timezone.utc)+timedelta(days=7)).isoformat())
        self.service.approve_quote_not_sent(owner_token=self.owner_token,quote_id=self.quote["quote_id"],
            approval_evidence_ref="owner:quote-approval")
        self.order=self.service.create_order(owner_token=self.owner_token,offer_id="of-1",provider="test-provider",
            provider_order_ref="checkout-1",buyer_ref_hash=self.buyer_hash,quote_id=self.quote["quote_id"])

    def test_authenticated_order_service_requires_event_ledger(self):
        with self.assertRaisesRegex(ValueError,"canonical EventLedger"):
            CommercialOrderService(self.db,payment_verifier=FakeVerifier(),
                owner_sessions=self.owner_sessions,owner_id="FGT")

    def test_owner_commercial_mutations_project_allowlisted_events(self):
        events=self.ledger.list_events()
        event_types=[event.event_type for event in events]
        self.assertIn("COMMERCIAL_QUOTE_CREATED",event_types)
        self.assertIn("COMMERCIAL_QUOTE_APPROVED_NOT_SENT",event_types)
        self.assertIn("COMMERCIAL_ORDER_CREATED",event_types)
        quote_event=next(event for event in events if event.event_type=="COMMERCIAL_QUOTE_CREATED")
        self.assertEqual("commercial",quote_event.domain)
        self.assertEqual(self.quote["quote_id"],quote_event.aggregate_id)
        self.assertNotIn("buyer_ref_hash",quote_event.payload)
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_refund_dispute_and_chargeback_are_blocked_after_fulfillment_is_pending(self):
        self.event("capture-before-fulfillment", "PAYMENT_CAPTURED")
        self.service.reconcile_settlement(
            owner_token=self.owner_token, order_id=self.order["order_id"],
            provider="test-provider", payout_ref="payout-before-fulfillment",
            currency="EUR", gross_minor=1999, fee_minor=100, net_minor=1899,
            evidence_ref="payout:evidence",
        )
        self.service.prepare_fulfillment_intent(
            owner_token=self.owner_token, order_id=self.order["order_id"],
        )
        for event_type in ("PAYMENT_REFUNDED", "PAYMENT_DISPUTED", "CHARGEBACK_OPENED"):
            with self.subTest(event_type=event_type):
                with self.assertRaises(OrderIntegrityError):
                    self.event("post-fulfillment-" + event_type.lower(), event_type)
        with sqlite3.connect(self.db) as db:
            status = db.execute(
                "SELECT status FROM commercial_orders WHERE order_id=?",
                (self.order["order_id"],),
            ).fetchone()[0]
            self.assertEqual("FULFILLMENT_PENDING", status)
            self.assertEqual(0, db.execute(
                "SELECT COUNT(*) FROM commercial_payment_events "
                "WHERE provider_event_ref LIKE 'post-fulfillment-%'"
            ).fetchone()[0])

    def test_payment_event_projection_is_idempotent_for_verified_provider_replay(self):
        first=self.event("ledger-payment-1","PAYMENT_CAPTURED")
        count_before=len([event for event in self.ledger.list_events()
                          if event.event_type=="COMMERCIAL_PAYMENT_EVENT_ACCEPTED"])
        retry=self.event("ledger-payment-1","PAYMENT_CAPTURED")
        count_after=len([event for event in self.ledger.list_events()
                         if event.event_type=="COMMERCIAL_PAYMENT_EVENT_ACCEPTED"])
        self.assertFalse(first["duplicate"])
        self.assertTrue(retry["duplicate"])
        self.assertEqual(1,count_before)
        self.assertEqual(count_before,count_after)

    def test_event_ledger_failure_rolls_back_quote_mutation(self):
        before=len(self.ledger.list_events())
        with patch.object(self.ledger,"append_in_transaction",
                          side_effect=RuntimeError("injected ledger append failure")):
            with self.assertRaisesRegex(RuntimeError,"ledger append failure"):
                self.service.create_quote(owner_token=self.owner_token,offer_id="of-1",
                    buyer_ref_hash=self.buyer_hash,source_evidence_ref="rollback:test",
                    source_sha256="c"*64,
                    expires_at=(datetime.now(timezone.utc)+timedelta(days=7)).isoformat())
        with sqlite3.connect(self.db) as db:
            self.assertEqual(0,db.execute(
                "SELECT COUNT(*) FROM commercial_quotes WHERE source_evidence_ref='rollback:test'"
            ).fetchone()[0])
        self.assertEqual(before,len(self.ledger.list_events()))

    def tearDown(self):
        self.tmp.cleanup()

    def event(self,event_ref,event_type,amount=1999):
        body=json.dumps({"provider_event_ref":event_ref,"provider_order_ref":"checkout-1",
            "event_type":event_type,"currency":"EUR","amount_minor":amount}).encode()
        return self.service.receive_payment_event(provider="test-provider",raw_body=body,
            signature="valid",headers={})

    def test_owner_revocation_is_checked_inside_commercial_order_operations(self):
        self.owner_sessions.revoke(self.owner_token)
        with self.assertRaises(OrderServiceUnavailable):
            self.service.list_orders(owner_token=self.owner_token)
        with self.assertRaises(OrderServiceUnavailable):
            self.service.list_quotes(owner_token=self.owner_token)
        with self.assertRaises(OrderServiceUnavailable):
            self.service.create_quote(owner_token=self.owner_token,offer_id="of-1",
                buyer_ref_hash=self.buyer_hash,source_evidence_ref="quote:revoked",
                source_sha256="a"*64,expires_at=(datetime.now(timezone.utc)+timedelta(days=1)).isoformat())
        with self.assertRaises(OrderServiceUnavailable):
            self.service.reconcile_settlement(owner_token=self.owner_token,order_id=self.order["order_id"],
                provider="test-provider",payout_ref="payout:revoked",currency="EUR",
                gross_minor=1999,fee_minor=100,net_minor=1899,evidence_ref="payout:revoked")

    def test_owner_authority_must_share_commercial_order_database(self):
        other_db=str(Path(self.tmp.name)/"other.sqlite")
        other=OwnerSessionAuthority(b"x"*32,other_db,owner_id="FGT")
        with self.assertRaises(ValueError):
            CommercialOrderService(self.db,owner_sessions=other,owner_id="FGT")

    def test_quote_is_immutable_owner_approved_not_sent_and_bound_to_order(self):
        quote=self.service.create_quote(
            owner_token=self.owner_token,offer_id="of-1",
            buyer_ref_hash=hashlib.sha256(b"quote-buyer").hexdigest(),
            source_evidence_ref="quote-request:evidence-1",source_sha256="b"*64,
            expires_at=(datetime.now(timezone.utc)+timedelta(days=7)).isoformat(),
        )
        self.assertEqual("DRAFT_NOT_SENT",quote["status"])
        self.assertFalse(quote["external_contact_performed"])
        approved=self.service.approve_quote_not_sent(
            owner_token=self.owner_token,quote_id=quote["quote_id"],
            approval_evidence_ref="owner:quote-approval-1",
        )
        self.assertEqual("OWNER_APPROVED_NOT_SENT",approved["status"])
        order=self.service.create_order(
            owner_token=self.owner_token,offer_id="of-1",provider="test-provider",
            provider_order_ref="checkout-from-quote",
            buyer_ref_hash=quote["buyer_ref_hash"],quote_id=quote["quote_id"],
        )
        self.assertEqual(quote["quote_id"],order["quote_id"])
        with sqlite3.connect(self.db) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE commercial_quotes SET amount_minor=1 WHERE quote_id=?",
                    (quote["quote_id"],))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE commercial_orders SET quote_id='quote-rewritten' WHERE order_id=?",
                    (order["order_id"],))

    def test_quote_expiry_and_unapproved_quote_block_order(self):
        expired=self.service.create_quote(
            owner_token=self.owner_token,offer_id="of-1",
            buyer_ref_hash="c"*64,source_evidence_ref="quote:evidence",
            source_sha256="d"*64,
            expires_at=(datetime.now(timezone.utc)+timedelta(seconds=2)).isoformat(),
        )
        # The quote remains a draft until explicit FGT approval.
        with self.assertRaises(OrderIntegrityError):
            self.service.create_order(
                owner_token=self.owner_token,offer_id="of-1",provider="test-provider",
                provider_order_ref="checkout-unapproved",buyer_ref_hash="c"*64,
                quote_id=expired["quote_id"],
            )
        with self.assertRaises(OrderIntegrityError):
            self.service.create_quote(
                owner_token=self.owner_token,offer_id="of-1",buyer_ref_hash="e"*64,
                source_evidence_ref="quote:expired",source_sha256="f"*64,
                expires_at="2020-01-01T00:00:00+00:00",
            )

    def test_order_creation_and_payout_recording_require_owner_session(self):
        unbound=CommercialOrderService(self.db,payment_verifier=FakeVerifier(),ledger=self.ledger)
        with self.assertRaises(OrderServiceUnavailable):
            unbound.create_order(owner_token="missing",offer_id="of-1",provider="test-provider",
                provider_order_ref="checkout-unbound",buyer_ref_hash="a"*64,quote_id="quote-invalid")
        with self.assertRaises(OrderServiceUnavailable):
            self.service.reconcile_settlement(owner_token="invalid",order_id=self.order["order_id"],
                provider="test-provider",payout_ref="payout-invalid",currency="EUR",
                gross_minor=1999,fee_minor=100,net_minor=1899,evidence_ref="payout:evidence")

    def test_order_without_quote_is_rejected(self):
        with self.assertRaises(OrderIntegrityError):
            self.service.create_order(
                owner_token=self.owner_token,offer_id="of-1",provider="test-provider",
                provider_order_ref="checkout-without-quote",buyer_ref_hash=self.buyer_hash,
                quote_id="",
            )

    def test_order_requires_approved_offer(self):
        with self.assertRaises(OrderIntegrityError):
            self.service.create_order(owner_token=self.owner_token,offer_id="unknown",provider="x",provider_order_ref="x",
                buyer_ref_hash="a"*64,quote_id=self.quote["quote_id"])

    def test_payment_event_payload_is_allowlisted_and_extra_secrets_are_not_persisted(self):
        body=json.dumps({
            "provider_event_ref":"evt-private-fields",
            "provider_order_ref":"checkout-1",
            "event_type":"PAYMENT_CAPTURED",
            "currency":"EUR",
            "amount_minor":1999,
            "customer_email":"person@example.invalid",
            "access_token":"sensitive-provider-token",
            "opaque_metadata":{"customer_name":"Private Name"},
        }).encode()
        self.service.receive_payment_event(provider="test-provider",raw_body=body,
            signature="valid",headers={})
        with sqlite3.connect(self.db) as db:
            payload=db.execute(
                "SELECT payload_json FROM commercial_payment_events WHERE provider_event_ref=?",
                ("evt-private-fields",),
            ).fetchone()[0]
        stored=json.loads(payload)
        self.assertEqual(set(stored),{
            "provider_event_ref","provider_order_ref","event_type","currency","amount_minor"
        })
        self.assertNotIn("person@example.invalid",payload)
        self.assertNotIn("sensitive-provider-token",payload)
        self.assertNotIn("Private Name",payload)

    def test_payment_event_identifiers_are_bounded_and_canonical(self):
        body=json.dumps({
            "provider_event_ref":" "+("x"*512),
            "provider_order_ref":"checkout-1",
            "event_type":"PAYMENT_CAPTURED",
            "currency":"EUR",
            "amount_minor":1999,
        }).encode()
        with self.assertRaises(OrderIntegrityError):
            self.service.receive_payment_event(provider="test-provider",raw_body=body,
                signature="valid",headers={})
        with self.assertRaises(OrderIntegrityError):
            self.service.receive_payment_event(provider=" test-provider ",raw_body=json.dumps({
                "provider_event_ref":"evt-canonical","provider_order_ref":"checkout-1",
                "event_type":"PAYMENT_CAPTURED","currency":"EUR","amount_minor":1999
            }).encode(),signature="valid",headers={})

    def test_payment_events_are_idempotent(self):
        body=json.dumps({"provider_event_ref":"evt-1","provider_order_ref":"checkout-1",
            "event_type":"PAYMENT_CAPTURED","currency":"EUR","amount_minor":1999}).encode()
        first=self.service.receive_payment_event(provider="test-provider",raw_body=body,
            signature="valid",headers={})
        second=self.service.receive_payment_event(provider="test-provider",raw_body=body,
            signature="valid",headers={})
        self.assertEqual("PAID_UNSETTLED",first["status"])
        self.assertTrue(second["duplicate"])

    def test_payment_event_replay_must_match_canonical_payload_as_well_as_raw_digest(self):
        raw_body = json.dumps({
            "provider_event_ref": "evt-canonical-replay",
            "provider_order_ref": "checkout-1",
            "event_type": "PAYMENT_CAPTURED",
            "currency": "EUR",
            "amount_minor": 1999,
        }).encode()

        class ChangingVerifier:
            def __init__(self):
                self.calls = 0

            def verify(self, *, provider, raw_body, signature, headers):
                self.calls += 1
                event = json.loads(raw_body)
                if self.calls == 2:
                    event["event_type"] = "PAYMENT_AUTHORIZED"
                return event

        self.service.payment_verifier = ChangingVerifier()
        first = self.service.receive_payment_event(
            provider="test-provider", raw_body=raw_body, signature="valid", headers={}
        )
        with self.assertRaisesRegex(OrderIntegrityError, "canonical payload"):
            self.service.receive_payment_event(
                provider="test-provider", raw_body=raw_body, signature="valid", headers={}
            )
        self.assertEqual("PAID_UNSETTLED", first["status"])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(1, db.execute(
                "SELECT COUNT(*) FROM commercial_payment_events WHERE provider_event_ref=?",
                ("evt-canonical-replay",),
            ).fetchone()[0])

    def test_payment_amount_mismatch_rejected(self):
        with self.assertRaises(OrderIntegrityError):
            self.event("evt-2","PAYMENT_CAPTURED",amount=2000)

    def test_missing_verifier_fails_closed(self):
        service=CommercialOrderService(self.db)
        with self.assertRaises(OrderServiceUnavailable):
            service.receive_payment_event(provider="x",raw_body=b"{}",signature="x",headers={})

    def test_settlement_requires_gross_fee_net_identity(self):
        self.event("evt-3","PAYMENT_CAPTURED")
        with self.assertRaises(OrderIntegrityError):
            self.service.reconcile_settlement(owner_token=self.owner_token,order_id=self.order["order_id"],provider="test-provider",
                payout_ref="payout-1",currency="EUR",gross_minor=1999,fee_minor=200,net_minor=1800,
                evidence_ref="payout:evidence")

    def test_settlement_and_fulfillment_are_separate(self):
        self.event("evt-4","PAYMENT_CAPTURED")
        result=self.service.reconcile_settlement(owner_token=self.owner_token,order_id=self.order["order_id"],
            provider="test-provider",payout_ref="payout-1",currency="EUR",
            gross_minor=1999,fee_minor=100,net_minor=1899,evidence_ref="payout:evidence")
        self.assertEqual("PAYOUT_EVIDENCE_RECORDED_NOT_BANK_VERIFIED",result["status"])
        self.assertFalse(result["bank_verified"])
        duplicate=self.service.reconcile_settlement(owner_token=self.owner_token,order_id=self.order["order_id"],
            provider="test-provider",payout_ref="payout-1",currency="EUR",
            gross_minor=1999,fee_minor=100,net_minor=1899,evidence_ref="payout:evidence")
        self.assertTrue(duplicate["duplicate"])
        self.assertEqual(result["settlement_id"],duplicate["settlement_id"])
        with self.assertRaisesRegex(OrderIntegrityError,"different settlement content"):
            self.service.reconcile_settlement(owner_token=self.owner_token,order_id=self.order["order_id"],
                provider="test-provider",payout_ref="payout-1",currency="EUR",
                gross_minor=1999,fee_minor=100,net_minor=1899,evidence_ref="payout:altered")
        with sqlite3.connect(self.db) as db:
            self.assertEqual(1,db.execute(
                "SELECT COUNT(*) FROM commercial_settlements WHERE order_id=?",
                (self.order["order_id"],),
            ).fetchone()[0])
        intent=self.service.prepare_fulfillment_intent(owner_token=self.owner_token,order_id=self.order["order_id"])
        self.assertEqual("PENDING_OWNER_APPROVED_ADAPTER_NOT_DELIVERED",intent["status"])


    def test_fulfillment_intent_retry_recovers_same_pending_intent(self):
        self.event("evt-fulfillment-retry","PAYMENT_CAPTURED")
        self.service.reconcile_settlement(owner_token=self.owner_token,order_id=self.order["order_id"],
            provider="test-provider",payout_ref="payout-fulfillment-retry",currency="EUR",
            gross_minor=1999,fee_minor=100,net_minor=1899,evidence_ref="payout:fulfillment-retry")
        first=self.service.prepare_fulfillment_intent(
            owner_token=self.owner_token,order_id=self.order["order_id"])
        retry=self.service.prepare_fulfillment_intent(
            owner_token=self.owner_token,order_id=self.order["order_id"])
        self.assertEqual("PENDING_OWNER_APPROVED_ADAPTER_NOT_DELIVERED",first["status"])
        self.assertFalse(first["duplicate"])
        self.assertTrue(retry["duplicate"])
        self.assertEqual(first["intent_id"],retry["intent_id"])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(1,db.execute(
                "SELECT COUNT(*) FROM commercial_fulfillment_intents WHERE order_id=?",
                (self.order["order_id"],),
            ).fetchone()[0])

    def test_buyer_reference_must_be_pseudonymized(self):
        with self.assertRaises(OrderIntegrityError):
            self.service.create_order(owner_token=self.owner_token,offer_id="of-1",provider="test-provider",
                provider_order_ref="checkout-2",buyer_ref_hash="raw-email@example.com",quote_id=self.quote["quote_id"])


if __name__ == "__main__":
    unittest.main()
