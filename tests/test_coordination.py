"""Authenticated coordination fabric tests."""
import tempfile,unittest
from pathlib import Path
from wi.ledger import EventLedger
from wi.coordination import CoordinationFabric,CoordinationDenied
class CoordinationTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();db=Path(self.tmp.name)/"wi.db";self.ledger=EventLedger(db)
  self.directory={"a":{"compartments":["core"]},"b":{"compartments":["finance"]}}
  def verify(token):
   if token=="owner":return {"actor_id":"owner","role":"OWNER"}
   if token=="a":return {"actor_id":"a","role":"AGENT","compartments":["core"]}
   if token=="b":return {"actor_id":"b","role":"AGENT","compartments":["finance"]}
   raise ValueError()
  self.fabric=CoordinationFabric(db,self.ledger,verify_token=verify,agent_directory=lambda:self.directory)
 def tearDown(self):self.tmp.cleanup()
 def test_authenticated_agent_message_and_acknowledgement(self):
  sent=self.fabric.send(token="a",message_id="m-1",recipient_id="b",message_type="HANDOFF",priority="HIGH",subject="Review",body="Please audit this artifact")
  self.assertEqual(sent["status"],"UNREAD")
  self.assertEqual(self.fabric.inbox(token="b")[0]["body"],"Please audit this artifact")
  self.fabric.acknowledge(token="b",message_id="m-1")
  self.assertEqual(self.fabric.inbox(token="b")[0]["status"],"ACKNOWLEDGED")
 def test_compartment_boundaries_and_owner_override(self):
  with self.assertRaises(CoordinationDenied):
   self.fabric.send(token="a",message_id="m-2",recipient_id="b",message_type="MESSAGE",priority="NORMAL",subject="x",body="y")
  sent=self.fabric.send(token="owner",message_id="m-3",recipient_id="b",message_type="DECISION_REQUEST",priority="URGENT",subject="Approval",body="Review")
  self.assertEqual(sent["recipient_id"],"b")
 def test_cannot_read_another_agents_inbox_or_forge_session(self):
  self.fabric.send(token="a",message_id="m-4",recipient_id="a",message_type="MESSAGE",priority="NORMAL",subject="Self",body="Private")
  with self.assertRaises(CoordinationDenied):self.fabric.inbox(token="b")
  with self.assertRaises(CoordinationDenied):self.fabric.inbox(token="bad")
 def test_missing_compartment_metadata_defaults_to_deny(self):
  self.directory["unknown"]={}
  with self.assertRaises(CoordinationDenied):
   self.fabric.send(token="a",message_id="m-empty",recipient_id="unknown",message_type="MESSAGE",priority="NORMAL",subject="No access",body="No compartment proof")
 def test_thread_scoped_by_compartment(self):
  self.fabric.send(token="a",message_id="m-5",recipient_id="owner",message_type="MESSAGE",priority="NORMAL",subject="Thread",body="Owner note",correlation_id="thread-5")
  self.assertEqual(len(self.fabric.thread(token="a",correlation_id="thread-5")),1)
  self.assertEqual(self.fabric.thread(token="b",correlation_id="thread-5"),[])
 def test_metadata_only_ledger_and_body_size_limit(self):
  self.fabric.send(token="a",message_id="m-6",recipient_id="a",message_type="MESSAGE",priority="NORMAL",subject="Hi",body="secret body")
  event=self.ledger.list_events(limit=1)[0]
  self.assertNotIn("secret body",str(event.payload))
  with self.assertRaises(ValueError):
   self.fabric.send(token="a",message_id="m-7",recipient_id="a",message_type="MESSAGE",priority="NORMAL",subject="Hi",body="x"*13000)
