import hashlib, tempfile, unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from types import SimpleNamespace

from wi.accounting import DoubleEntryBook
from wi.accounting_document_registry import AccountingDocumentRegistry
from wi.treasury_compartments import TreasuryCompartmentRegistry
from wi.cash_flow_forecast import CashFlowForecastService, CashFlowForecastError


class Owner:
    def __init__(self,database): self.database=str(Path(database).resolve());self.revoked=False
    def verify(self,token,*,_connection=None):
        if _connection is not None and not _connection.in_transaction:
            raise AssertionError("Owner verification must share cash-flow snapshot")
        if token!="owner" or self.revoked: raise PermissionError()
        return SimpleNamespace(owner_id="FGT")


class Runtime:
    def __init__(self,database): self.database=str(Path(database).resolve())
    def verify(self,token,*,_connection=None):
        if _connection is not None and not _connection.in_transaction:
            raise AssertionError("Reviewer verification must share treasury transaction")
        if token!="reviewer": raise PermissionError()
        return {}, SimpleNamespace(agent_id="ACCOUNTANT", departments=("accounting",))


class CashFlowForecastTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
        self.owner,self.runtime=Owner(self.db),Runtime(self.db)
        self.book=DoubleEntryBook(self.db)
        self.documents=AccountingDocumentRegistry(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime)
        self.treasury=TreasuryCompartmentRegistry(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime)
        self.service=CashFlowForecastService(self.db,owner_sessions=self.owner,accounting=self.book,
            treasury_registry=self.treasury)
        self.due=(datetime.now(timezone.utc).date()+timedelta(days=2)).isoformat()

    def tearDown(self): self.tmp.cleanup()

    def document(self,kind,amount,seed):
        row=self.documents.record_document(owner_session="owner",entity_key="WI_OPERATING",
            document_type=kind,counterparty_ref_hash=hashlib.sha256(seed.encode()).hexdigest(),
            document_reference=seed,document_date=self.due,due_date=self.due,currency="EUR",
            source_stated_gross_minor=amount,source_stated_tax_minor=None,expense_category=None,
            source_evidence_ref="document:"+seed,source_document_sha256=hashlib.sha256((seed+"-doc").encode()).hexdigest())
        self.documents.review_document(agent_token="reviewer",document_id=row["document_id"],
            decision="REVIEW_SOURCE",rationale="Source reviewed",evidence_ref="review:"+seed,
            conflict_of_interest=False,conflict_declaration_ref="conflict:none")
        self.documents.approve_for_bookkeeping(owner_session="owner",document_id=row["document_id"],
            approval_evidence_ref="FGT:"+seed)
        return row

    def forecast(self,**overrides):
        args={"owner_session":"owner","currency":"EUR","horizon_days":30,
            "baseline_evidence_ref":"FGT:scenario-assumptions",
            "inflow_best_bps":10000,"inflow_base_bps":8000,"inflow_worst_bps":5000,
            "outflow_best_bps":10000,"outflow_base_bps":10000,"outflow_worst_bps":12000}
        args.update(overrides)
        return self.service.forecast(**args)

    def test_owner_revocation_is_checked_inside_cash_flow_snapshot(self):
        self.owner.revoked=True
        with self.assertRaises(PermissionError):
            self.forecast()

    def test_cash_flow_authorities_must_share_canonical_database(self):
        other=Owner(Path(self.tmp.name)/"other.sqlite")
        with self.assertRaises(ValueError):
            CashFlowForecastService(self.db,owner_sessions=other,accounting=self.book,
                treasury_registry=self.treasury)

    def test_scenarios_use_only_approved_due_date_evidence_and_keep_cash_unverified(self):
        self.document("CUSTOMER_INVOICE_EVIDENCE",10000,"customer-invoice")
        self.document("SUPPLIER_INVOICE",4000,"supplier-invoice")
        result=self.forecast()
        self.assertEqual(10000,result["scheduled_customer_invoice_evidence_minor"])
        self.assertEqual(4000,result["scheduled_supplier_invoice_evidence_minor"])
        self.assertEqual(8000,result["scenarios"]["base"]["inflows_minor"])
        self.assertEqual(4000,result["scenarios"]["base"]["outflows_minor"])
        self.assertIsNone(result["opening_ledger_balance_minor"])
        self.assertEqual("NOT_VERIFIED",result["actual_cash"])
        self.assertEqual("NOT_COMPUTED",result["profit"])

    def test_scenario_factor_ordering_is_explicit_and_validated(self):
        with self.assertRaises(CashFlowForecastError):
            self.forecast(inflow_best_bps=5000,inflow_base_bps=8000)
        with self.assertRaises(CashFlowForecastError):
            self.forecast(outflow_worst_bps=9000)

    def test_owner_authentication_and_horizon_are_required(self):
        with self.assertRaises(PermissionError):
            self.forecast(owner_session="forged")
        with self.assertRaises(CashFlowForecastError):
            self.forecast(horizon_days=0)


if __name__=="__main__": unittest.main()
