import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "wi_scheduler_call_graph.py"
SPEC = importlib.util.spec_from_file_location("wi_scheduler_call_graph", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)
scan = MODULE.scan


class SchedulerCallGraphTests(unittest.TestCase):
    def test_inventory_finds_constructor_consumers_and_direct_queue_writer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src" / "wi").mkdir(parents=True)
            (root / "src" / "wi" / "host.py").write_text(
                "scheduler = TaskScheduler(db, ledger, missions, owner_id='FGT')\n",
                encoding="utf-8")
            (root / "src" / "wi" / "runtime.py").write_text(
                "class Runtime:\n"
                "    def run(self):\n"
                "        self.scheduler.claim_next(agent_id='a', runtime_version='v')\n"
                "        self.scheduler.review_submission(task_id='t')\n",
                encoding="utf-8")
            (root / "src" / "wi" / "dispatcher.py").write_text(
                "db.execute(\"INSERT INTO task_queue (task_id) VALUES (?)\", (task_id,))\n",
                encoding="utf-8")
            (root / "tests").mkdir()
            (root / "tests" / "test_aliases.py").write_text(
                "from wi.scheduler import TaskScheduler as Queue\n"
                "SQL = \"UPDATE task_queue SET status='QUEUED'\"\n"
                "db.execute(SQL)\n"
                "queue = Queue(db, ledger, missions, owner_id='FGT')\n",
                encoding="utf-8")
            report = scan(root)
            self.assertEqual(report["summary"]["python_modules"], 3)
            self.assertEqual(report["summary"]["python_files_scanned"], 4)
            self.assertEqual(report["summary"]["scheduler_constructors"], 2)
            self.assertEqual(
                {item["method"] for item in report["scheduler_calls"]},
                {"claim_next", "review_submission"})
            self.assertEqual(report["summary"]["task_queue_sql_writers"], 2)
            self.assertEqual(report["python_parse_errors"], [])


    def test_inventory_finds_unaliased_and_aliased_scheduler_module_imports(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src" / "wi").mkdir(parents=True)
            (root / "src" / "wi" / "module_imports.py").write_text(
                "import wi.scheduler\\n"
                "import wi.scheduler as scheduler_module\\n"
                "plain = wi.scheduler.TaskScheduler(db, ledger, missions, owner_id='FGT')\\n"
                "aliased = scheduler_module.TaskScheduler(db, ledger, missions, owner_id='FGT')\\n",
                encoding="utf-8")
            report = scan(root)
            self.assertEqual(report["summary"]["scheduler_constructors"], 2)
            self.assertEqual(report["python_parse_errors"], [])

    def test_inventory_reports_parse_errors_without_silently_skipping_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src" / "wi").mkdir(parents=True)
            (root / "src" / "wi" / "broken.py").write_text("def broken(:\n", encoding="utf-8")
            report = scan(root)
            self.assertEqual(report["summary"]["python_parse_errors"], 1)
            self.assertEqual(report["summary"]["python_files_scanned"], 1)
            self.assertEqual(report["python_parse_errors"][0]["path"], "src/wi/broken.py")


if __name__ == "__main__":
    unittest.main()
