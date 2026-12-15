import hashlib,json,sqlite3,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.subscription_operations import SubscriptionOperations,SubscriptionError,SubscriptionUnavailable
from wi.owner_auth import OwnerSessionAuthority
class Owner:
 def __init__(self,database):
  self.database=str(Path(database).resolve());self.revoked=False
 def verify(self,t,*,_connection=None):
  if _connection is None or not _connection.in_transaction:
   raise AssertionError("Owner session must be verified inside the subscription transaction")
  if t!="owner" or self.revoked: raise PermissionError("bad or revoked Owner session")
  return SimpleNamespace(owner_id="FGT")
class Verify:
 def verify(self,*,provider,raw_body,signature,headers):
  if signature!="valid": raise ValueError("bad signature")
  return json.loads(raw_body)
class SubscriptionTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
  with sqlite3.connect(self.db) as d:
   d.executescript("""
   CREATE TABLE commercial_orders(order_id TEXT,provider TEXT,offer_id TEXT,currency TEXT,amount_minor INTEGER,status TEXT);
   CREATE TABLE commercial_offers(offer_id TEXT,billing_interval TEXT);
   INSERT INTO commercial_orders VALUES('ord-1','provider','of-1','EUR',1200,'SETTLED');
   INSERT INTO commercial_offers VALUES('of-1','MONTHLY');
   """)
  self.owner=Owner(self.db)
  with sqlite3.connect(self.db) as d:
   d.execute("INSERT INTO commercial_orders VALUES(?,?,?,?,?,?)",("ord-2","provider","of-1","EUR",1200,"SETTLED"))
  self.s=SubscriptionOperations(self.db,owner_sessions=self.owner,owner_id="FGT",event_verifier=Verify())
  self.sub=self.s.register_from_settled_order(owner_session="owner",order_id="ord-1",provider_subscription_ref="ps-1",current_period_end="2026-12-24")
 def tearDown(self): self.tmp.cleanup()
 def event(self,ref,kind):
  body=json.dumps({"provider_event_ref":ref,"provider_subscription_ref":"ps-1","event_type":kind,"currency":"EUR","amount_minor":1200}).encode()
  return self.s.receive_event(provider="provider",raw_body=body,signature="valid",headers={})
 def test_verified_activation_and_replay(self):
  self.assertEqual("ACTIVE",self.event("e1","SUBSCRIPTION_ACTIVATED")["status"])
  self.assertTrue(self.event("e1","SUBSCRIPTION_ACTIVATED")["duplicate"])
 def test_provider_event_payload_is_allowlisted_and_extra_secrets_are_not_persisted(self):
  raw=json.dumps({
   "provider_event_ref":"e-private",
   "provider_subscription_ref":"ps-1",
   "event_type":"SUBSCRIPTION_ACTIVATED",
   "currency":"EUR",
   "amount_minor":1200,
   "customer_email":"private-customer@example.invalid",
   "access_token":"provider-secret-must-not-persist",
   "opaque_provider_metadata":{"authorization":"bearer-secret"},
  }).encode()
  self.s.receive_event(provider="provider",raw_body=raw,signature="valid",headers={})
  with sqlite3.connect(self.db) as d:
   row=d.execute("SELECT payload_sha256,payload_json FROM subscription_events WHERE provider_event_ref='e-private'").fetchone()
  self.assertEqual(hashlib.sha256(raw).hexdigest(),row[0])
  payload=json.loads(row[1])
  self.assertEqual({
   "provider_event_ref","provider_subscription_ref","event_type","currency","amount_minor"
  },set(payload))
  self.assertEqual("e-private",payload["provider_event_ref"])
  self.assertNotIn("private-customer@example.invalid",row[1])
  self.assertNotIn("provider-secret-must-not-persist",row[1])
  self.assertNotIn("bearer-secret",row[1])

 def test_subscription_event_canonical_identifiers_and_integer_bounds(self):
  base={
   "provider_event_ref":"e-invalid",
   "provider_subscription_ref":"ps-1",
   "event_type":"SUBSCRIPTION_ACTIVATED",
   "currency":"EUR",
   "amount_minor":1200,
  }
  invalid=[
   base|{"provider_event_ref":" e-invalid"},
   base|{"provider_subscription_ref":"ps-1\n"},
   base|{"currency":"eur"},
   base|{"amount_minor":True},
   base|{"amount_minor":(1<<63)},
  ]
  for index,event in enumerate(invalid):
   with self.subTest(index=index):
    raw=json.dumps(event).encode()
    with self.assertRaises(SubscriptionError):
     self.s.receive_event(provider="provider",raw_body=raw,signature="valid",headers={})

 def test_failed_renewal_then_recovery(self):
  self.event("e2","SUBSCRIPTION_ACTIVATED");self.assertEqual("PAST_DUE",self.event("e3","PAYMENT_FAILED")["status"])
  self.assertEqual("ACTIVE",self.event("e4","RENEWAL_PAID")["status"])
 def test_cancellation_is_only_a_recorded_request(self):
  self.event("e5","SUBSCRIPTION_ACTIVATED")
  result=self.s.request_cancellation(owner_session="owner",subscription_id=self.sub["subscription_id"],owner_decision_ref="owner:decision")
  self.assertIn("NOT_SENT",result["status"])
  with sqlite3.connect(self.db) as d:
   row=d.execute("SELECT owner_id,decision_type,evidence_ref,payload_sha256 FROM subscription_owner_decisions WHERE decision_id=?",
    (result["decision_id"],)).fetchone()
  self.assertEqual(row[:3],("FGT","CANCEL_AT_PERIOD_END_REQUESTED","owner:decision"))
  self.assertEqual(len(row[3]),64)
  with sqlite3.connect(self.db) as d:
   with self.assertRaises(sqlite3.IntegrityError):
    d.execute("UPDATE subscription_owner_decisions SET evidence_ref='tampered' WHERE decision_id=?",(result["decision_id"],))
   with self.assertRaises(sqlite3.IntegrityError):
    d.execute("DELETE FROM subscription_owner_decisions WHERE decision_id=?",(result["decision_id"],))
 def test_owner_decision_integrity_verifier_accepts_valid_evidence(self):
  self.event("e-integrity","SUBSCRIPTION_ACTIVATED")
  result=self.s.request_cancellation(owner_session="owner",subscription_id=self.sub["subscription_id"],owner_decision_ref="owner:integrity")
  report=self.s.verify_owner_decisions()
  self.assertEqual(report,{"valid":True,"checked":1,"first_invalid_decision_id":None})
 def test_owner_decision_integrity_verifier_detects_digest_tampering(self):
  self.event("e-integrity-tamper","SUBSCRIPTION_ACTIVATED")
  result=self.s.request_cancellation(owner_session="owner",subscription_id=self.sub["subscription_id"],owner_decision_ref="owner:integrity")
  with sqlite3.connect(self.db) as d:
   d.execute("DROP TRIGGER subscription_owner_decisions_no_update")
   d.execute("UPDATE subscription_owner_decisions SET evidence_ref='tampered' WHERE decision_id=?",(result["decision_id"],))
  report=self.s.verify_owner_decisions()
  self.assertFalse(report["valid"])
  self.assertEqual(report["checked"],0)
  self.assertEqual(report["first_invalid_decision_id"],result["decision_id"])
 def test_missing_verifier_fails_closed(self):
  with self.assertRaises(SubscriptionUnavailable):
   SubscriptionOperations(self.db,owner_sessions=self.owner,owner_id="FGT").receive_event(provider="p",raw_body=b"{}",signature="",headers={})
 def test_owner_revocation_is_checked_inside_registration_transaction(self):
  self.owner.revoked=True
  with self.assertRaises(PermissionError):
   self.s.register_from_settled_order(owner_session="owner",order_id="ord-1",
    provider_subscription_ref="ps-revoked",current_period_end="2026-12-24")
  with sqlite3.connect(self.db) as d:
   self.assertEqual(0,d.execute("SELECT COUNT(*) FROM commercial_subscriptions WHERE provider_subscription_ref='ps-revoked'").fetchone()[0])
 def test_owner_revocation_is_checked_inside_cancellation_transaction(self):
  self.event("e-cancel","SUBSCRIPTION_ACTIVATED")
  self.owner.revoked=True
  with self.assertRaises(PermissionError):
   self.s.request_cancellation(owner_session="owner",subscription_id=self.sub["subscription_id"],
    owner_decision_ref="owner:decision")
  with sqlite3.connect(self.db) as d:
   status=d.execute("SELECT status FROM commercial_subscriptions WHERE subscription_id=?",
    (self.sub["subscription_id"],)).fetchone()[0]
  self.assertEqual(status,"ACTIVE")
 def test_owner_authority_must_share_canonical_database(self):
  class WrongOwner:
   def __init__(self,database): self.database=str(Path(database).resolve())
   def verify(self,t,*,_connection=None): return SimpleNamespace(owner_id="FGT")
  wrong=WrongOwner(Path(self.db).with_name("other.sqlite"))
  with self.assertRaises(ValueError):
   SubscriptionOperations(self.db,owner_sessions=wrong,owner_id="FGT")
 def test_real_owner_session_revocation_fences_registration(self):
  authority=OwnerSessionAuthority(b"subscription-owner-session-test-secret-32-bytes",self.db,owner_id="FGT")
  token=authority.issue()
  service=SubscriptionOperations(self.db,owner_sessions=authority,owner_id="FGT",event_verifier=Verify())
  authority.revoke(token)
  with self.assertRaises(PermissionError):
   service.register_from_settled_order(owner_session=token,order_id="ord-1",
    provider_subscription_ref="ps-real-revoked",current_period_end="2026-12-24")
  with sqlite3.connect(self.db) as d:
   self.assertEqual(0,d.execute("SELECT COUNT(*) FROM commercial_subscriptions WHERE provider_subscription_ref='ps-real-revoked'").fetchone()[0])
 def test_real_owner_session_revocation_fences_cancellation(self):
  authority=OwnerSessionAuthority(b"subscription-owner-session-test-secret-32-bytes",self.db,owner_id="FGT")
  token=authority.issue()
  service=SubscriptionOperations(self.db,owner_sessions=authority,owner_id="FGT",event_verifier=Verify())
  sub=service.register_from_settled_order(owner_session=token,order_id="ord-2",
   provider_subscription_ref="ps-real-cancel",current_period_end="2026-12-24")
  body=json.dumps({"provider_event_ref":"real-e1","provider_subscription_ref":"ps-real-cancel",
   "event_type":"SUBSCRIPTION_ACTIVATED","currency":"EUR","amount_minor":1200}).encode()
  service.receive_event(provider="provider",raw_body=body,signature="valid",headers={})
  authority.revoke(token)
  with self.assertRaises(PermissionError):
   service.request_cancellation(owner_session=token,subscription_id=sub["subscription_id"],
    owner_decision_ref="owner:decision")
  with sqlite3.connect(self.db) as d:
   status=d.execute("SELECT status FROM commercial_subscriptions WHERE subscription_id=?",
    (sub["subscription_id"],)).fetchone()[0]
  self.assertEqual(status,"ACTIVE")
 def test_nonrecurring_order_rejected(self):
  with sqlite3.connect(self.db) as d: d.execute("UPDATE commercial_offers SET billing_interval='ONE_TIME'")
  with self.assertRaises(SubscriptionError):
   self.s.register_from_settled_order(owner_session="owner",order_id="ord-1",provider_subscription_ref="ps-2",current_period_end="later")
if __name__=="__main__": unittest.main()
