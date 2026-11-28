import tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.ledger import EventLedger
from wi.contribution_integrity import ContributionIntegrityAnalyzer,ContributionIntegrityDenied

class Owner:
 def verify(self,t):
  if t!="owner": raise PermissionError()
  return SimpleNamespace(owner_id="FGT")
class ContributionIntegrityTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/"wi.sqlite"
  self.ledger=EventLedger(self.db);self.owner=Owner()
  self.analyzer=ContributionIntegrityAnalyzer(ledger=self.ledger,owner_sessions=self.owner,
   agent_ids=["agent-a","agent-b","agent-c"],owner_id="FGT")
 def tearDown(self): self.tmp.cleanup()
 def add(self,reviewer,reviewee,ref,event_suffix):
  return self.ledger.append(actor_id=reviewer,actor_version="auditor:v1",domain="core",
   event_type="merit.assessed",aggregate_id=reviewee,correlation_id=reviewee,
   payload={"tier":"GOLD","non_financial_points":80,"sample_size":5,
    "evidence_refs":[ref],"integrity_flags":[],"permissions_changed":False,"event_suffix":event_suffix})
 def test_detects_self_review_reciprocal_pair_duplicate_evidence_and_concentration(self):
  self.add("agent-a","agent-a","evidence:self","1")
  self.add("agent-a","agent-b","evidence:shared","2")
  self.add("agent-b","agent-a","evidence:shared","3")
  self.add("agent-a","agent-c","evidence:four","4")
  result=self.analyzer.analyze(owner_session="owner")
  kinds={x["kind"] for x in result["flags"]}
  self.assertIn("SELF_REVIEW",kinds)
  self.assertIn("RECIPROCAL_REVIEW_PAIR",kinds)
  self.assertIn("DUPLICATE_EVIDENCE_REFERENCE",kinds)
  self.assertIn("REVIEWER_CONCENTRATION",kinds)
  self.assertFalse(result["policy"]["automatic_sanctions"])
  self.assertTrue(result["policy"]["human_review_required"])
 def test_owner_authentication_required(self):
  with self.assertRaises(ContributionIntegrityDenied):
   self.analyzer.analyze(owner_session="forged")
if __name__=="__main__": unittest.main()
