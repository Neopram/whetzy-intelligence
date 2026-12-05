import tempfile, unittest
from pathlib import Path
from types import SimpleNamespace

from wi.accounting import DoubleEntryBook
from wi.commercial_orders import CommercialOrderService
from wi.revenue_assurance import RevenueAssurance
from wi.financial_operations_workspace import FinancialOperationsWorkspace


class Owner:
    def __init__(self, database):
        self.database = str(Path(database).resolve())
        self.revoked = False
    def verify(self, token, *, _connection=None):
        if _connection is None or not _connection.in_transaction:
            raise AssertionError("Owner verification must share the financial read transaction")
        if token != "owner" or self.revoked:
            raise PermissionError()
        return SimpleNamespace(owner_id="FGT")


class FinancialOperationsWorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tmp.name) / "wi.sqlite")
        self.book = DoubleEntryBook(self.db)
        self.owner = Owner(self.db)
        self.orders = CommercialOrderService(self.db, owner_sessions=self.owner, owner_id="FGT")
        self.workspace = FinancialOperationsWorkspace(self.db, owner_sessions=self.owner,
            accounting=self.book, revenue_assurance=RevenueAssurance(self.db),
            order_service=self.orders, owner_id="FGT")

    def tearDown(self):
        self.tmp.cleanup()

    def test_revoked_owner_session_cannot_read_financial_snapshot(self):
        self.owner.revoked = True
        with self.assertRaises(PermissionError):
            self.workspace.snapshot(owner_session="owner")

    def test_owner_authority_must_share_financial_database(self):
        wrong = Owner(Path(self.tmp.name) / "other.sqlite")
        with self.assertRaises(ValueError):
            FinancialOperationsWorkspace(self.db, owner_sessions=wrong,
                accounting=self.book, revenue_assurance=RevenueAssurance(self.db),
                order_service=self.orders, owner_id="FGT")

    def test_snapshot_is_read_only_and_explicit_about_unverified_financial_states(self):
        self.book.create_account("1000", "Cash", "ASSET")
        self.book.create_account("3000", "Equity", "EQUITY")
        journal = self.book.create_journal(currency="EUR", description="Test opening",
            source_reference="test:evidence", idempotency_key="test:opening",
            lines=[{"account_code":"1000","side":"DEBIT","amount_minor":1000,"memo":""},
                   {"account_code":"3000","side":"CREDIT","amount_minor":1000,"memo":""}])
        self.book.post_journal(journal)
        snapshot = self.workspace.snapshot(owner_session="owner")
        self.assertTrue(snapshot["read_only"])
        self.assertTrue(snapshot["accounting_verification"]["ok"])
        self.assertEqual("NOT_VERIFIED", snapshot["actual_cash_position"])
        self.assertEqual("NOT_ASSESSED", snapshot["revenue_recognition"])
        self.assertEqual("UNASSESSED", snapshot["tax_vat"])
        self.assertEqual("NOT_COMPUTED", snapshot["distributable_profit"])
        self.assertEqual("DISABLED", snapshot["cash_movement"])
        self.assertEqual("NOT_CONFIGURED", snapshot["payment_event_verifier"])

    def test_owner_authentication_and_bounded_inventory(self):
        with self.assertRaises(PermissionError):
            self.workspace.snapshot(owner_session="forged")
        with self.assertRaises(ValueError):
            self.workspace.snapshot(owner_session="owner", limit=0)


if __name__ == "__main__":
    unittest.main()
