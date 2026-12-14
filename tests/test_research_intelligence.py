"""Tests for source provenance, perspective comparison and claim verification."""
import hashlib,sqlite3,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
from wi.ledger import EventLedger
from wi.research_intelligence import ResearchIntelligence
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, SessionAuthority
from wi.review_authorities import OwnerGrantedReviewerAuthority
from types import SimpleNamespace

class Owner:
 def __init__(self):self.transaction_checks=[]
 def verify(self,token,*,_connection=None):
  if token!="owner":raise PermissionError()
  self.transaction_checks.append(_connection is not None and _connection.in_transaction)
  return SimpleNamespace(owner_id="owner")

class ResearchIntelligenceTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/"wi.db"
  self.ledger=EventLedger(self.db);self.owner=Owner();self.r=ResearchIntelligence(self.db,self.ledger,owner_id="owner",owner_sessions=self.owner)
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
 def test_authenticated_intake_binds_owner_identity_and_transaction(self):
  source=self.r.register_source_authenticated(source_id="owner-source",url="https://example.org/owner",
   title="Owner source",publisher="Owner publisher",content_hash="a"*64,source_group="owner-group",
   owner_token="owner")
  self.assertEqual(source["registered_by"],"owner")
  claim=self.r.create_claim_authenticated(claim_id="owner-claim",statement="Owner claim",
   domain="test-domain",owner_token="owner")
  self.assertEqual(claim["created_by"],"owner")
  evidence=self.r.add_evidence_authenticated(evidence_id="owner-evidence",claim_id="owner-claim",
   source_id="owner-source",relation="SUPPORTS",excerpt="Owner supplied evidence",locator="p:1",
   owner_token="owner")
  self.assertEqual(evidence["review_status"],"PENDING")
  self.assertEqual(self.owner.transaction_checks,[True,True,True])
  with sqlite3.connect(self.db) as db:
   actors=[row[0] for row in db.execute("SELECT actor_id FROM ledger_events ORDER BY event_id DESC LIMIT 3")]
  self.assertEqual(actors,["owner","owner","owner"])

 def test_authenticated_intake_rejects_revoked_or_missing_owner_session_without_mutation(self):
  with self.assertRaises(PermissionError):
   self.r.create_claim_authenticated(claim_id="denied-claim",statement="Denied",
    domain="test-domain",owner_token="revoked")
  with self.assertRaises(PermissionError):
   self.r.register_source_authenticated(source_id="denied-source",url="https://example.org/denied",
    title="Denied",publisher="Denied",content_hash="b"*64,source_group="denied",
    owner_token="revoked")
  with sqlite3.connect(self.db) as db:
   self.assertEqual(0,db.execute("SELECT COUNT(*) FROM research_claims WHERE claim_id='denied-claim'").fetchone()[0])
   self.assertEqual(0,db.execute("SELECT COUNT(*) FROM research_sources WHERE source_id='denied-source'").fetchone()[0])

 def test_two_independent_publisher_groups_required(self):
  self.source("s1","group-a");self.source("s2","group-a")
  self.evidence("e1","s1","SUPPORTS");self.evidence("e2","s2","SUPPORTS")
  # Evidence from one publisher group exists, but is not independent
  # corroboration; represent that explicitly rather than calling it unverified.
  self.assertEqual(self.r.assess_claim("claim-1")["status"],"MIXED_OR_INSUFFICIENT")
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
 def test_owner_summary_is_verified_inside_read_transaction(self):
  summary=self.r.summary_authenticated(owner_token="owner")
  self.assertEqual(summary["claims"],1)
  self.assertEqual(self.owner.transaction_checks,[True])
  with self.assertRaises(PermissionError):self.r.summary_authenticated(owner_token="revoked")
 def test_url_must_be_https_without_embedded_credentials(self):
  with self.assertRaises(ValueError):
   self.r.register_source(source_id="bad-source",url="http://example.org",title="T",publisher="P",
    content_hash="a"*64,source_group="g",registered_by="analyst")
 def test_rejects_split_ledger_database(self):
  other=Path(self.tmp.name)/"other.db"
  with self.assertRaisesRegex(ValueError,"share one database"):
   ResearchIntelligence(other,self.ledger,owner_id="owner")

 def test_domain_writes_roll_back_when_audit_append_fails(self):
  with patch.object(self.ledger,"append_in_transaction",side_effect=RuntimeError("ledger failure")):
   with self.assertRaises(RuntimeError):
    self.r.register_source(source_id="rollback-source",url="https://example.org/rollback",
     title="Rollback",publisher="Rollback",content_hash="a"*64,source_group="rollback",
     registered_by="analyst")
  with sqlite3.connect(self.db) as db:
   self.assertEqual(0,db.execute("SELECT COUNT(*) FROM research_sources WHERE source_id='rollback-source'").fetchone()[0])

  with patch.object(self.ledger,"append_in_transaction",side_effect=RuntimeError("ledger failure")):
   with self.assertRaises(RuntimeError):
    self.r.create_claim(claim_id="rollback-claim",statement="Rollback claim",domain="test",created_by="analyst")
  with sqlite3.connect(self.db) as db:
   self.assertEqual(0,db.execute("SELECT COUNT(*) FROM research_claims WHERE claim_id='rollback-claim'").fetchone()[0])

  self.source("rollback-evidence-source","group-a")
  with patch.object(self.ledger,"append_in_transaction",side_effect=RuntimeError("ledger failure")):
   with self.assertRaises(RuntimeError):
    self.r.add_evidence(evidence_id="rollback-evidence",claim_id="claim-1",source_id="rollback-evidence-source",
     relation="SUPPORTS",excerpt="Evidence",locator="p1",reviewer_id="analyst")
  with sqlite3.connect(self.db) as db:
   self.assertEqual(0,db.execute("SELECT COUNT(*) FROM claim_evidence WHERE evidence_id='rollback-evidence'").fetchone()[0])

  self.r.add_evidence(evidence_id="review-rollback",claim_id="claim-1",source_id="rollback-evidence-source",
   relation="SUPPORTS",excerpt="Evidence",locator="p2",reviewer_id="analyst")
  with patch.object(self.ledger,"append_in_transaction",side_effect=RuntimeError("ledger failure")):
   with self.assertRaises(RuntimeError):
    self.r.review_evidence(evidence_id="review-rollback",reviewer_id="independent",accept=True)
  with sqlite3.connect(self.db) as db:
   self.assertEqual("PENDING",db.execute("SELECT review_status FROM claim_evidence WHERE evidence_id='review-rollback'").fetchone()[0])

  with patch.object(self.ledger,"append_in_transaction",side_effect=RuntimeError("ledger failure")):
   with self.assertRaises(RuntimeError):
    self.r.assess_claim("claim-1")
  with sqlite3.connect(self.db) as db:
   self.assertEqual("UNVERIFIED",db.execute("SELECT status FROM research_claims WHERE claim_id='claim-1'").fetchone()[0])

 def test_authenticated_evidence_review_uses_claim_scope_and_canonical_reviewer(self):
  self.source("review-auth-source","group-a")
  self.r.add_evidence(evidence_id="review-auth-evidence",claim_id="claim-1",source_id="review-auth-source",
   relation="SUPPORTS",excerpt="Evidence",locator="paragraph:review-auth",reviewer_id="submitter")
  class ReviewerAuthority:
   def __init__(self):self.checked=False
   def verify_reviewer_in_transaction(self,token,*,category,scope,_connection):
    self.checked=_connection.in_transaction and token=="reviewer-session" and category=="RESEARCH" and scope=="claim:claim-1"
    if not self.checked:raise PermissionError()
    return SimpleNamespace(reviewer_id="qualified-reviewer")
  authority=ReviewerAuthority()
  result=self.r.review_evidence_authenticated(evidence_id="review-auth-evidence",
   reviewer_session="reviewer-session",reviewer_authority=authority,accept=True)
  self.assertTrue(authority.checked)
  self.assertEqual("qualified-reviewer",result["reviewer_id"])
  self.assertEqual("ACCEPTED",result["review_status"])
  with sqlite3.connect(self.db) as db:
   self.assertEqual(("qualified-reviewer",),db.execute(
    "SELECT actor_id FROM ledger_events WHERE event_type='research.evidence.reviewed' AND aggregate_id='review-auth-evidence'").fetchone())

 def test_authenticated_evidence_review_denies_revoked_or_submitter_identity_without_mutation(self):
  self.source("review-deny-source","group-a")
  self.r.add_evidence(evidence_id="review-deny-evidence",claim_id="claim-1",source_id="review-deny-source",
   relation="SUPPORTS",excerpt="Evidence",locator="paragraph:review-deny",reviewer_id="submitter")
  class ReviewerAuthority:
   def __init__(self,identity):self.identity=identity
   def verify_reviewer_in_transaction(self,token,*,category,scope,_connection):
    if token!="live-session" or not _connection.in_transaction or category!="RESEARCH" or scope!="claim:claim-1":
     raise PermissionError()
    return SimpleNamespace(agent_id=self.identity)
  with self.assertRaises(PermissionError):
   self.r.review_evidence_authenticated(evidence_id="review-deny-evidence",
    reviewer_session="revoked-session",reviewer_authority=ReviewerAuthority("qualified"),accept=True)
  with self.assertRaises(PermissionError):
   self.r.review_evidence_authenticated(evidence_id="review-deny-evidence",
    reviewer_session="live-session",reviewer_authority=ReviewerAuthority("submitter"),accept=True)
  with sqlite3.connect(self.db) as db:
   self.assertEqual(("PENDING",),db.execute(
    "SELECT review_status FROM claim_evidence WHERE evidence_id='review-deny-evidence'").fetchone())

 def test_promotion_row_rolls_back_when_promotion_audit_fails(self):
  self.source("promotion-a","group-a");self.source("promotion-b","group-b")
  self.evidence("promotion-e1","promotion-a","SUPPORTS")
  self.evidence("promotion-e2","promotion-b","SUPPORTS")
  self.assertEqual("CORROBORATED",self.r.assess_claim("claim-1")["status"])
  original=self.ledger.append_in_transaction
  calls={"count":0}
  def fail_second(db,**kwargs):
   calls["count"]+=1
   if calls["count"]==2:raise RuntimeError("promotion ledger failure")
   return original(db,**kwargs)
  with patch.object(self.ledger,"append_in_transaction",side_effect=fail_second):
   with self.assertRaisesRegex(RuntimeError,"promotion ledger failure"):
    self.r.promote_claim(claim_id="claim-1",owner_id="owner",independent_reviewer_id="reviewer",knowledge_ref="kb:claim-1")
  with sqlite3.connect(self.db) as db:
   self.assertEqual(0,db.execute("SELECT COUNT(*) FROM research_promotions WHERE claim_id='claim-1'").fetchone()[0])

 def test_authenticated_promotion_rechecks_eligibility_and_authorities_in_one_transaction(self):
  self.source("auth-a","group-a");self.source("auth-b","group-b")
  self.evidence("auth-e1","auth-a","SUPPORTS");self.evidence("auth-e2","auth-b","SUPPORTS")
  class ReviewerAuthority:
   def __init__(self):self.checked=False
   def verify_reviewer_in_transaction(self,token,*,category,scope,_connection):
    self.checked=_connection.in_transaction and token=="reviewer-session" and category=="RESEARCH" and scope=="claim:claim-1"
    if not self.checked:raise PermissionError()
    return SimpleNamespace(agent_id="qualified-reviewer")
  authority=ReviewerAuthority()
  result=self.r.promote_claim_authenticated(claim_id="claim-1",owner_token="owner",
   reviewer_session="reviewer-session",reviewer_authority=authority,knowledge_ref="kb:claim-1")
  self.assertTrue(authority.checked)
  self.assertEqual(result["status"],"PROMOTED_WITH_OWNER_APPROVAL")
  with sqlite3.connect(self.db) as db:
   self.assertEqual(("CORROBORATED",),db.execute("SELECT status FROM research_claims WHERE claim_id='claim-1'").fetchone())
   self.assertEqual(("owner","qualified-reviewer"),db.execute(
    "SELECT approved_by,reviewer_id FROM research_promotions WHERE claim_id='claim-1'").fetchone())
  with self.assertRaises(ValueError):
   self.r.promote_claim_authenticated(claim_id="claim-1",owner_token="owner",
    reviewer_session="reviewer-session",reviewer_authority=authority,knowledge_ref="kb:claim-1")

 def test_authenticated_promotion_rejects_revoked_owner_or_unqualified_reviewer_without_mutation(self):
  self.source("deny-a","group-a");self.source("deny-b","group-b")
  self.evidence("deny-e1","deny-a","SUPPORTS");self.evidence("deny-e2","deny-b","SUPPORTS")
  class ReviewerAuthority:
   def verify_reviewer_in_transaction(self,token,*,category,scope,_connection):
    if token!="reviewer-session" or not _connection.in_transaction:raise PermissionError()
    return SimpleNamespace(agent_id="qualified-reviewer")
  with self.assertRaises(PermissionError):
   self.r.promote_claim_authenticated(claim_id="claim-1",owner_token="revoked",
    reviewer_session="reviewer-session",reviewer_authority=ReviewerAuthority(),knowledge_ref="kb:deny")
  with self.assertRaises(PermissionError):
   self.r.promote_claim_authenticated(claim_id="claim-1",owner_token="owner",
    reviewer_session="reviewer-session",reviewer_authority=object(),knowledge_ref="kb:deny")
  with sqlite3.connect(self.db) as db:
   self.assertEqual(0,db.execute("SELECT COUNT(*) FROM research_promotions WHERE claim_id='claim-1'").fetchone()[0])
   self.assertEqual("UNVERIFIED",db.execute("SELECT status FROM research_claims WHERE claim_id='claim-1'").fetchone()[0])

 def test_authenticated_promotion_rolls_back_assessment_and_promotion_on_ledger_failure(self):
  self.source("fail-a","group-a");self.source("fail-b","group-b")
  self.evidence("fail-e1","fail-a","SUPPORTS");self.evidence("fail-e2","fail-b","SUPPORTS")
  class ReviewerAuthority:
   def verify_reviewer_in_transaction(self,token,*,category,scope,_connection):
    return SimpleNamespace(agent_id="qualified-reviewer")
  original=self.ledger.append_in_transaction
  calls={"count":0}
  def fail_second(db,**kwargs):
   calls["count"]+=1
   if calls["count"]==2:raise RuntimeError("promotion ledger failure")
   return original(db,**kwargs)
  with patch.object(self.ledger,"append_in_transaction",side_effect=fail_second):
   with self.assertRaisesRegex(RuntimeError,"promotion ledger failure"):
    self.r.promote_claim_authenticated(claim_id="claim-1",owner_token="owner",
     reviewer_session="reviewer-session",reviewer_authority=ReviewerAuthority(),knowledge_ref="kb:fail")
  with sqlite3.connect(self.db) as db:
   self.assertEqual(0,db.execute("SELECT COUNT(*) FROM research_promotions WHERE claim_id='claim-1'").fetchone()[0])
   self.assertEqual("UNVERIFIED",db.execute("SELECT status FROM research_claims WHERE claim_id='claim-1'").fetchone()[0])



