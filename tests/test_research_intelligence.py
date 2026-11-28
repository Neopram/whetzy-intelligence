"""Tests for source provenance, perspective comparison and claim verification."""
import hashlib,tempfile,unittest
from pathlib import Path
from wi.ledger import EventLedger
from wi.research_intelligence import ResearchIntelligence

class ResearchIntelligenceTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/"wi.db"
  self.ledger=EventLedger(self.db);self.r=ResearchIntelligence(self.db,self.ledger,owner_id="owner")
  self.r.create_claim(claim_id="claim-1",statement="A testable public claim",domain="world-news",created_by="analyst")
 def tearDown(self):self.tmp.cleanup()
 def source(self,sid,group):
  return self.r.register_source(source_id=sid,url="https://example.org/"+sid,title=sid,publisher=sid,
    content_hash=hashlib.sha256(sid.encode()).hexdigest(),source_group=group,registered_by="analyst",
    perspective={"editorial_lens":"declared, evidence-based descriptor","political_position":"not_assessed"},
    methodology={"primary_reporting":True})
 def evidence(self,eid,sid,relation):
  self.r.add_evidence(evidence_id=eid,claim_id="claim-1",source_id=sid,relation=relation,
    excerpt="A short reviewed excerpt",locator="paragraph:1",reviewer_id="analyst")
  self.r.review_evidence(evidence_id=eid,reviewer_id="independent-reviewer",accept=True)
 def test_two_independent_publisher_groups_required(self):
  self.source("s1","group-a");self.source("s2","group-a")
  self.evidence("e1","s1","SUPPORTS");self.evidence("e2","s2","SUPPORTS")
  self.assertEqual(self.r.assess_claim("claim-1")["status"],"UNVERIFIED")
  self.source("s3","group-b");self.evidence("e3","s3","SUPPORTS")
  self.assertEqual(self.r.assess_claim("claim-1")["status"],"CORROBORATED")
 def test_submitter_cannot_review_and_unverified_claim_cannot_promote(self):
  self.source("s1","group-a")
  self.r.add_evidence(evidence_id="e1",claim_id="claim-1",source_id="s1",relation="SUPPORTS",
    excerpt="Excerpt",locator="p1",reviewer_id="analyst")
  with self.assertRaises(PermissionError):
   self.r.review_evidence(evidence_id="e1",reviewer_id="analyst",accept=True)
  with self.assertRaises(PermissionError):
   self.r.promote_claim(claim_id="claim-1",owner_id="owner",independent_reviewer_id="reviewer",knowledge_ref="kb:1")
 def test_url_must_be_https_without_embedded_credentials(self):
  with self.assertRaises(ValueError):
   self.r.register_source(source_id="bad-source",url="http://example.org",title="T",publisher="P",
    content_hash="a"*64,source_group="g",registered_by="analyst")
