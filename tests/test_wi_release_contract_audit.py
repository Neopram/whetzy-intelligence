"""Regression tests for the read-only WI release-contract audit."""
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
    def test_candidate_config_and_index_contracts_are_consistent(self):
        report = MODULE.audit(ROOT)
        self.assertEqual(report["errors"], [], report["errors"])
        self.assertGreaterEqual(report["summary"]["config_json_files"], 60)
        self.assertEqual(report["summary"]["acceptance_items"], 213)
        self.assertEqual(report["summary"]["unique_acceptance_ids"], 213)

    def test_duplicate_acceptance_ids_are_rejected(self):
        errors = []
        MODULE.validate_acceptance_registry({
            "allowed_statuses": ["PASS","IN_PROGRESS"],
            "global_controls": {},
            "items": [
                {"id":"G0-01","status":"IN_PROGRESS","requirement":"a","evidence":[]},
                {"id":"G0-01","status":"IN_PROGRESS","requirement":"b","evidence":[]},
            ],
        }, errors, [])
        self.assertTrue(any("Duplicate acceptance IDs" in item for item in errors))

    def test_unresolved_local_schema_reference_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "config" / "schema.json"
            source.parent.mkdir(parents=True)
            source.write_text(json.dumps({"$ref":"missing.schema.json"}), encoding="utf-8")
            errors = []
            count = MODULE.audit_schema_refs(root,[source],errors)
            self.assertEqual(count,1)
            self.assertTrue(any("unresolved local $ref" in item for item in errors))

    def test_documentation_directory_links_are_valid(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            docs = root / "docs"
            (docs / "adr").mkdir(parents=True)
            index = docs / "INDEX.md"
            index.write_text("[Architecture decisions](adr/)\n", encoding="utf-8")
            errors = []
            checked = MODULE.audit_index_links(root, errors)
            self.assertEqual(checked, 1)
            self.assertEqual(errors, [])

    def test_asset_audit_uses_the_actual_module_asset_registry(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source_dir = root / "src" / "wi"
            ui_dir = root / "ui"
            source_dir.mkdir(parents=True)
            ui_dir.mkdir(parents=True)
            source = source_dir / "mission_control.py"
            source.write_text(
                'ASSETS = {"style.css": "text/css", "app.js": "text/javascript"}\\n'
                'def do_GET(self):\\n    asset = "app.js"\\n',
                encoding="utf-8",
            )
            (ui_dir / "index.html").write_text(
                '<link rel="stylesheet" href="/style.css">'
                '<script src="/app.js"></script>',
                encoding="utf-8",
            )
            (ui_dir / "style.css").write_text("body {}\\n", encoding="utf-8")
            (ui_dir / "app.js").write_text("const ready = true;\\n", encoding="utf-8")
            errors = []
            result = MODULE.audit_routes_and_assets(root, errors, [])
            self.assertEqual(result["assets"], 2)
            self.assertEqual(errors, [])

    def test_repeated_api_route_is_a_warning_not_an_automatic_delete(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/"src/wi").mkdir(parents=True)
            (root/"ui").mkdir(parents=True)
            (root/"docs").mkdir(parents=True)
            (root/"docs/INDEX.md").write_text("# Index\n",encoding="utf-8")
            (root/"ui/index.html").write_text("<html></html>",encoding="utf-8")
            (root/"src/wi/mission_control.py").write_text(
                'def do_GET(self):\n if path == "/api/example": pass\n if path == "/api/example": pass\n'
                'def do_POST(self):\n if path == "/api/other": pass\n',encoding="utf-8")
            warnings=[]
            errors=[]
            result=MODULE.audit_routes_and_assets(root,errors,warnings)
            self.assertEqual(errors,[])
            self.assertEqual(result["api_routes"],3)
            self.assertTrue(any("Repeated GET literal route" in x for x in warnings))


if __name__ == "__main__":
    unittest.main()
