"""Regression tests for the unified verifier's exact-checkout integrity guard."""
from __future__ import annotations

import unittest

from scripts.verify_wi import _git_snapshot_integrity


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


if __name__ == "__main__":
    unittest.main()
