"""Static source guard for authenticated commercial EventLedger composition."""
import ast
from pathlib import Path
import unittest


class CommercialEventLedgerWiringTests(unittest.TestCase):
    def _production_constructor_calls(self, constructor_name):
        source_root = Path(__file__).resolve().parents[1] / "src" / "wi"
        calls = []
        for source in sorted(source_root.rglob("*.py")):
            tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == constructor_name
                ):
                    calls.append((source.relative_to(source_root).as_posix(), node))
        return calls

    def test_every_order_service_composition_injects_a_named_ledger(self):
        calls = self._production_constructor_calls("CommercialOrderService")
        self.assertTrue(calls, "A production CommercialOrderService composition must be inventoried")
        for path, call in calls:
            with self.subTest(path=path, line=call.lineno):
                ledger = [item.value for item in call.keywords if item.arg == "ledger"]
                self.assertEqual(1, len(ledger), "Every composition must inject EventLedger")
                self.assertIsInstance(ledger[0], ast.Name)
                self.assertEqual("ledger", ledger[0].id)

    def test_every_reconciliation_service_composition_injects_a_named_ledger(self):
        calls = self._production_constructor_calls("CommercialSettlementReconciliation")
        self.assertTrue(calls, "A production reconciliation composition must be inventoried")
        for path, call in calls:
            with self.subTest(path=path, line=call.lineno):
                ledger = [item.value for item in call.keywords if item.arg == "ledger"]
                self.assertEqual(1, len(ledger), "Every composition must inject EventLedger")
                self.assertIsInstance(ledger[0], ast.Name)
                self.assertEqual("ledger", ledger[0].id)


if __name__ == "__main__":
    unittest.main()
