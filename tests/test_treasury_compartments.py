import json, sqlite3, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace

from wi.accounting import DoubleEntryBook
from wi.accounting_policy_registry import AccountingPolicyRegistry
from wi.accounting_chart_templates import AccountingChartTemplateRegistry
from wi.accounting_controls import AccountingControlService
from wi.treasury_compartments import TreasuryCompartmentRegistry, TreasuryCompartmentError


class Owner:
    def __init__(self,database): self.database=str(Path(database).resolve());self.revoked=False
    def verify(self,token,*,_connection=None):
        if _connection is not None and not _connection.in_transaction:
            raise AssertionError("Owner verification must share treasury transaction")
        if token!="owner" or self.revoked: raise PermissionError()
        return SimpleNamespace(owner_id="FGT")


class Runtime:
    def __init__(self,database): self.database=str(Path(database).resolve());self.revoked=False
    def verify(self,token,*,_connection=None):
        if _connection is not None and not _connection.in_transaction:
            raise AssertionError("Reviewer verification must share treasury transaction")
        if token!="reviewer" or self.revoked: raise PermissionError()
        return {}, SimpleNamespace(agent_id="FINANCE_REVIEWER", departments=("accounting",))


class TreasuryCompartmentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=str(Path(self.tmp.name)/"wi.sqlite")
        self.owner,self.runtime=Owner(self.db),Runtime(self.db);self.book=DoubleEntryBook(self.db)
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
        with sqlite3.connect(self.db) as db:
            events=db.execute("""SELECT event_type,payload_json FROM treasury_compartment_events
                WHERE compartment_id=? AND event_type='TREASURY_COMPARTMENT_SUPERSEDED'""",
                (first["compartment_id"],)).fetchall()
        self.assertEqual(1,len(events))
        self.assertEqual("TREASURY_COMPARTMENT_SUPERSEDED",events[0][0])
        self.assertEqual(second["compartment_id"],
            json.loads(events[0][1])["superseded_by_compartment_id"])

    def test_owner_revocation_is_checked_inside_draft_and_approval_transactions(self):
        self.owner.revoked=True
        with self.assertRaises(PermissionError):
            self.draft()
        self.owner.revoked=False
        draft=self.draft()
        self.registry.review(agent_token="reviewer",compartment_id=draft["compartment_id"],
            decision="APPROVE_CLASSIFICATION",rationale="Independent review",evidence_ref="review:evidence",
            conflict_of_interest=False,conflict_declaration_ref="conflict:none")
        self.owner.revoked=True
        with self.assertRaises(PermissionError):
            self.registry.approve(owner_session="owner",compartment_id=draft["compartment_id"],
                approval_evidence_ref="FGT:treasury:approval")

    def test_reviewer_revocation_is_checked_inside_review_transaction(self):
        draft=self.draft()
        self.runtime.revoked=True
        with self.assertRaises(PermissionError):
            self.registry.review(agent_token="reviewer",compartment_id=draft["compartment_id"],
                decision="APPROVE_CLASSIFICATION",rationale="Independent review",evidence_ref="review:evidence",
                conflict_of_interest=False,conflict_declaration_ref="conflict:none")

    def test_owner_and_runtime_authorities_must_share_treasury_database(self):
        wrong=Owner(Path(self.tmp.name)/"other.sqlite")
        with self.assertRaises(ValueError):
            TreasuryCompartmentRegistry(self.db,owner_sessions=wrong,runtime_sessions=self.runtime)

    def test_list_compartments_supports_plain_shared_sqlite_transaction(self):
        self.draft()
        with sqlite3.connect(self.db) as db:
            db.execute("BEGIN")
            self.assertIsNone(db.row_factory)
            rows=self.registry.list_compartments(owner_session="owner",_connection=db)
            self.assertEqual(1,len(rows))
            self.assertEqual("OPERATIONAL",rows[0]["compartment"])
            self.assertEqual("DISABLED",rows[0]["execution"])
            self.assertIsNone(db.row_factory)

    def test_owner_authentication_is_required(self):
        with self.assertRaises(PermissionError):
            self.registry.list_compartments(owner_session="forged")


if __name__=="__main__": unittest.main()
