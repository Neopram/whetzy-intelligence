"""Regression tests for the unified verifier's exact-checkout integrity guard."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.verify_wi import _git_snapshot_integrity
from scripts.validate_config_schemas import audit


class GitSnapshotIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.before = {
            "available": True,
            "sha": "a" * 40,
            "branch": "execution/wi-code-config-closure-2026-12-04",
            "clean": True,
            "status_sha256": "b" * 64,
        }

    def test_identical_snapshots_are_accepted(self):
        result = _git_snapshot_integrity(self.before, dict(self.before))
        self.assertTrue(result["ok"])
        self.assertTrue(result["same_sha"])
        self.assertTrue(result["same_branch"])
        self.assertTrue(result["same_worktree"])

    def test_commit_change_is_rejected(self):
        after = {**self.before, "sha": "c" * 40}
        result = _git_snapshot_integrity(self.before, after)
        self.assertFalse(result["ok"])
        self.assertFalse(result["same_sha"])

    def test_branch_change_is_rejected(self):
        after = {**self.before, "branch": "another-branch"}
        result = _git_snapshot_integrity(self.before, after)
        self.assertFalse(result["ok"])
        self.assertFalse(result["same_branch"])

    def test_staged_unstaged_or_untracked_change_is_rejected(self):
        after = {**self.before, "status_sha256": "d" * 64, "clean": False}
        result = _git_snapshot_integrity(self.before, after)
        self.assertFalse(result["ok"])
        self.assertFalse(result["same_worktree"])

    def test_missing_git_or_status_evidence_fails_closed(self):
        unavailable = _git_snapshot_integrity(
            {**self.before, "available": False}, dict(self.before)
        )
        missing_status = _git_snapshot_integrity(
            self.before, {**self.before, "status_sha256": None}
        )
        self.assertFalse(unavailable["ok"])
        self.assertFalse(missing_status["ok"])



class ConfigSchemaAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "config").mkdir()
        (self.root / "schemas").mkdir()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write_json(self, relative: str, value: object) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding="utf-8")

    def test_valid_adjacent_schema_and_instance_pass(self) -> None:
        self.write_json("config/runtime.schema.json", {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object", "required": ["enabled"],
            "properties": {"enabled": {"type": "boolean"}},
            "additionalProperties": False,
        })
        self.write_json("config/runtime.json", {"enabled": True})
        result = audit(self.root, require_all=True)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["summary"]["instance_count"], 1)
        self.assertEqual(result["errors"], [])

    def test_invalid_instance_fails_with_location(self) -> None:
        self.write_json("config/runtime.schema.json", {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object", "properties": {"port": {"type": "integer"}},
        })
        self.write_json("config/runtime.json", {"port": "8080"})
        result = audit(self.root, require_all=True)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("runtime.json#/port" in error for error in result["errors"]))

    def test_unpaired_config_is_partial_or_strict_failure(self) -> None:
        self.write_json("config/legacy.json", {"enabled": True})
        self.assertEqual(audit(self.root, require_all=False)["status"], "PARTIAL")
        strict = audit(self.root, require_all=True)
        self.assertEqual(strict["status"], "FAIL")
        self.assertEqual(strict["summary"]["unpaired_count"], 1)

    def test_malformed_config_json_is_reported(self) -> None:
        (self.root / "config" / "broken.json").write_text("{", encoding="utf-8")
        result = audit(self.root, require_all=False)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("broken.json" in error for error in result["errors"]))

    def test_invalid_schema_definition_is_reported(self) -> None:
        self.write_json("config/runtime.schema.json", {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "not-a-json-schema-type",
        })
        self.write_json("config/runtime.json", {})
        result = audit(self.root, require_all=True)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("invalid schema" in error for error in result["errors"]))

    def test_remote_schema_reference_is_denied(self) -> None:
        self.write_json("config/runtime.schema.json", {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object",
            "properties": {"external": {"$ref": "https://schemas.invalid/remote.json"}},
        })
        self.write_json("config/runtime.json", {"external": {}})
        result = audit(self.root, require_all=True)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("Remote JSON Schema reference resolution is disabled" in error
                            for error in result["errors"]))

    def test_format_checker_rejects_invalid_date(self) -> None:
        self.write_json("config/runtime.schema.json", {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object",
            "properties": {"created_at": {"type": "string", "format": "date"}},
        })
        self.write_json("config/runtime.json", {"created_at": "not-a-date"})
        result = audit(self.root, require_all=True)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("created_at" in error for error in result["errors"]))

    def test_local_reference_resolves_offline(self) -> None:
        self.write_json("config/common.schema.json", {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": "https://wi.invalid/common.schema.json",
            "type": "object", "required": ["id"],
            "properties": {"id": {"type": "string"}},
        })
        self.write_json("config/runtime.schema.json", {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object",
            "properties": {"owner": {"$ref": "common.schema.json"}},
        })
        self.write_json("config/runtime.json", {"owner": {"id": "owner-1"}})
        result = audit(self.root, require_all=True)
        self.assertEqual(result["status"], "PASS", result["errors"])
        self.assertEqual(result["summary"]["instance_count"], 1)


if __name__ == "__main__":
    unittest.main()
