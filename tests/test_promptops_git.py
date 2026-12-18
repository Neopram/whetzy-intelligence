import subprocess
from unittest.mock import patch
import tempfile
import unittest
from pathlib import Path

from wi.promptops_git import (TrustedGitInspectorError, TrustedGitRepositoryInspector,\n                              resolve_configured_repository_root)


class TrustedGitRepositoryInspectorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "wi"
        self.root.mkdir()
        self._git("init", "-b", "main")
        self._git("config", "user.name", "PromptOps Test")
        self._git("config", "user.email", "promptops-test@example.invalid")
        self._git("remote", "add", "origin", "https://github.com/Neopram/whetzy-intelligence.git")
        (self.root / "README.md").write_text("# WI\ncommitted-source\n", encoding="utf-8")
        (self.root / "docs").mkdir()
        (self.root / "docs" / "policy.md").write_text("# Policy\nno escalation\n", encoding="utf-8")
        self._git("add", "README.md", "docs/policy.md")
        self._git("commit", "-m", "initial test source")
        self.inspector = TrustedGitRepositoryInspector(self.root, lock_timeout_seconds=0.2)

    def tearDown(self):
        self.temp.cleanup()

    def _git(self, *args):
        return subprocess.run(
            ["git", "-C", str(self.root), *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
            shell=False,
            timeout=10,
        ).stdout.decode("utf-8").strip()

    def test_reads_sources_from_observed_immutable_commit(self):
        with self.inspector.locked_observation() as observation:
            self.assertEqual(observation.repository, "Neopram/whetzy-intelligence")
            self.assertEqual(observation.branch, "main")
            self.assertTrue(observation.is_clean)
            blobs = self.inspector.read_source_blobs(
                observation, ["README.md", "docs/policy.md"]
            )
            self.assertEqual(blobs["README.md"], b"# WI\ncommitted-source\n")
            self.assertEqual(blobs["docs/policy.md"], b"# Policy\nno escalation\n")
            self.assertTrue(self.inspector.verify_observation(observation))

    def test_worktree_mutation_does_not_change_pinned_blob_and_is_detected(self):
        with self.inspector.locked_observation() as observation:
            (self.root / "README.md").write_text("# WI\nmutated worktree\n", encoding="utf-8")
            blobs = self.inspector.read_source_blobs(observation, ["README.md"])
            self.assertIn(b"committed-source", blobs["README.md"])
            self.assertNotIn(b"mutated worktree", blobs["README.md"])
            self.assertFalse(self.inspector.verify_observation(observation))

    def test_dirty_checkout_is_reported_as_not_clean(self):
        (self.root / "README.md").write_text("dirty", encoding="utf-8")
        with self.inspector.locked_observation() as observation:
            self.assertFalse(observation.is_clean)

    def test_dirty_submodule_is_reported_as_not_clean(self):
        submodule_root = Path(self.temp.name) / "submodule-source"
        submodule_root.mkdir()

        def sub_git(*args):
            return subprocess.run(
                ["git", "-C", str(submodule_root), *args],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=True,
                shell=False,
                timeout=10,
            ).stdout.decode("utf-8").strip()

        sub_git("init", "-b", "main")
        sub_git("config", "user.name", "PromptOps Submodule Test")
        sub_git("config", "user.email", "promptops-submodule@example.invalid")
        (submodule_root / "README.md").write_text("committed submodule\\n", encoding="utf-8")
        sub_git("add", "README.md")
        sub_git("commit", "-m", "initial submodule source")

        self._git("-c", "protocol.file.allow=always", "submodule", "add",
                  str(submodule_root), "vendor/embedded")
        self._git("commit", "-m", "add test submodule")
        (self.root / "vendor" / "embedded" / "README.md").write_text(
            "dirty submodule\\n", encoding="utf-8"
        )

        with self.inspector.locked_observation() as observation:
            self.assertFalse(observation.is_clean)

    def test_wrong_github_origin_is_rejected(self):
        self._git("remote", "set-url", "origin", "https://github.com/Neopram/whetzy.git")
        with self.assertRaises(PermissionError):
            with self.inspector.locked_observation():
                pass

    def test_missing_origin_is_rejected(self):
        self._git("remote", "remove", "origin")
        with self.assertRaises(TrustedGitInspectorError):
            with self.inspector.locked_observation():
                pass

    def test_detached_head_is_rejected(self):
        head = self._git("rev-parse", "HEAD")
        self._git("checkout", "--detach", head)
        with self.assertRaises(TrustedGitInspectorError):
            with self.inspector.locked_observation():
                pass

    def test_head_drift_invalidates_prior_observation(self):
        with self.inspector.locked_observation() as observation:
            (self.root / "README.md").write_text("# WI\nnew commit\n", encoding="utf-8")
            self._git("add", "README.md")
            self._git("commit", "-m", "move head during observation")
            self.assertFalse(self.inspector.verify_observation(observation))

    def test_tracked_git_symlink_is_rejected_before_blob_materialization(self):
        link = self.root / "linked.md"
        link.symlink_to(self.root / "README.md")
        self._git("add", "linked.md")
        self._git("commit", "-m", "add tracked symlink")
        with self.inspector.locked_observation() as observation:
            with self.assertRaisesRegex(TrustedGitInspectorError, "symlinks and submodules"):
                self.inspector.read_source_blobs(observation, ["linked.md"])

    def test_source_path_traversal_is_rejected_before_git_plumbing(self):
        with self.inspector.locked_observation() as observation:
            with self.assertRaises(ValueError):
                self.inspector.read_source_blobs(observation, ["../outside.md"])

    def test_git_commands_disable_shell_and_lazy_fetch(self):
        completed = subprocess.CompletedProcess(
            args=["git"], returncode=0, stdout=b"ok", stderr=b""
        )
        with patch("wi.promptops_git.subprocess.run", return_value=completed) as run:
            self.inspector._run("rev-parse", "--verify", "HEAD")
        kwargs = run.call_args.kwargs
        self.assertIs(kwargs["shell"], False)
        self.assertEqual(kwargs["env"]["GIT_OPTIONAL_LOCKS"], "0")
        self.assertEqual(kwargs["env"]["GIT_NO_LAZY_FETCH"], "1")
        self.assertEqual(kwargs["env"]["GIT_TERMINAL_PROMPT"], "0")

    def test_source_size_limit_is_checked_before_blob_materialization(self):
        with self.inspector.locked_observation() as observation:
            with self.assertRaises(TrustedGitInspectorError):
                self.inspector.read_source_blobs(
                    observation, ["README.md"], max_source_bytes=4
                )

    def test_external_lock_file_supports_read_only_source_checkout(self):
        lock_dir = self.root.parent / "host-locks"
        lock_dir.mkdir()
        lock_file = lock_dir / "promptops.lock"
        inspector = TrustedGitRepositoryInspector(
            self.root, lock_file=lock_file, lock_timeout_seconds=0.2
        )
        with inspector.locked_observation() as observation:
            self.assertTrue(observation.is_clean)
            blobs = inspector.read_source_blobs(observation, ["README.md"])
            self.assertIn(b"committed-source", blobs["README.md"])
        self.assertTrue(lock_file.is_file())
        self.assertNotEqual(lock_file.parent, self.root / ".git")

    def test_repository_root_cannot_be_a_symlink(self):
        link = Path(self.temp.name) / "wi-link"
        link.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            TrustedGitRepositoryInspector(link)

    def test_runtime_config_rejects_root_symlink_before_resolution(self):
        link = Path(self.temp.name) / "wi-config-link"
        link.symlink_to(self.root, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "must not be a symbolic link"):
            resolve_configured_repository_root(str(link), self.root)


if __name__ == "__main__":
    unittest.main()
