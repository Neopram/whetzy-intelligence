import tempfile,unittest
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
