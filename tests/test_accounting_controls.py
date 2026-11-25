import hashlib, sqlite3, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace

from wi.accounting import DoubleEntryBook, AccountingError
from wi.accounting_policy_registry import AccountingPolicyRegistry
from wi.accounting_chart_templates import AccountingChartTemplateRegistry
from wi.accounting_controls import AccountingControlService, AccountingControlError


class OwnerSessions:
    def verify(self, token):
        if token != "owner":
            raise PermissionError("bad owner")
        return SimpleNamespace(owner_id="FGT")


class RuntimeSessions:
    def verify(self, token):
        if token != "accountant":
            raise PermissionError("bad agent")
        return {}, SimpleNamespace(agent_id="ACCOUNTANT_1", departments=("accounting",))


class AccountingControlTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "wi.sqlite")
        self.owner, self.runtime = OwnerSessions(), RuntimeSessions()
        self.book = DoubleEntryBook(self.db)
        self.policies = AccountingPolicyRegistry(self.db, owner_sessions=self.owner,
                                                  runtime_sessions=self.runtime, owner_id="FGT")
        policy = self.policies.create_policy(owner_session="owner", entity_key="WI_OPERATING",
            version=1, legal_entity_evidence_ref="entity:evidence", jurisdiction_code="GR",
            fiscal_year_start="01-01", accounting_basis="ACCRUAL", functional_currency="EUR",
            reporting_currency="EUR", accountant_review_ref="accountant:qualification",
            tax_adviser_review_ref="tax-adviser:qualification")
        self.policies.review_policy(agent_token="accountant", policy_id=policy["policy_id"],
            decision="APPROVE_POLICY_DRAFT", rationale="Independent policy review",
            evidence_ref="policy:review", conflict_of_interest=False,
            conflict_declaration_ref="conflict:none")
        self.policies.approve_internal_bookkeeping(owner_session="owner",
            policy_id=policy["policy_id"], approval_evidence_ref="FGT:policy-approval")
        self.policy_id = policy["policy_id"]
        self.charts = AccountingChartTemplateRegistry(self.db, owner_sessions=self.owner,
            runtime_sessions=self.runtime, accounting=self.book, policy_registry=self.policies,
            owner_id="FGT")
        accounts = [
            {"account_code":"1000","name":"Cash and bank","account_type":"ASSET","normal_balance":"DEBIT"},
            {"account_code":"2000","name":"Accounts payable","account_type":"LIABILITY","normal_balance":"CREDIT"},
            {"account_code":"3000","name":"Opening equity","account_type":"EQUITY","normal_balance":"CREDIT"},
            {"account_code":"4000","name":"Revenue","account_type":"REVENUE","normal_balance":"CREDIT"},
            {"account_code":"5000","name":"Operating expenses","account_type":"EXPENSE","normal_balance":"DEBIT"}]
        chart = self.charts.create_draft(owner_session="owner", policy_id=self.policy_id,
            template_name="WI operating chart", version=1, accounts=accounts,
            source_evidence_ref="chart:source")
        self.charts.review(agent_token="accountant", template_id=chart["template_id"],
            decision="APPROVE_TEMPLATE", rationale="Independent chart review",
            evidence_ref="chart:review", conflict_of_interest=False,
            conflict_declaration_ref="conflict:none")
        self.charts.approve_template(owner_session="owner", template_id=chart["template_id"],
            approval_evidence_ref="FGT:chart-approval")
        self.template_id = chart["template_id"]
        self.controls = AccountingControlService(self.db, owner_sessions=self.owner,
            runtime_sessions=self.runtime, accounting=self.book, chart_templates=self.charts,
            policy_registry=self.policies, owner_id="FGT")

    def tearDown(self):
        self.tmp.cleanup()

    def apply(self):
        return self.controls.apply_chart(owner_session="owner", template_id=self.template_id,
            evidence_ref="FGT:chart-application")

    def opening(self, **overrides):
        values = {"owner_session":"owner", "policy_id":self.policy_id,
            "template_id":self.template_id, "effective_date":"2026-01-01", "currency":"EUR",
            "lines":[{"account_code":"1000","side":"DEBIT","amount_minor":12500,"memo":"Opening cash"},
                     {"account_code":"3000","side":"CREDIT","amount_minor":12500,"memo":"Opening equity"}],
            "source_evidence_ref":"opening:source", "source_sha256":hashlib.sha256(b"opening evidence").hexdigest(),
            "idempotency_key":"opening:2026-01:EUR"}
        values.update(overrides)
        return self.controls.create_opening_balance(**values)

    def test_apply_chart_is_idempotent_and_does_not_create_balances(self):
        result = self.apply()
        self.assertEqual("APPLIED_NO_OPENING_BALANCES", result["status"])
        again = self.apply()
        self.assertEqual("APPLIED_IDEMPOTENT", again["status"])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(5, db.execute("SELECT COUNT(*) FROM accounts").fetchone()[0])
            self.assertEqual(0, db.execute("SELECT COUNT(*) FROM journal_entries").fetchone()[0])

    def test_opening_balance_requires_review_and_fgt_posting(self):
        self.apply()
        draft = self.opening()
        self.assertEqual("DRAFT", draft["status"])
        with self.assertRaises(AccountingControlError):
            self.controls.approve_and_post_opening_balance(owner_session="owner",
                opening_id=draft["opening_id"], approval_evidence_ref="FGT:approval")
        reviewed = self.controls.review_opening_balance(agent_token="accountant",
            opening_id=draft["opening_id"], decision="APPROVE_OPENING_BALANCE",
            rationale="Evidence and mapping reviewed", evidence_ref="accountant:opening-review",
            conflict_of_interest=False, conflict_declaration_ref="conflict:none")
        self.assertEqual("REVIEWED_NOT_FGT_APPROVED", reviewed["status"])
        posted = self.controls.approve_and_post_opening_balance(owner_session="owner",
            opening_id=draft["opening_id"], approval_evidence_ref="FGT:opening-approval")
        self.assertEqual("POSTED", posted["status"])
        journal = self.book.get_journal(posted["journal_id"])
        self.assertEqual("POSTED", journal["status"])
        self.assertEqual(12500, self.book.trial_balance(currency="EUR")[0]["debits_minor"])
        again = self.controls.approve_and_post_opening_balance(owner_session="owner",
            opening_id=draft["opening_id"], approval_evidence_ref="FGT:opening-approval")
        self.assertTrue(again["idempotent"])

    def test_opening_balance_idempotency_binds_entire_payload(self):
        self.apply()
        self.opening()
        with self.assertRaises(AccountingControlError):
            self.opening(lines=[{"account_code":"1000","side":"DEBIT","amount_minor":13000,"memo":"Changed"},
                                {"account_code":"3000","side":"CREDIT","amount_minor":13000,"memo":"Changed"}])

    def test_unbalanced_or_unapproved_chart_opening_rejected(self):
        with self.assertRaises(AccountingControlError):
            self.opening()
        self.apply()
        with self.assertRaises(AccountingControlError):
            self.opening(lines=[{"account_code":"1000","side":"DEBIT","amount_minor":100,"memo":""},
                                {"account_code":"3000","side":"CREDIT","amount_minor":99,"memo":""}])

    def test_period_close_blocks_pending_opening_and_new_drafts(self):
        self.apply()
        draft = self.opening()
        with self.assertRaises(AccountingControlError):
            self.controls.set_period_lock(owner_session="owner", period="2026-01",
                closed=True, evidence_ref="FGT:close-period")
        self.controls.review_opening_balance(agent_token="accountant", opening_id=draft["opening_id"],
            decision="APPROVE_OPENING_BALANCE", rationale="Review", evidence_ref="review:opening",
            conflict_of_interest=False, conflict_declaration_ref="conflict:none")
        self.controls.approve_and_post_opening_balance(owner_session="owner",
            opening_id=draft["opening_id"], approval_evidence_ref="FGT:opening")
        self.controls.set_period_lock(owner_session="owner", period="2026-01",
            closed=True, evidence_ref="FGT:close-period")
        with self.assertRaises(AccountingControlError):
            self.opening(effective_date="2026-01-15", idempotency_key="opening:late")

    def test_closed_period_blocks_general_journal_posting_and_creation(self):
        self.apply()
        draft=self.book.create_journal(currency="EUR",description="Pre-close draft",
            source_reference="journal:source",idempotency_key="journal:pre-close",
            effective_date="2026-01-15",
            lines=[{"account_code":"1000","side":"DEBIT","amount_minor":100,"memo":""},
                   {"account_code":"3000","side":"CREDIT","amount_minor":100,"memo":""}])
        self.controls.set_period_lock(owner_session="owner",period="2026-01",closed=True,
            evidence_ref="FGT:period-lock")
        with self.assertRaises(AccountingError):
            self.book.post_journal(draft)
        with self.assertRaises(AccountingError):
            self.book.create_journal(currency="EUR",description="Late draft",
                source_reference="journal:late",idempotency_key="journal:late",
                effective_date="2026-01-20",
                lines=[{"account_code":"1000","side":"DEBIT","amount_minor":100,"memo":""},
                       {"account_code":"3000","side":"CREDIT","amount_minor":100,"memo":""}])

    def test_forged_owner_and_reviewer_are_rejected(self):
        with self.assertRaises(PermissionError):
            self.controls.list_openings(owner_session="forged")
        with self.assertRaises(PermissionError):
            self.controls.review_opening_balance(agent_token="forged", opening_id="missing",
                decision="APPROVE_OPENING_BALANCE", rationale="x", evidence_ref="x",
                conflict_of_interest=False, conflict_declaration_ref="x")


if __name__ == "__main__":
    unittest.main()
