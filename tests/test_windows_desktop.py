from __future__ import annotations

import json
import os
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path

from wi.windows_desktop import (
    AppPaths, CurrentUserDPAPIStore, _database_status, _port_available,
    collect_diagnostics, export_support_bundle, load_or_create_owner_credentials,
    redact_text,
)


class WindowsDesktopCoreTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.paths = AppPaths.resolve(self.root / "profile")

    def tearDown(self):
        self.temporary.cleanup()

    def test_paths_keep_install_data_backup_and_secret_domains_separate(self):
        self.assertNotEqual(self.paths.data.resolve(), self.paths.backups.resolve())
        self.assertEqual(self.paths.database.name, "wi.sqlite3")
        self.assertIn("%LOCALAPPDATA%", self.paths.relative_map()["database"])
        self.assertTrue(self.paths.backups.is_relative_to(self.paths.home))
        self.assertEqual(self.paths.secrets.name, "desktop-secrets-v1")

    def test_redaction_removes_bearer_and_owner_environment_values(self):
        sample = (
            "Authorization: Bearer abcdef123456.secret "
            "WI_OWNER_ACCESS_TOKEN=owner-secret-abcdef "
            "WI_OWNER_SESSION_SECRET=session-secret-abcdef "
            "api_key=provider-secret"
        )
        safe = redact_text(sample)
        for value in ("abcdef123456.secret", "owner-secret-abcdef",
                      "session-secret-abcdef", "provider-secret"):
            self.assertNotIn(value, safe)
        self.assertGreaterEqual(safe.count("[REDACTED]"), 4)

    def test_database_status_does_not_create_missing_database(self):
        report = _database_status(self.paths.database)
        self.assertEqual(report["status"], "NOT_CREATED")
        self.assertFalse(self.paths.database.exists())

    def test_database_quick_check_reports_integrity(self):
        self.paths.data.mkdir(parents=True)
        connection = sqlite3.connect(self.paths.database)
        try:
            connection.execute("CREATE TABLE probe (id INTEGER PRIMARY KEY)")
            connection.execute("INSERT INTO probe DEFAULT VALUES")
            connection.commit()
        finally:
            connection.close()
        report = _database_status(self.paths.database)
        self.assertEqual(report["status"], "INTEGRITY_OK")
        self.assertEqual(report["integrity"], "ok")

    def test_diagnostics_are_privacy_minimized(self):
        report = collect_diagnostics(self.paths, app_root=self.root, port=49173)
        encoded = json.dumps(report)
        self.assertFalse(report["privacy"]["contains_owner_secret"])
        self.assertFalse(report["privacy"]["contains_database_rows"])
        self.assertNotIn(str(self.root), encoded)
        self.assertIn("next_actions", report)

    def test_support_bundle_excludes_database_and_secret_files(self):
        self.paths.secrets.mkdir(parents=True)
        self.paths.logs.mkdir(parents=True)
        self.paths.data.mkdir(parents=True)
        (self.paths.secrets / "owner-bootstrap.dpapi").write_bytes(b"DO_NOT_EXPORT")
        (self.paths.data / "wi.sqlite3").write_bytes(b"DO_NOT_EXPORT_DB")
        (self.paths.logs / "launcher.log").write_text(
            "Authorization: Bearer very-secret-token\n", encoding="utf-8"
        )
        report = {"result": "TEST", "privacy": {"contains_owner_secret": False}}
        bundle = export_support_bundle(self.paths, report)
        with zipfile.ZipFile(bundle) as archive:
            names = set(archive.namelist())
            self.assertEqual(names, {"diagnostics.json", "launcher.log", "README.txt"})
            payload = archive.read("launcher.log").decode("utf-8")
            self.assertNotIn("very-secret-token", payload)
            self.assertNotIn("DO_NOT_EXPORT", payload)

    def test_database_with_missing_desktop_secrets_fails_closed(self):
        self.paths.data.mkdir(parents=True)
        self.paths.database.touch()
        with self.assertRaisesRegex(RuntimeError, "Startup is blocked"):
            load_or_create_owner_credentials(self.paths)

    def test_existing_database_with_legacy_secret_files_requires_migration(self):
        self.paths.data.mkdir(parents=True)
        self.paths.database.touch()
        legacy = self.paths.home / "secrets"
        legacy.mkdir(parents=True)
        (legacy / "owner-bootstrap.dpapi").write_text("legacy-owner", encoding="utf-8")
        (legacy / "owner-session.dpapi").write_text("legacy-session", encoding="utf-8")
        report = collect_diagnostics(self.paths, app_root=self.root, port=49175)
        self.assertTrue(report["legacy_secret_migration"]["available"])
        self.assertTrue(report["legacy_secret_migration"]["required"])
        self.assertEqual(report["result"], "NEEDS_ATTENTION")
        self.assertTrue(any("migrate_wi_desktop_secrets.ps1" in action
                            for action in report["next_actions"]))

    @unittest.skipUnless(os.name == "nt", "Windows DPAPI integration test")
    def test_dpapi_round_trip_for_current_windows_user(self):
        store = CurrentUserDPAPIStore(self.paths.secrets)
        store.directory.mkdir(parents=True)
        secret = "wi-test-secret-" + ("x" * 48)
        store.write("owner_access_token", secret)
        self.assertEqual(store.read("owner_access_token"), secret)
        self.assertNotIn(secret.encode("utf-8"), store._path("owner_access_token").read_bytes())

    def test_port_probe_returns_boolean(self):
        self.assertIsInstance(_port_available(49174), bool)


if __name__ == "__main__":
    unittest.main()
