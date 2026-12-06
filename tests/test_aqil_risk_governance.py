from __future__ import annotations
import sqlite3,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.aqil_risk_governance import AQILRiskGovernance,AQILRiskGovernanceError
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal,SessionAuthority

class Owner:
 def __init__(self,database):self.database=database
 def verify(self,t,*,_connection=None):
  if t!="owner":raise PermissionError()
  if _connection is None or not _connection.in_transaction:raise PermissionError("transaction required")
  return SimpleNamespace(owner_id="FGT")
class Agents:
 def __init__(self,database):self.database=database
 def verify(self,t,*,_connection=None):
  if _connection is None or not _connection.in_transaction:raise PermissionError("transaction required")
  table={"audit":("auditor-1",["global-audit"]),
   "finance":("auditor-2",["financial-audit"]),
   "security":("auditor-3",["compliance"])}
  if t not in table:raise PermissionError()
  aid,depts=table[t]
  return object(),SimpleNamespace(agent_id=aid,departments=depts)

class AQILRiskGovernanceTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.db=str(Path(self.temp.name)/"aqil.sqlite3")
  with sqlite3.connect(self.db) as db:
   db.execute("CREATE TABLE aqil_experiment_manifests(experiment_id TEXT PRIMARY KEY,manifest_sha256 TEXT NOT NULL)")
   db.execute("INSERT INTO aqil_experiment_manifests VALUES('exp-1',?)",("a"*64,))
  self.gov=AQILRiskGovernance(self.db,owner_sessions=Owner(self.db),runtime_sessions=Agents(self.db))
 def tearDown(self):self.temp.cleanup()
 def _review(self,token,scope,decision="APPROVE",conflict=False):
  return self.gov.review(agent_token=token,subject_type="EXPERIMENT",subject_id="exp-1",
   subject_sha256="a"*64,review_scope=scope,decision=decision,rationale="Independent bounded review",
   evidence_sha256="b"*64,conflict_of_interest=conflict,conflict_declaration_sha256="c"*64)
 def test_owner_and_runtime_authorities_attach_from_separate_operational_database(self):
  operational=Path(self.temp.name)/"wi-operating.sqlite3"
  owner=OwnerSessionAuthority(b"aqil-owner-authority-secret-32bytes",operational)
  runtime=SessionAuthority(b"aqil-runtime-authority-secret-32bytes",[
   AgentPrincipal("auditor","test:1",("global-audit",),("risk",),True,"C2",("OPERATIONS",))
  ],database=operational)
  owner_token=owner.issue()
  agent_token=runtime.issue("auditor")
  gov=AQILRiskGovernance(self.db,owner_sessions=owner,runtime_sessions=runtime)
  gov.review(agent_token=agent_token,subject_type="EXPERIMENT",subject_id="exp-1",
   subject_sha256="a"*64,review_scope="DATA_LINEAGE",decision="APPROVE",
   rationale="Attached authority review",evidence_sha256="b"*64,
   conflict_of_interest=False,conflict_declaration_sha256="c"*64)
  summary=gov.review_summary(owner_session=owner_token,subject_type="EXPERIMENT",subject_id="exp-1")
  self.assertEqual(len(summary["reviews"]),1)
  runtime.revoke_session(agent_token)
  with self.assertRaises(PermissionError):
   gov.review(agent_token=agent_token,subject_type="EXPERIMENT",subject_id="exp-1",
    subject_sha256="a"*64,review_scope="MODEL_RISK",decision="APPROVE",
    rationale="Revoked reviewer",evidence_sha256="d"*64,
    conflict_of_interest=False,conflict_declaration_sha256="e"*64)
  owner.revoke(owner_token)
  with self.assertRaises(PermissionError):
   gov.review_summary(owner_session=owner_token,subject_type="EXPERIMENT",subject_id="exp-1")

 def test_owner_and_runtime_authorities_must_share_operational_database(self):
  other=str(Path(self.temp.name)/"other-operational.sqlite3")
  with self.assertRaises(ValueError):
   AQILRiskGovernance(self.db,owner_sessions=Owner(self.db),runtime_sessions=Agents(other))

 def test_veto_blocks_owner_external_review_recommendation(self):
  self._review("audit","DATA_LINEAGE","VETO")
  summary=self.gov.review_summary(owner_session="owner",subject_type="EXPERIMENT",subject_id="exp-1")
  self.assertTrue(summary["risk_veto"])
  with self.assertRaises(PermissionError):
   self.gov.owner_decide(owner_session="owner",subject_type="EXPERIMENT",subject_id="exp-1",
    decision="RECOMMEND_FOR_EXTERNAL_REVIEW",rationale="continue",evidence_sha256="d"*64)
  result=self.gov.owner_decide(owner_session="owner",subject_type="EXPERIMENT",subject_id="exp-1",
   decision="REMEDIATE",rationale="address veto",evidence_sha256="d"*64)
  self.assertTrue(result["risk_veto_present"])
 def test_two_distinct_scopes_and_reviewers_needed_for_external_review(self):
  self._review("audit","DATA_LINEAGE")
  with self.assertRaises(PermissionError):
   self.gov.owner_decide(owner_session="owner",subject_type="EXPERIMENT",subject_id="exp-1",
    decision="RECOMMEND_FOR_EXTERNAL_REVIEW",rationale="send for counsel",evidence_sha256="d"*64)
  self._review("finance","MODEL_RISK")
  result=self.gov.owner_decide(owner_session="owner",subject_type="EXPERIMENT",subject_id="exp-1",
   decision="RECOMMEND_FOR_EXTERNAL_REVIEW",rationale="send for counsel",evidence_sha256="d"*64)
  self.assertEqual(result["external_review"],"RECOMMENDED_NOT_PERFORMED")
  self.assertEqual(result["research_promotion"],"NOT_AUTHORIZED")
 def test_conflicted_reviewer_must_recuse(self):
  with self.assertRaises(PermissionError):self._review("audit","DATA_LINEAGE","APPROVE",True)
  result=self._review("audit","DATA_LINEAGE","RECUSAL",True)
  self.assertEqual(result["decision"],"RECUSAL")
 def test_authorities_must_share_canonical_database(self):
  with self.assertRaises(ValueError):
   AQILRiskGovernance(self.db,owner_sessions=Owner(self.db),
    runtime_sessions=Agents(str(Path(self.temp.name)/"other.sqlite3")))
 def test_session_authorities_require_transaction_connection(self):
  with self.assertRaises(PermissionError):Owner(self.db).verify("owner")
  with self.assertRaises(PermissionError):Agents(self.db).verify("audit")
 def test_legal_rights_cannot_be_cleared_by_internal_agent(self):
  with self.assertRaises(PermissionError):self._review("audit","LEGAL_RIGHTS")
 def test_wrong_department_and_bad_subject_digest_are_rejected(self):
  with self.assertRaises(PermissionError):self._review("security","MODEL_RISK")
  with self.assertRaises(AQILRiskGovernanceError):
   self.gov.review(agent_token="audit",subject_type="EXPERIMENT",subject_id="exp-1",
    subject_sha256="f"*64,review_scope="DATA_LINEAGE",decision="APPROVE",
    rationale="bad digest",evidence_sha256="b"*64,conflict_of_interest=False,
    conflict_declaration_sha256="c"*64)

if __name__=="__main__":unittest.main()
