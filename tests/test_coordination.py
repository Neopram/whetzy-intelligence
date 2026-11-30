"""Authenticated coordination fabric tests."""
import sqlite3,tempfile,unittest
from pathlib import Path
from wi.ledger import EventLedger
from wi.coordination import CoordinationFabric,CoordinationDenied
class CoordinationTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();db=Path(self.tmp.name)/"wi.db";self.ledger=EventLedger(db)
  self.directory={"a":{"compartments":["core"]},"b":{"compartments":["finance"]},
   "c":{"compartments":["core"]}}
  def verify(token):
   if token=="owner":return {"actor_id":"owner","role":"OWNER"}
   if token=="a":return {"actor_id":"a","role":"AGENT","compartments":["core"]}
   if token=="b":return {"actor_id":"b","role":"AGENT","compartments":["finance"]}
   if token=="c":return {"actor_id":"c","role":"AGENT","compartments":["core"]}
   raise ValueError()
  self.fabric=CoordinationFabric(db,self.ledger,verify_token=verify,agent_directory=lambda:self.directory,owner_id="owner")
 def tearDown(self):self.tmp.cleanup()
 def test_default_owner_identity_is_fgt(self):
  db=Path(self.tmp.name)/"default.db"
  fabric=CoordinationFabric(db,EventLedger(db),
   verify_token=lambda token: {"actor_id":"FGT","role":"OWNER"},
   agent_directory=lambda:{})
  self.assertEqual(fabric.owner_id,"FGT")
 def test_authenticated_agent_message_and_acknowledgement(self):
  sent=self.fabric.send(token="a",message_id="m-1",recipient_id="c",message_type="HANDOFF",priority="HIGH",subject="Review",body="Please audit this artifact")
  self.assertEqual(sent["status"],"UNREAD")
  self.assertEqual(self.fabric.inbox(token="c")[0]["body"],"Please audit this artifact")
  self.fabric.acknowledge(token="c",message_id="m-1")
  self.assertEqual(self.fabric.inbox(token="c")[0]["status"],"ACKNOWLEDGED")
 def test_send_retry_is_idempotent_for_identical_payload(self):
  args=dict(token="a",message_id="m-retry",recipient_id="a",message_type="MESSAGE",
   priority="NORMAL",subject="Retry",body="Same payload",correlation_id="thread-retry")
  first=self.fabric.send(**args);second=self.fabric.send(**args)
  self.assertFalse(first["replayed"]);self.assertTrue(second["replayed"])
  self.assertEqual(first["message_id"],second["message_id"])
  self.assertEqual(self.ledger.list_events(limit=100).__len__(),1)
 def test_message_id_replay_with_changed_payload_is_denied(self):
  self.fabric.send(token="a",message_id="m-replay",recipient_id="a",message_type="MESSAGE",
   priority="NORMAL",subject="Original",body="Original body")
  with self.assertRaises(CoordinationDenied):
   self.fabric.send(token="a",message_id="m-replay",recipient_id="a",message_type="MESSAGE",
    priority="NORMAL",subject="Changed",body="Changed body")
 def test_inbox_fetch_records_delivery_and_acknowledgement(self):
  self.fabric.send(token="a",message_id="m-delivery",recipient_id="c",message_type="MESSAGE",
   priority="HIGH",subject="Delivery",body="Deliver this")
  delivered=self.fabric.inbox(token="c")[0]
  self.assertEqual(delivered["delivery_status"],"DELIVERED")
  self.assertTrue(delivered["delivered_at"])
  ack=self.fabric.acknowledge(token="c",message_id="m-delivery")
  self.assertEqual(ack["delivery_status"],"ACKNOWLEDGED")
  self.assertEqual(self.fabric.acknowledge(token="c",message_id="m-delivery")["status"],"ACKNOWLEDGED")
 def test_compartment_boundaries_and_owner_override(self):
  with self.assertRaises(CoordinationDenied):
   self.fabric.send(token="a",message_id="m-2",recipient_id="b",message_type="MESSAGE",priority="NORMAL",subject="x",body="y")
  sent=self.fabric.send(token="owner",message_id="m-3",recipient_id="b",message_type="DECISION_REQUEST",priority="URGENT",subject="Approval",body="Review")
  self.assertEqual(sent["recipient_id"],"b")
 def test_cannot_read_another_agents_inbox_or_forge_session(self):
  self.fabric.send(token="a",message_id="m-4",recipient_id="a",message_type="MESSAGE",priority="NORMAL",subject="Self",body="Private")
  with self.assertRaises(CoordinationDenied):self.assertEqual(self.fabric.inbox(token="b"),[])
  with self.assertRaises(CoordinationDenied):self.fabric.inbox(token="bad")
 def test_missing_compartment_metadata_defaults_to_deny(self):
  self.directory["unknown"]={}
  with self.assertRaises(CoordinationDenied):
   self.fabric.send(token="a",message_id="m-empty",recipient_id="unknown",message_type="MESSAGE",priority="NORMAL",subject="No access",body="No compartment proof")
 def test_thread_reads_require_direct_participation(self):
  self.fabric.send(token="a",message_id="m-5",recipient_id="owner",message_type="MESSAGE",priority="NORMAL",subject="Thread",body="Owner note",correlation_id="thread-5")
  self.assertEqual(len(self.fabric.thread(token="a",correlation_id="thread-5")),1)
  self.assertEqual(self.fabric.thread(token="b",correlation_id="thread-5"),[])
  # Agent c shares a compartment with a, but is neither sender nor recipient.
  self.assertEqual(self.fabric.thread(token="c",correlation_id="thread-5"),[])
  self.fabric.send(token="a",message_id="m-private",recipient_id="a",message_type="MESSAGE",
   priority="NORMAL",subject="Private",body="Participant-only",correlation_id="thread-private")
  self.assertEqual(len(self.fabric.thread(token="a",correlation_id="thread-private")),1)
  self.assertEqual(self.fabric.thread(token="c",correlation_id="thread-private"),[])
 def test_fgt_owner_can_create_virtual_jarvis_founder_request(self):
  def verify(token):
   if token=="fgt":return {"actor_id":"FGT","role":"OWNER"}
   if token=="other-owner":return {"actor_id":"other-owner","role":"OWNER"}
   if token=="agent":return {"actor_id":"a","role":"AGENT","compartments":["core"],"cross_department_messaging":True}
   raise ValueError()
  db=Path(self.tmp.name)/"jarvis.db"
  ledger=EventLedger(db)
  fabric=CoordinationFabric(db,ledger,verify_token=verify,agent_directory=lambda:{},owner_id="FGT")
  sent=fabric.send(token="fgt",message_id="founder-request-1",recipient_id="JARVIS",
   message_type="MESSAGE",priority="HIGH",subject="Bounded task",
   body="Prepare a structured mission proposal",correlation_id="founder-request-1")
  self.assertEqual(sent["recipient_id"],"JARVIS")
  self.assertEqual(sent["sender_id"],"FGT")
  self.assertFalse(sent["replayed"])
  thread=fabric.thread(token="fgt",correlation_id="founder-request-1")
  self.assertEqual(len(thread),1)
  self.assertEqual(thread[0]["message_id"],"founder-request-1")
  events=ledger.list_events(limit=10,latest=True)
  self.assertEqual(sum(e.event_type=="coordination.message_sent" for e in events),1)
  self.assertTrue(ledger.verify_chain()[0])

 def test_virtual_jarvis_rejects_non_message_types_and_cross_thread_correlation(self):
  def verify(token):
   if token=="fgt":return {"actor_id":"FGT","role":"OWNER"}
   raise ValueError()
  db=Path(self.tmp.name)/"jarvis-shape.db"
  fabric=CoordinationFabric(db,EventLedger(db),verify_token=verify,
   agent_directory=lambda:{},owner_id="FGT")
  with self.assertRaises(ValueError):
   fabric.send(token="fgt",message_id="wrong-type",recipient_id="JARVIS",
    message_type="TASK_REQUEST",priority="NORMAL",subject="No",body="Not a direct line message")
  with self.assertRaises(ValueError):
   fabric.send(token="fgt",message_id="wrong-thread",recipient_id="JARVIS",
    message_type="MESSAGE",priority="NORMAL",subject="No",body="Not an isolated request",
    correlation_id="shared-thread")
  with sqlite3.connect(db) as conn:
   self.assertEqual(conn.execute("SELECT COUNT(*) FROM coordination_messages").fetchone()[0],0)

 def test_only_configured_fgt_owner_can_address_virtual_jarvis(self):
  def verify(token):
   if token=="fgt":return {"actor_id":"FGT","role":"OWNER"}
   if token=="other-owner":return {"actor_id":"other-owner","role":"OWNER"}
   if token=="agent":return {"actor_id":"a","role":"AGENT","compartments":["core"],"cross_department_messaging":True}
   raise ValueError()
  db=Path(self.tmp.name)/"jarvis-deny.db"
  fabric=CoordinationFabric(db,EventLedger(db),verify_token=verify,
   agent_directory=lambda:{},owner_id="FGT")
  for token in ("other-owner","agent"):
   with self.subTest(token=token):
    with self.assertRaises(CoordinationDenied):
     fabric.send(token=token,message_id="denied-"+token,recipient_id="JARVIS",
      message_type="MESSAGE",priority="NORMAL",subject="No",body="Must be denied")
  with sqlite3.connect(db) as conn:
   self.assertEqual(conn.execute("SELECT COUNT(*) FROM coordination_messages").fetchone()[0],0)

 def test_inbox_rejects_message_body_tampering(self):
  self.fabric.send(token="a",message_id="m-tamper-inbox",recipient_id="c",message_type="MESSAGE",
   priority="NORMAL",subject="Integrity",body="Original body")
  with sqlite3.connect(self.fabric.database) as db:
   db.execute("UPDATE coordination_messages SET body='Altered body' WHERE message_id='m-tamper-inbox'")
  with self.assertRaisesRegex(CoordinationDenied,"integrity verification"):
   self.fabric.inbox(token="b")

 def test_identical_send_retry_rejects_tampered_persisted_message(self):
  args=dict(token="a",message_id="m-tamper-replay",recipient_id="a",message_type="MESSAGE",
   priority="NORMAL",subject="Integrity",body="Original body")
  self.fabric.send(**args)
  with sqlite3.connect(self.fabric.database) as db:
   db.execute("UPDATE coordination_messages SET body='Altered body' WHERE message_id='m-tamper-replay'")
  with self.assertRaisesRegex(CoordinationDenied,"integrity verification"):
   self.fabric.send(**args)

 def test_thread_rejects_evidence_reference_tampering(self):
  self.fabric.send(token="a",message_id="m-tamper-thread",recipient_id="a",message_type="MESSAGE",
   priority="NORMAL",subject="Integrity",body="Original body",evidence_refs=["evidence:original"],
   correlation_id="thread-tamper")
  with sqlite3.connect(self.fabric.database) as db:
   db.execute("UPDATE coordination_messages SET evidence_json=? WHERE message_id=?", ('[\"evidence:forged\"]', 'm-tamper-thread'))
  with self.assertRaisesRegex(CoordinationDenied,"integrity verification"):
   self.fabric.thread(token="a",correlation_id="thread-tamper")

 def test_metadata_only_ledger_and_body_size_limit(self):
  self.fabric.send(token="a",message_id="m-6",recipient_id="a",message_type="MESSAGE",priority="NORMAL",subject="Hi",body="secret body")
  event=self.ledger.list_events(limit=1)[0]
  self.assertNotIn("secret body",str(event.payload))
  with self.assertRaises(ValueError):
   self.fabric.send(token="a",message_id="m-7",recipient_id="a",message_type="MESSAGE",priority="NORMAL",subject="Hi",body="x"*13000)