class RealResearchAuthorityIntegrationTests(unittest.TestCase):
 def setUp(self):
  self.tmp= tempfile.TemporaryDirectory()
  self.database=Path(self.tmp.name)/"wi.sqlite"
  self.owner_sessions=OwnerSessionAuthority(b"o"*32,self.database,owner_id="FGT")
  self.runtime_sessions=SessionAuthority(
   b"r"*32,[AgentPrincipal("researcher-1","v1",("research",),("evidence-review",))],
   self.database)
  self.owner_token=self.owner_sessions.issue()
  self.reviewer_token=self.runtime_sessions.issue("researcher-1")
  self.ledger=EventLedger(self.database)
  self.reviewer_authority=OwnerGrantedReviewerAuthority(
   self.database,owner_sessions=self.owner_sessions,
   runtime_sessions=self.runtime_sessions,owner_id="FGT")
  self.r=ResearchIntelligence(
   self.database,self.ledger,owner_id="FGT",owner_sessions=self.owner_sessions)
  self.r.reviewer_authority=self.reviewer_authority
  self.r.create_claim(
   claim_id="claim-1",statement="An independently verifiable test claim",
   domain="test-research",created_by="research-submitter")
  self.grant_id=None

 def tearDown(self):
  self.tmp.cleanup()

 def _seed_evidence(self):
  for source_id,group,evidence_id in (
   ("source-a","publisher-a","evidence-a"),
   ("source-b","publisher-b","evidence-b"),
  ):
   self.r.register_source(
    source_id=source_id,url=f"https://example.org/{source_id}",
    title=source_id,publisher=source_id,
    content_hash=hashlib.sha256(source_id.encode()).hexdigest(),
    source_group=group,registered_by="trusted-intake")
   self.r.add_evidence(
    evidence_id=evidence_id,claim_id="claim-1",source_id=source_id,
    relation="SUPPORTS",excerpt="A bounded evidence excerpt",
    locator="paragraph:1",reviewer_id="research-submitter")

 def _grant_research_scope(self):
  self.grant_id=self.reviewer_authority.grant(
   owner_session=self.owner_token,reviewer_session=self.reviewer_token,
   categories=["RESEARCH"],asset_scopes=["claim:claim-1"],
   clearance="RESEARCH-REVIEW-L1",
   approval_evidence_ref="owner-decision:claim-1")

 def _review_both_sources(self):
  for evidence_id in ("evidence-a","evidence-b"):
   result=self.r.review_evidence_authenticated(
    evidence_id=evidence_id,reviewer_session=self.reviewer_token,accept=True)
   self.assertEqual("ACCEPTED",result["review_status"])
   self.assertEqual("researcher-1",result["reviewer_id"])

 def _prepare_corroborated_claim(self):
  self._seed_evidence()
  self._grant_research_scope()
  self._review_both_sources()

 def test_real_owner_runtime_reviewer_research_and_ledger_compose_end_to_end(self):
  self._prepare_corroborated_claim()
  result=self.r.promote_claim_authenticated(
   claim_id="claim-1",owner_token=self.owner_token,
   reviewer_session=self.reviewer_token,knowledge_ref="knowledge:claim-1")
  self.assertEqual("PROMOTED_WITH_OWNER_APPROVAL",result["status"])
  with sqlite3.connect(self.database) as db:
   self.assertEqual(
    ("CORROBORATED",),
    db.execute("SELECT status FROM research_claims WHERE claim_id='claim-1'").fetchone())
   self.assertEqual(
    ("FGT","researcher-1"),
    db.execute("SELECT approved_by,reviewer_id FROM research_promotions WHERE claim_id='claim-1'").fetchone())
   self.assertEqual(
    2,db.execute(
     "SELECT COUNT(*) FROM ledger_events WHERE event_type='research.evidence.reviewed' "
     "AND correlation_id='claim-1' AND actor_id='researcher-1'").fetchone()[0])
   self.assertEqual(
    1,db.execute(
     "SELECT COUNT(*) FROM ledger_events WHERE event_type='research.claim.promoted' "
     "AND aggregate_id='claim-1' AND actor_id='FGT'").fetchone()[0])

 def test_real_owner_session_authenticates_all_three_research_intake_facades(self):
  source=self.r.register_source_authenticated(
   source_id="owner-source",url="https://example.org/owner-source",
   title="Owner source",publisher="Owner publisher",
   content_hash=hashlib.sha256(b"owner-source").hexdigest(),
   source_group="owner-publisher",owner_token=self.owner_token)
  self.assertEqual("FGT",source["registered_by"])
  claim=self.r.create_claim_authenticated(
   claim_id="owner-claim",statement="Owner-authenticated claim",
   domain="test-research",owner_token=self.owner_token)
  self.assertEqual("FGT",claim["created_by"])
  evidence=self.r.add_evidence_authenticated(
   evidence_id="owner-evidence",claim_id="owner-claim",source_id="owner-source",
   relation="SUPPORTS",excerpt="Owner-submitted evidence",locator="paragraph:1",
   owner_token=self.owner_token)
  self.assertEqual("PENDING",evidence["review_status"])
  with sqlite3.connect(self.database) as db:
   actors=db.execute(
    "SELECT actor_id FROM ledger_events WHERE aggregate_id IN "
    "('owner-source','owner-claim','owner-evidence') ORDER BY rowid").fetchall()
   self.assertEqual([("FGT",),("FGT",),("FGT",)],actors)
   self.assertEqual(("FGT",),db.execute(
    "SELECT reviewer_id FROM claim_evidence WHERE evidence_id='owner-evidence'").fetchone())
  self.owner_sessions.revoke(self.owner_token)
  with self.assertRaises(Exception):
   self.r.create_claim_authenticated(
    claim_id="revoked-owner-claim",statement="Must not be written",
    domain="test-research",owner_token=self.owner_token)
  with sqlite3.connect(self.database) as db:
   self.assertEqual(0,db.execute(
    "SELECT COUNT(*) FROM research_claims WHERE claim_id='revoked-owner-claim'").fetchone()[0])

 def test_revoked_real_reviewer_grant_blocks_promotion_without_mutation(self):
  self._prepare_corroborated_claim()
  self.reviewer_authority.revoke(
   owner_session=self.owner_token,grant_id=self.grant_id,
   reason="integration regression: revoked reviewer grant")
  with self.assertRaises(RuntimeError):
   self.r.promote_claim_authenticated(
    claim_id="claim-1",owner_token=self.owner_token,
    reviewer_session=self.reviewer_token,knowledge_ref="knowledge:claim-1")
  with sqlite3.connect(self.database) as db:
   self.assertEqual(
    ("UNVERIFIED",),
    db.execute("SELECT status FROM research_claims WHERE claim_id='claim-1'").fetchone())
   self.assertEqual(
    0,db.execute("SELECT COUNT(*) FROM research_promotions WHERE claim_id='claim-1'").fetchone()[0])

 def test_revoked_real_owner_session_blocks_promotion_without_mutation(self):
  self._prepare_corroborated_claim()
  self.owner_sessions.revoke(self.owner_token)
  with self.assertRaises(Exception):
   self.r.promote_claim_authenticated(
    claim_id="claim-1",owner_token=self.owner_token,
    reviewer_session=self.reviewer_token,knowledge_ref="knowledge:claim-1")
  with sqlite3.connect(self.database) as db:
   self.assertEqual(
    ("UNVERIFIED",),
    db.execute("SELECT status FROM research_claims WHERE claim_id='claim-1'").fetchone())
   self.assertEqual(
    0,db.execute("SELECT COUNT(*) FROM research_promotions WHERE claim_id='claim-1'").fetchone()[0])

 def test_revoked_real_runtime_session_blocks_evidence_review_without_mutation(self):
  self._seed_evidence()
  self._grant_research_scope()
  self.runtime_sessions.revoke_session(self.reviewer_token)
  with self.assertRaises(PermissionError):
   self.r.review_evidence_authenticated(
    evidence_id="evidence-a",reviewer_session=self.reviewer_token,accept=True)
  with sqlite3.connect(self.database) as db:
   self.assertEqual(
    ("PENDING",),
    db.execute("SELECT review_status FROM claim_evidence WHERE evidence_id='evidence-a'").fetchone())
   self.assertEqual(
    0,db.execute(
     "SELECT COUNT(*) FROM ledger_events WHERE event_type='research.evidence.reviewed' "
     "AND aggregate_id='evidence-a'").fetchone()[0])
