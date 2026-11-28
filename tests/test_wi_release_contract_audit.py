from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "wi_release_contract_audit.py"
SPEC = importlib.util.spec_from_file_location("wi_release_contract_audit", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class ReleaseContractAuditTests(unittest.TestCase):
    def test_local_schema_reference_must_resolve_inside_repository(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            errors = []
            MODULE._walk_refs({"$ref": "missing.schema.json"}, "config/sample.schema.json", root, errors)
            self.assertTrue(any("unresolved local schema $ref" in item for item in errors))

    def test_acceptance_registry_rejects_duplicate_ids_and_pass_without_evidence(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = root / "config"
            config.mkdir()
            registry = {
                "items": [
                    {"id": "G0-01", "status": "PASS", "evidence": []},
                    {"id": "G0-01", "status": "IN_PROGRESS", "evidence": []},
                ]
            }
            (config / "master_continuation_acceptance.json").write_text(
                json.dumps(registry), encoding="utf-8"
            )
            errors = []
            result = MODULE._acceptance_errors(root, errors)
            self.assertEqual(result["records"], 2)
            self.assertEqual(result["unique_ids"], 1)
            self.assertTrue(any("Duplicate acceptance IDs" in item for item in errors))
            self.assertTrue(any("PASS without evidence" in item for item in errors))

    def test_route_inventory_reports_repeated_literal_paths_per_method(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "src" / "wi" / "mission_control.py"
            source.parent.mkdir(parents=True)
            source.write_text(
                "class Handler:\n"
                "    def do_GET(self):\n"
                "        if path == '/api/example':\n"
                "            return\n"
                "        if path == '/api/example':\n"
                "            return\n"
                "    def do_POST(self):\n"
                "        if request_path == '/api/example':\n"
                "            return\n",
                encoding="utf-8",
            )
            errors = []
            result = MODULE._route_inventory(root, errors)
            self.assertIn("/api/example", result["do_GET"]["duplicate_literal_routes"])
            self.assertNotIn("/api/example", result["do_POST"]["duplicate_literal_routes"])

    def test_only_local_index_assets_are_returned(self):
        html = (
            '<script src="/app.js"></script>'
            '<script src="https://cdn.example.test/library.js"></script>'
            '<link rel="stylesheet" href="/style.css">'
        )
        self.assertEqual(MODULE._local_asset_paths(Path("."), html), ["app.js", "style.css"])


if __name__ == "__main__":
    unittest.main()
