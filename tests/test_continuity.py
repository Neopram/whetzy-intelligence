import tempfile
import unittest
from pathlib import Path
from wi.ledger import EventLedger
from wi.continuity import inspect_history

class ContinuityTests(unittest.TestCase):
    def test_empty_history_is_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            report=inspect_history(EventLedger(Path(tmp)/"events.db"))
            self.assertTrue(report.chain_valid); self.assertEqual(report.event_count,0)

if __name__ == "__main__": unittest.main()
