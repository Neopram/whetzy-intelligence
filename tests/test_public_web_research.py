import sqlite3,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
from wi.ledger import EventLedger
from wi.public_web_research import PublicWebResearch
from types import SimpleNamespace
class FakeSearch:
 def search(self,*,query,max_results):
  return {"results":[{"title":"A","url":"https://example.com/a#fragment","snippet":"Untrusted text","score":0.9},{"title":"duplicate","url":"https://example.com/a","snippet":"dup","score":0.8},{"title":"Bad","url":"http://insecure.example","snippet":"x","score":0.2}]}
class Owner:
 def __init__(self):self.transaction_checks=[]
 def verify(self,token,*,_connection=None):
  if token!="owner":raise PermissionError()
  self.transaction_checks.append(_connection is not None and _connection.in_transaction)
  return SimpleNamespace(owner_id="FGT")
class PublicWebResearchTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();db=Path(self.tmp.name)/"wi.db";self.ledger=EventLedger(db)
  self.search=PublicWebResearch(db,self.ledger,daily_limit=1)
 def tearDown(self):self.tmp.cleanup()
 def test_results_are_quarantined_deduplicated_and_hashed(self):
  result=self.search.search(query="public market structure research",actor_id="owner",adapter=FakeSearch())
  self.assertEqual(result["result_count"],1)
  self.assertEqual(result["results"][0]["editorial_perspective"],"NOT_ASSESSED")
  self.assertEqual(result["results"][0]["ingestion_status"],"QUARANTINED_UNREVIEWED")
  self.assertEqual(len(result["results_hash"]),64)
 def test_daily_quota_is_persisted(self):
  self.search.search(query="one",actor_id="owner",adapter=FakeSearch())
  with self.assertRaises(PermissionError):self.search.search(query="two",actor_id="owner",adapter=FakeSearch())
 def test_owner_search_and_read_projections_verify_inside_transactions(self):
  owner=Owner();service=PublicWebResearch(self.ledger.database,self.ledger,daily_limit=2,
   owner_sessions=owner,owner_id="FGT")
  result=service.search(query="authorized query",actor_id="FGT",adapter=FakeSearch(),owner_session="owner")
  service.list_authenticated(owner_token="owner")
  service.get_authenticated(result["search_id"],owner_token="owner")
  self.assertEqual(len(owner.transaction_checks),4)
  self.assertTrue(all(owner.transaction_checks))
 def test_revoked_owner_session_cannot_read_or_persist_public_search(self):
  owner=Owner();service=PublicWebResearch(self.ledger.database,self.ledger,daily_limit=2,
   owner_sessions=owner,owner_id="FGT")
  with self.assertRaises(PermissionError):
   service.search(query="denied",actor_id="FGT",adapter=FakeSearch(),owner_session="revoked")
  with self.assertRaises(PermissionError):service.list_authenticated(owner_token="revoked")
 def test_rejects_split_ledger_database(self):
  with self.assertRaisesRegex(ValueError,"share one database"):
   PublicWebResearch(Path(self.tmp.name)/"other.db",self.ledger,daily_limit=1)
 def test_result_row_rolls_back_when_audit_append_fails(self):
  with patch.object(self.ledger,"append_in_transaction",side_effect=RuntimeError("ledger failure")):
   with self.assertRaises(RuntimeError):
    self.search.search(query="atomic result",actor_id="owner",adapter=FakeSearch())
  with sqlite3.connect(self.ledger.database) as db:
   self.assertEqual(0,db.execute("SELECT COUNT(*) FROM web_research_runs").fetchone()[0])

