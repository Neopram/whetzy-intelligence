import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.commercial_orders import CommercialOrderService, OrderIntegrityError, OrderServiceUnavailable


class FakeVerifier:
    def verify(self, *, provider, raw_body, signature, headers):
        if signature != "valid":
            raise ValueError("invalid provider signature")
        return json.loads(raw_body)


class CommercialOrderTests(unittest.TestCase):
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
        self.service=CommercialOrderService(self.db,payment_verifier=FakeVerifier())
        self.order=self.service.create_order(offer_id="of-1",provider="test-provider",
            provider_order_ref="checkout-1",buyer_ref_hash=hashlib.sha256(b"buyer pseudonym").hexdigest())

    def tearDown(self):
        self.tmp.cleanup()

    def event(self,event_ref,event_type,amount=1999):
        body=json.dumps({"provider_event_ref":event_ref,"provider_order_ref":"checkout-1",
            "event_type":event_type,"currency":"EUR","amount_minor":amount}).encode()
        return self.service.receive_payment_event(provider="test-provider",raw_body=body,
            signature="valid",headers={})

    def test_order_requires_approved_offer(self):
        with self.assertRaises(OrderIntegrityError):
            self.service.create_order(offer_id="unknown",provider="x",provider_order_ref="x",
                buyer_ref_hash="a"*64)

    def test_payment_events_are_idempotent(self):
        body=json.dumps({"provider_event_ref":"evt-1","provider_order_ref":"checkout-1",
            "event_type":"PAYMENT_CAPTURED","currency":"EUR","amount_minor":1999}).encode()
        first=self.service.receive_payment_event(provider="test-provider",raw_body=body,
            signature="valid",headers={})
        second=self.service.receive_payment_event(provider="test-provider",raw_body=body,
            signature="valid",headers={})
        self.assertEqual("PAID_UNSETTLED",first["status"])
        self.assertTrue(second["duplicate"])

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
            self.service.reconcile_settlement(order_id=self.order["order_id"],provider="test-provider",
                payout_ref="payout-1",currency="EUR",gross_minor=1999,fee_minor=200,net_minor=1800,
                evidence_ref="payout:evidence")

    def test_settlement_and_fulfillment_are_separate(self):
        self.event("evt-4","PAYMENT_CAPTURED")
        result=self.service.reconcile_settlement(order_id=self.order["order_id"],
            provider="test-provider",payout_ref="payout-1",currency="EUR",
            gross_minor=1999,fee_minor=100,net_minor=1899,evidence_ref="payout:evidence")
        self.assertEqual("SETTLED_RECONCILED",result["status"])
        intent=self.service.prepare_fulfillment_intent(order_id=self.order["order_id"])
        self.assertEqual("PENDING_OWNER_APPROVED_ADAPTER_NOT_DELIVERED",intent["status"])

    def test_buyer_reference_must_be_pseudonymized(self):
        with self.assertRaises(OrderIntegrityError):
            self.service.create_order(offer_id="of-1",provider="test-provider",
                provider_order_ref="checkout-2",buyer_ref_hash="raw-email@example.com")


if __name__ == "__main__":
    unittest.main()
