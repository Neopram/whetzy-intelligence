import sqlite3,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
from wi.ledger import EventLedger
from wi.learning_memory import LearningMemory
class LearningMemoryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();db=Path(self.tmp.name)/"wi.db";self.ledger=EventLedger(db)
  self.memory=LearningMemory(db,self.ledger,owner_id="owner")
  self.args=dict(proposal_id="p1",author_id="agent-a",topic="Python typing",proposal_type="LESSON",visibility="SHARED",
   compartment="WHETZY",summary="Clarify union types",artifact_ref="artifact:sha256:abc",
   artifact_hash="a"*64,evidence_refs=["source:python-docs"])
 def tearDown(self):self.tmp.cleanup()
 def test_two_independent_reviews_and_owner_promotion(self):
  self.memory.propose(**self.args)
  with self.assertRaises(PermissionError):self.memory.review(proposal_id="p1",reviewer_id="agent-a",decision="ACCEPT",evaluation_ref="eval:self")
  self.memory.review(proposal_id="p1",reviewer_id="reviewer-1",decision="ACCEPT",evaluation_ref="eval:1")
  self.assertEqual(self.memory.get("p1")["status"],"UNDER_REVIEW")
  self.memory.review(proposal_id="p1",reviewer_id="reviewer-2",decision="ACCEPT",evaluation_ref="eval:2")
  with self.assertRaises(PermissionError):self.memory.promote(proposal_id="p1",memory_id="python-typing",approval_ref="approval",owner_id="not-owner")
  promoted=self.memory.promote(proposal_id="p1",memory_id="python-typing",approval_ref="owner-approval",owner_id="owner")
  self.assertEqual(promoted["version"],1)
  self.assertEqual(len(self.memory.list_memory(reader_id="agent-b",compartments={"WHETZY"})),1)
 def test_summary_counts_proposals_and_active_memory(self):
  self.memory.propose(**self.args)
  summary=self.memory.summary()
  self.assertEqual(summary["proposals"],1)
  self.assertEqual(summary["proposed"],1)
  self.assertEqual(summary["active_memory_versions"],0)
 def test_rejection_blocks_promotion(self):
  self.memory.propose(**self.args)
  self.memory.review(proposal_id="p1",reviewer_id="r1",decision="REJECT",evaluation_ref="eval:negative")
  with self.assertRaises(PermissionError):self.memory.promote(proposal_id="p1",memory_id="x",approval_ref="approval",owner_id="owner")
 def _ledger_count(self):
  with sqlite3.connect(self.ledger.database) as db:
   return db.execute("SELECT COUNT(*) FROM ledger_events").fetchone()[0]
 def test_constructor_rejects_in_memory_database(self):
  with self.assertRaisesRegex(ValueError,"file-backed SQLite database"):
   LearningMemory(":memory:",self.ledger,owner_id="owner")
 def test_constructor_rejects_incompatible_legacy_schema_atomically(self):
  with tempfile.TemporaryDirectory() as td:
   db_path=Path(td)/"legacy.db";ledger=EventLedger(db_path)
   with sqlite3.connect(db_path) as db:
    db.execute("CREATE TABLE learning_proposals(proposal_id TEXT PRIMARY KEY)")
   with self.assertRaisesRegex(RuntimeError,"missing required columns"):
    LearningMemory(db_path,ledger,owner_id="owner")
   with sqlite3.connect(db_path) as db:
    tables={row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
   self.assertNotIn("learning_reviews",tables)
   self.assertNotIn("memory_versions",tables)
 def test_constructor_rejects_split_database(self):
  with tempfile.TemporaryDirectory() as td:
   with self.assertRaises(ValueError):
    LearningMemory(Path(td)/"other.db",self.ledger,owner_id="owner")
 def test_proposal_and_audit_roll_back_together(self):
  with patch.object(self.ledger,"append_in_transaction",side_effect=RuntimeError("injected ledger failure")):
   with self.assertRaises(RuntimeError):self.memory.propose(**self.args)
  self.assertEqual(self.memory.summary()["proposals"],0)
  self.assertEqual(self._ledger_count(),0)
 def test_review_and_audit_roll_back_together(self):
  self.memory.propose(**self.args);before=self._ledger_count()
  with patch.object(self.ledger,"append_in_transaction",side_effect=RuntimeError("injected ledger failure")):
   with self.assertRaises(RuntimeError):
    self.memory.review(proposal_id="p1",reviewer_id="reviewer-1",decision="ACCEPT",evaluation_ref="eval:1")
  item=self.memory.get("p1")
  self.assertEqual(item["status"],"PROPOSED");self.assertEqual(item["reviews"],[])
  self.assertEqual(self._ledger_count(),before)
 def test_promotion_and_audit_roll_back_together(self):
  self.memory.propose(**self.args)
  self.memory.review(proposal_id="p1",reviewer_id="reviewer-1",decision="ACCEPT",evaluation_ref="eval:1")
  self.memory.review(proposal_id="p1",reviewer_id="reviewer-2",decision="ACCEPT",evaluation_ref="eval:2")
  before=self._ledger_count()
  with patch.object(self.ledger,"append_in_transaction",side_effect=RuntimeError("injected ledger failure")):
   with self.assertRaises(RuntimeError):
    self.memory.promote(proposal_id="p1",memory_id="python-typing",approval_ref="owner-approval",owner_id="owner")
  self.assertEqual(self.memory.get("p1")["status"],"READY_FOR_OWNER")
  self.assertEqual(self.memory.list_memory(reader_id="agent-b",compartments={"WHETZY"}),[])
  self.assertEqual(self._ledger_count(),before)
