import sqlite3,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from wi.ledger import EventLedger
from wi.contribution_integrity import ContributionIntegrityAnalyzer,ContributionIntegrityDenied

class Owner:
 def __init__(self,database):
  self.database=str(Path(database).resolve());self.owner_id="FGT";self.revoked=False
 def verify(self,t,*,_connection=None):
  if t!="owner" or self.revoked: raise PermissionError()
  if _connection is not None and not _connection.in_transaction: raise PermissionError()
  return SimpleNamespace(owner_id="FGT",nonce="owner-session")
class ContributionIntegrityTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/"wi.sqlite"
  self.ledger=EventLedger(self.db);self.owner=Owner(self.db)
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
 def test_constructor_rejects_owner_authority_bound_to_another_database(self):
  other=Owner(Path(self.tmp.name)/"other.sqlite")
  with self.assertRaises(ValueError):
   ContributionIntegrityAnalyzer(ledger=self.ledger,owner_sessions=other,
    agent_ids=["agent-a"],owner_id="FGT")
 def test_integrity_read_revalidates_owner_inside_canonical_ledger_transaction(self):
  original=self.owner.verify;transactions=[]
  def verify(token,*,_connection=None):
   if _connection is not None:
    self.assertTrue(_connection.in_transaction)
    transactions.append(_connection)
   return original(token,_connection=_connection)
  with patch.object(self.owner,"verify",side_effect=verify):
   self.analyzer.analyze(owner_session="owner")
  self.assertEqual(len(transactions),1)
 def test_owner_revocation_between_preflight_and_integrity_read_is_fenced(self):
  original=self.owner.verify
  def revoke_after_preflight(token,*,_connection=None):
   identity=original(token,_connection=_connection)
   if _connection is None:self.owner.revoked=True
   return identity
  with patch.object(self.owner,"verify",side_effect=revoke_after_preflight):
   with self.assertRaises(ContributionIntegrityDenied):
    self.analyzer.analyze(owner_session="owner")
 def test_owner_authentication_required(self):
  with self.assertRaises(ContributionIntegrityDenied):
   self.analyzer.analyze(owner_session="forged")
  with self.assertRaises(ValueError):
   self.analyzer.analyze(owner_session="owner",events_per_agent=True)
if __name__=="__main__": unittest.main()
