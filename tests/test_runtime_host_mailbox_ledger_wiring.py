import ast
import unittest
from pathlib import Path


class RuntimeHostMailboxLedgerWiringTests(unittest.TestCase):
    def test_runtime_host_injects_its_canonical_ledger_into_mailbox(self):
        source = Path(__file__).resolve().parents[1] / "src" / "wi" / "runtime_host.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        calls = [
            node for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "AgentMailbox"
        ]
        self.assertEqual(len(calls), 1, "Runtime host must have one explicit mailbox composition root")
        ledger_arguments = [
            keyword.value for keyword in calls[0].keywords if keyword.arg == "ledger"
        ]
        self.assertEqual(len(ledger_arguments), 1, "Mailbox must receive the host EventLedger explicitly")
        self.assertIsInstance(ledger_arguments[0], ast.Name)
        self.assertEqual(ledger_arguments[0].id, "ledger")

    def test_runtime_host_passes_the_same_mailbox_to_worker_construction(self):
        source = Path(__file__).resolve().parents[1] / "src" / "wi" / "runtime_host.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        calls = [
            node for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "AgentMailboxWorker"
        ]
        self.assertTrue(calls, "Runtime host must construct mailbox workers")
        self.assertTrue(
            any(
                node.args and isinstance(node.args[0], ast.Name)
                and node.args[0].id == "mailbox"
                for node in calls
            ),
            "Workers must receive the configured mailbox instance",
        )


if __name__ == "__main__":
    unittest.main()
