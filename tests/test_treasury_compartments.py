import tempfile, unittest
from pathlib import Path
from types import SimpleNamespace

from wi.accounting import DoubleEntryBook
from wi.accounting_policy_registry import AccountingPolicyRegistry
from wi.accounting_chart_templates import AccountingChartTemplateRegistry
from wi.accounting_controls import AccountingControlService
from wi.treasury_compartments import TreasuryCompartmentRegistry, TreasuryCompartmentError


class Owner:
    def verify(self, token):
        if token != "owner": raise PermissionError()
        return SimpleNamespace(owner_id="FGT")


class Runtime:
    def verify(self, token):
        if token != "reviewer": raise PermissionError()
        return {}, SimpleNamespace(agent_id="FINANCE_REVIEWER", departments=("accounting",))


class TreasuryCompartmentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
        self.owner,self.runtime=Owner(),Runtime();self.book=DoubleEntryBook(self.db)
        self.policies=AccountingPolicyRegistry(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,owner_id="FGT")
        policy=self.policies.create_policy(owner_session="owner",entity_key="WI_OPERATING",version=1,
            legal_entity_evidence_ref="entity:evidence",jurisdiction_code="GR",fiscal_year_start="01-01",
            accounting_basis="ACCRUAL",functional_currency="EUR",reporting_currency="EUR",
            accountant_review_ref="accountant:review",tax_adviser_review_ref="tax:review")
        self.policies.review_policy(agent_token="reviewer",policy_id=policy["policy_id"],
            decision="APPROVE_POLICY_DRAFT",rationale="Review",evidence_ref="policy:review",
            conflict_of_interest=False,conflict_declaration_ref="conflict:none")
        self.policies.approve_internal_bookkeeping(owner_session="owner",policy_id=policy["policy_id"],
            approval_evidence_ref="FGT:policy")
        self.charts=AccountingChartTemplateRegistry(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,
            accounting=self.book,policy_registry=self.policies,owner_id="FGT")
        chart=self.charts.create_draft(owner_session="owner",policy_id=policy["policy_id"],
            template_name="WI operating",version=1,
            accounts=[{"account_code":"1000","name":"Operating cash","account_type":"ASSET","normal_balance":"DEBIT"},
                      {"account_code":"3000","name":"Equity","account_type":"EQUITY","normal_balance":"CREDIT"}],
            source_evidence_ref="chart:source")
        self.charts.review(agent_token="reviewer",template_id=chart["template_id"],decision="APPROVE_TEMPLATE",
            rationale="Review",evidence_ref="chart:review",conflict_of_interest=False,
            conflict_declaration_ref="conflict:none")
        self.charts.approve_template(owner_session="owner",template_id=chart["template_id"],
            approval_evidence_ref="FGT:chart")
        self.controls=AccountingControlService(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime,
            accounting=self.book,chart_templates=self.charts,policy_registry=self.policies,owner_id="FGT")
        self.controls.apply_chart(owner_session="owner",template_id=chart["template_id"],evidence_ref="FGT:apply")
        self.registry=TreasuryCompartmentRegistry(self.db,owner_sessions=self.owner,runtime_sessions=self.runtime)

    def tearDown(self): self.tmp.cleanup()

    def draft(self,compartment="OPERATIONAL",version=1,limit=5000,account_codes=None):
        return self.registry.create_draft(owner_session="owner",compartment=compartment,version=version,
            currency="EUR",account_codes=account_codes or ["1000"],max_exposure_minor=limit,
            risk_limit_evidence_ref="risk:limit",classification_evidence_ref="classification:evidence",
            risk_notes="Internal read-only allocation label")

    def review_approve(self,draft):
        self.registry.review(agent_token="reviewer",compartment_id=draft["compartment_id"],
            decision="APPROVE_CLASSIFICATION",rationale="Independent review",evidence_ref="review:evidence",
            conflict_of_interest=False,conflict_declaration_ref="conflict:none")
        return self.registry.approve(owner_session="owner",compartment_id=draft["compartment_id"],
            approval_evidence_ref="FGT:treasury:approval")

    def test_requires_applied_chart_and_fgt_plus_independent_review(self):
        draft=self.draft()
        self.assertEqual("DRAFT",draft["status"])
        with self.assertRaises(TreasuryCompartmentError):
            self.registry.approve(owner_session="owner",compartment_id=draft["compartment_id"],
                approval_evidence_ref="FGT:approval")
        result=self.review_approve(draft)
        self.assertEqual("APPROVED_READ_ONLY_CLASSIFICATION",result["status"])
        self.assertEqual("DISABLED",result["execution"])

    def test_no_duplicate_active_account_assignment_across_compartments(self):
        self.review_approve(self.draft("OPERATIONAL"))
        second=self.draft("RESEARCH",account_codes=["1000"])
        self.registry.review(agent_token="reviewer",compartment_id=second["compartment_id"],
            decision="APPROVE_CLASSIFICATION",rationale="Review",evidence_ref="review:2",
            conflict_of_interest=False,conflict_declaration_ref="conflict:none")
        with self.assertRaises(TreasuryCompartmentError):
            self.registry.approve(owner_session="owner",compartment_id=second["compartment_id"],
                approval_evidence_ref="FGT:approval:2")

    def test_trading_defi_and_rewards_have_zero_risk_limit(self):
        with self.assertRaises(TreasuryCompartmentError):
            self.draft("TRADING",limit=1)
        with self.assertRaises(TreasuryCompartmentError):
            self.draft("DEFI_EXPOSURE",limit=100)

    def test_new_version_supersedes_previous_approved_version(self):
        first=self.draft("OPERATIONAL",version=1)
        self.review_approve(first)
        second=self.draft("OPERATIONAL",version=2)
        self.review_approve(second)
        rows=self.registry.list_compartments(owner_session="owner")
        states={x["version"]:x["status"] for x in rows}
        self.assertEqual("SUPERSEDED",states[1])
        self.assertEqual("APPROVED_READ_ONLY_CLASSIFICATION",states[2])

    def test_owner_authentication_is_required(self):
        with self.assertRaises(PermissionError):
            self.registry.list_compartments(owner_session="forged")


if __name__=="__main__": unittest.main()
