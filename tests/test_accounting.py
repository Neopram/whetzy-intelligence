import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.accounting import AccountingError, DoubleEntryBook, IdempotencyConflict


class DoubleEntryBookTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.book = DoubleEntryBook(Path(self.temp.name) / "accounting.sqlite3")
        self.book.create_account("1000", "Cash", "ASSET")
        self.book.create_account("3000", "Owner equity", "EQUITY")
        self.book.create_account("5000", "Operating expense", "EXPENSE")

    def journal(self, *, key="opening-1", debit=12500, credit=12500, currency="EUR"):
        return self.book.create_journal(
            currency=currency,
            description="Test opening journal",
            source_reference="test-fixture:opening",
            idempotency_key=key,
            lines=[
                {"account_code": "1000", "side": "DEBIT", "amount_minor": debit},
                {"account_code": "3000", "side": "CREDIT", "amount_minor": credit},
            ],
        )

    def test_balanced_posted_journal_appears_in_trial_balance(self):
        entry = self.journal()
        before = self.book.trial_balance(currency="EUR")
        self.assertTrue(all(row["debits_minor"] == 0 and row["credits_minor"] == 0 for row in before))
        self.book.post_journal(entry)
        after = {row["account_code"]: row for row in self.book.trial_balance(currency="EUR")}
        self.assertEqual(after["1000"]["debits_minor"], 12500)
        self.assertEqual(after["3000"]["credits_minor"], 12500)
        self.assertTrue(self.book.verify()["ok"])

    def test_unbalanced_entry_cannot_be_posted(self):
        entry = self.journal(debit=12500, credit=12000)
        with self.assertRaises(AccountingError):
            self.book.post_journal(entry)
        self.assertEqual(self.book.get_journal(entry)["status"], "DRAFT")
        self.assertEqual(self.book.trial_balance(currency="EUR")[0]["debits_minor"], 0)

    def test_posted_entries_and_lines_are_immutable(self):
        entry = self.journal()
        self.book.post_journal(entry)
        with sqlite3.connect(self.book.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE journal_entries SET description='tampered' WHERE entry_id=?", (entry,))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM journal_lines WHERE entry_id=?", (entry,))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM journal_entries WHERE entry_id=?", (entry,))

    def test_idempotency_replays_same_payload_and_rejects_different_payload(self):
        first = self.journal(key="same-request")
        replay = self.journal(key="same-request")
        self.assertEqual(first, replay)
        with self.assertRaises(IdempotencyConflict):
            self.journal(key="same-request", debit=15000, credit=15000)

    def test_reversal_is_a_new_balanced_entry(self):
        original = self.journal()
        self.book.post_journal(original)
        reversal = self.book.reverse_journal(
            original, source_reference="test-fixture:reversal",
            idempotency_key="reverse-opening-1",
        )
        self.book.post_journal(reversal)
        record = self.book.get_journal(reversal)
        self.assertEqual(record["reversal_of"], original)
        self.assertEqual(record["status"], "POSTED")
        rows = {row["account_code"]: row for row in self.book.trial_balance(currency="EUR")}
        self.assertEqual(rows["1000"]["normal_balance_minor"], 0)
        self.assertEqual(rows["3000"]["normal_balance_minor"], 0)

    def test_inactive_accounts_cannot_receive_new_journal_lines(self):
        self.book.set_account_active("1000", False)
        with self.assertRaises(AccountingError):
            self.journal(key="inactive-account")

    def test_draft_cannot_be_posted_after_account_is_deactivated(self):
        entry = self.journal(key="deactivated-before-post")
        self.book.set_account_active("1000", False)
        with self.assertRaises(AccountingError):
            self.book.post_journal(entry)
        self.assertEqual(self.book.get_journal(entry)["status"], "DRAFT")

    def test_currency_isolated_trial_balances(self):
        eur = self.journal(key="eur-opening")
        usd = self.book.create_journal(
            currency="USD", description="USD opening",
            source_reference="test-fixture:usd", idempotency_key="usd-opening",
            lines=[
                {"account_code": "1000", "side": "DEBIT", "amount_minor": 5000},
                {"account_code": "3000", "side": "CREDIT", "amount_minor": 5000},
            ],
        )
        self.book.post_journal(eur)
        self.book.post_journal(usd)
        eur_cash = next(row for row in self.book.trial_balance(currency="EUR") if row["account_code"] == "1000")
        usd_cash = next(row for row in self.book.trial_balance(currency="USD") if row["account_code"] == "1000")
        self.assertEqual(eur_cash["debits_minor"], 12500)
        self.assertEqual(usd_cash["debits_minor"], 5000)

    def test_deactivated_account_remains_in_historical_trial_balance(self):
        entry = self.journal(key="historical-balance")
        self.book.post_journal(entry)
        self.book.set_account_active("1000", False)
        cash = next(row for row in self.book.trial_balance(currency="EUR") if row["account_code"] == "1000")
        self.assertFalse(cash["active"])
        self.assertEqual(cash["debits_minor"], 12500)

    def test_in_memory_database_is_rejected(self):
        with self.assertRaises(ValueError):
            DoubleEntryBook(":memory:")

    def test_trial_balance_rejects_cumulative_account_overflow(self):
        amount = 2**62
        for index in range(2):
            entry = self.book.create_journal(
                currency="EUR", description="Large but valid journal",
                source_reference=f"test-fixture:large-{index}",
                idempotency_key=f"large-{index}",
                lines=[
                    {"account_code": "1000", "side": "DEBIT", "amount_minor": amount},
                    {"account_code": "3000", "side": "CREDIT", "amount_minor": amount},
                ],
            )
            self.book.post_journal(entry)
        with self.assertRaises(AccountingError):
            self.book.trial_balance(currency="EUR")

    def test_invalid_amount_and_source_hash_are_rejected(self):
        with self.assertRaises(AccountingError):
            self.book.create_journal(
                currency="EUR", description="bad", source_reference="test",
                idempotency_key="bad-amount",
                lines=[
                    {"account_code": "1000", "side": "DEBIT", "amount_minor": True},
                    {"account_code": "3000", "side": "CREDIT", "amount_minor": 1},
                ],
            )
        with self.assertRaises(AccountingError):
            self.book.create_journal(
                currency="EUR", description="bad hash", source_reference="test",
                idempotency_key="bad-hash",
                source_sha256="not-a-hash",
                lines=[
                    {"account_code": "1000", "side": "DEBIT", "amount_minor": 1},
                    {"account_code": "3000", "side": "CREDIT", "amount_minor": 1},
                ],
            )

    def test_account_normal_balance_must_match_account_type(self):
        with self.assertRaises(AccountingError):
            self.book.create_account("1999", "Misclassified asset", "ASSET", "CREDIT")
        with self.assertRaises(AccountingError):
            self.book.create_account("2999", "Misclassified liability", "LIABILITY", "DEBIT")

    def test_amounts_and_side_totals_fit_sqlite_signed_64_bit_integer(self):
        too_large = 2**63
        with self.assertRaises(AccountingError):
            self.book.create_journal(
                currency="EUR", description="oversized", source_reference="test",
                idempotency_key="oversized-line",
                lines=[
                    {"account_code": "1000", "side": "DEBIT", "amount_minor": too_large},
                    {"account_code": "3000", "side": "CREDIT", "amount_minor": too_large},
                ],
            )
        self.book.create_account("6000", "Second expense", "EXPENSE")
        self.book.create_account("7000", "Second equity", "EQUITY")
        with self.assertRaises(AccountingError):
            self.book.create_journal(
                currency="EUR", description="overflow total", source_reference="test",
                idempotency_key="oversized-side-total",
                lines=[
                    {"account_code": "1000", "side": "DEBIT", "amount_minor": 2**62},
                    {"account_code": "6000", "side": "DEBIT", "amount_minor": 2**62},
                    {"account_code": "3000", "side": "CREDIT", "amount_minor": 2**62},
                    {"account_code": "7000", "side": "CREDIT", "amount_minor": 2**62},
                ],
            )


if __name__ == "__main__":
    unittest.main()
