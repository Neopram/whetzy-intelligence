import sqlite3,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.accounting import DoubleEntryBook
from wi.accounting_policy_registry import AccountingPolicyRegistry
from wi.accounting_chart_templates import AccountingChartTemplateRegistry
from wi.accounting_controls import AccountingControlService
from wi.accounting_period_close import AccountingPeriodCloseService,PeriodCloseError


class Owner:
 def __init__(self,database):self.database=str(Path(database).resolve());self.revoked=False
 def verify(self,t,*,_connection=None):
  if _connection is not None and not _connection.in_transaction:raise AssertionError("Owner auth must share period-close transaction")
  if t!="owner" or self.revoked:raise PermissionError()
  return SimpleNamespace(owner_id="FGT")
class Runtime:
 def __init__(self,database):self.database=str(Path(database).resolve());self.revoked=False
 def verify(self,t,*,_connection=None):
  if _connection is not None and not _connection.in_transaction:raise AssertionError("Reviewer auth must share period-close transaction")
  if t!="reviewer" or self.revoked:raise PermissionError()
  return {},SimpleNamespace(agent_id="AUDITOR",departments=("audit",))
class PeriodCloseTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
  self.owner,self.runtime=Owner(self.db),Runtime(self.db);self.book=DoubleEntryBook(self.db)
  self.policies=AccountingPolicyRegistry(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,owner_id="FGT")
  self.charts=AccountingChartTemplateRegistry(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,
   accounting=self.book,policy_registry=self.policies,owner_id="FGT")
  self.controls=AccountingControlService(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,
   accounting=self.book,chart_templates=self.charts,policy_registry=self.policies,owner_id="FGT")
  self.close=AccountingPeriodCloseService(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,
   accounting=self.book,accounting_controls=self.controls,owner_id="FGT")
 def tearDown(self):self.tmp.cleanup()
 def test_owner_revocation_is_checked_inside_prepare_and_approval_transactions(self):
  self.owner.revoked=True
  with self.assertRaises(PermissionError):
   self.close.prepare_close(owner_session="owner",period="2026-02",source_evidence_ref="close:source")
  self.owner.revoked=False
  draft=self.close.prepare_close(owner_session="owner",period="2026-02",source_evidence_ref="close:source")
  self.close.review(agent_token="reviewer",package_id=draft["package_id"],
   decision="APPROVE_CLOSE_PACKAGE",rationale="review",evidence_ref="audit:review",
   conflict_of_interest=False,conflict_declaration_ref="conflict:none")
  self.owner.revoked=True
  with self.assertRaises(PermissionError):
   self.close.approve_close(owner_session="owner",package_id=draft["package_id"],approval_evidence_ref="FGT:close")
  with sqlite3.connect(self.db) as db:
   self.assertIsNone(db.execute("SELECT 1 FROM accounting_period_locks WHERE period='2026-02'").fetchone())

 def test_reviewer_revocation_is_checked_inside_period_review_transaction(self):
  draft=self.close.prepare_close(owner_session="owner",period="2026-03",source_evidence_ref="close:source")
  self.runtime.revoked=True
  with self.assertRaises(PermissionError):
   self.close.review(agent_token="reviewer",package_id=draft["package_id"],
    decision="APPROVE_CLOSE_PACKAGE",rationale="review",evidence_ref="audit:review",
    conflict_of_interest=False,conflict_declaration_ref="conflict:none")

 def test_failed_snapshot_revalidation_rolls_back_period_lock(self):
  draft=self.close.prepare_close(owner_session="owner",period="2026-04",source_evidence_ref="close:source")
  self.close.review(agent_token="reviewer",package_id=draft["package_id"],
   decision="APPROVE_CLOSE_PACKAGE",rationale="review",evidence_ref="audit:review",
   conflict_of_interest=False,conflict_declaration_ref="conflict:none")
  original=self.close._snapshot
  def changed(period,*,_connection):
   result=original(period,_connection=_connection)
   result["exceptions"]["warnings"].append("CONCURRENT_LEDGER_CHANGE")
   return result
  self.close._snapshot=changed
  with self.assertRaises(PeriodCloseError):
   self.close.approve_close(owner_session="owner",package_id=draft["package_id"],approval_evidence_ref="FGT:close")
  self.close._snapshot=original
  with sqlite3.connect(self.db) as db:
   self.assertIsNone(db.execute("SELECT 1 FROM accounting_period_locks WHERE period='2026-04'").fetchone())
   status=db.execute("SELECT status FROM accounting_period_close_packages WHERE package_id=?",
    (draft["package_id"],)).fetchone()[0]
  self.assertEqual("REVIEWED_NOT_FGT_APPROVED",status)

 def test_period_close_requires_review_and_fgt_approval_then_locks_period(self):
  draft=self.close.prepare_close(owner_session="owner",period="2026-01",source_evidence_ref="close:source")
  self.assertEqual("DRAFT",draft["status"])
  reviewed=self.close.review(agent_token="reviewer",package_id=draft["package_id"],
   decision="APPROVE_CLOSE_PACKAGE",rationale="Ledger integrity reviewed",evidence_ref="audit:review",
   conflict_of_interest=False,conflict_declaration_ref="conflict:none")
  self.assertEqual("REVIEWED_NOT_FGT_APPROVED",reviewed["status"])
  closed=self.close.approve_close(owner_session="owner",package_id=draft["package_id"],
   approval_evidence_ref="FGT:period-close")
  self.assertEqual("CLOSED",closed["status"])
  package=self.close.get_package(owner_session="owner",package_id=draft["package_id"])
  self.assertEqual(draft["snapshot_sha256"],package["snapshot_sha256"])
  self.assertEqual("CLOSED",package["status"])
  with self.assertRaises(PeriodCloseError):
   self.close.prepare_close(owner_session="owner",period="2026-01",source_evidence_ref="close:again")
 def test_unposted_journal_drafts_are_critical_close_exceptions(self):
  self.book.create_account("1000","Cash","ASSET")
  self.book.create_account("3000","Equity","EQUITY")
  self.book.create_journal(currency="EUR",description="Draft",source_reference="journal:source",
   idempotency_key="journal:draft",effective_date="2026-01-10",
   lines=[{"account_code":"1000","side":"DEBIT","amount_minor":100,"memo":""},
          {"account_code":"3000","side":"CREDIT","amount_minor":100,"memo":""}])
  draft=self.close.prepare_close(owner_session="owner",period="2026-01",source_evidence_ref="close:source")
  self.assertIn("UNPOSTED_JOURNAL_DRAFTS",draft["critical_exceptions"])
  with self.assertRaises(PeriodCloseError):
   self.close.review(agent_token="reviewer",package_id=draft["package_id"],
    decision="APPROVE_CLOSE_PACKAGE",rationale="Cannot close with draft journal",
    evidence_ref="audit:review",conflict_of_interest=False,conflict_declaration_ref="conflict:none")
 def test_owner_authentication_is_required(self):
  with self.assertRaises(PermissionError):
   self.close.list_packages(owner_session="forged")
if __name__=="__main__":unittest.main()
