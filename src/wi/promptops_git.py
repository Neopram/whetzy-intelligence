"""Read-only, provenance-bound Git inspector for WI PromptOps.

The inspector never fetches, checks out, writes refs, modifies the index or runs a
shell. It reads committed blobs by immutable full HEAD SHA. Its sidecar lock
coordinates PromptOps host readers; exact-HEAD revalidation catches ordinary
concurrent branch/worktree movement by other Git processes.
"""
from __future__ import annotations

import os
import re
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Mapping
from urllib.parse import urlparse

from .promptops_governance import _safe_relative_path
from .promptops_host import RepositoryObservation


class TrustedGitInspectorError(RuntimeError):
    """The configured WI checkout cannot be inspected safely."""


def resolve_configured_repository_root(configured_root: str | Path | None, default_root: str | Path) -> Path:
    """Resolve a host-configured checkout without erasing a root symlink first."""
    if configured_root is None or (isinstance(configured_root, str) and not configured_root.strip()):
        return Path(default_root)
    candidate = Path(configured_root)
    if not candidate.is_absolute():
        raise ValueError("WI_PROMPTOPS_REPOSITORY_ROOT must be an absolute host-configured path")
    if candidate.is_symlink():
        raise ValueError("WI_PROMPTOPS_REPOSITORY_ROOT must not be a symbolic link")
    try:
        return candidate.resolve(strict=True)
    except OSError as exc:
        raise ValueError("WI_PROMPTOPS_REPOSITORY_ROOT does not resolve to an existing checkout") from exc


class TrustedGitRepositoryInspector:
    """Verify one configured GitHub checkout and read blobs from its immutable HEAD.

    The configured root is a host setting. The expected repository is fixed to WI.
    Only read-only Git plumbing commands are issued; no network or remote operation
    occurs. The sidecar lock is advisory, while blob reads are pinned to the observed
    commit object so a concurrently changed worktree cannot silently alter snapshot
    content.
    """

    EXPECTED_REPOSITORY = "Neopram/whetzy-intelligence"
    MAX_SOURCE_BYTES = 262144
    MAX_TOTAL_BYTES = 1048576
    _SHA = re.compile(r"^[0-9a-f]{40}$")
    _SCP_REMOTE = re.compile(
        r"^(?:[^@/:]+@)?github\.com:([^/]+)/([^/]+?)(?:\.git)?$",
        re.IGNORECASE,
    )

    def __init__(
        self,
        repo_root: str | Path,
        *,
        git_executable: str = "git",
        command_timeout_seconds: int = 10,
        lock_timeout_seconds: float = 10.0,
        lock_file: str | Path | None = None,
    ) -> None:
        root = Path(repo_root)
        if root.is_symlink():
            raise ValueError("WI Git repository root must not be a symbolic link")
        self.repo_root = root.resolve(strict=True)
        if not self.repo_root.is_dir():
            raise ValueError("WI Git repository root must be a directory")
        if not isinstance(git_executable, str) or not git_executable.strip():
            raise ValueError("git_executable must be a non-empty executable name/path")
        if (isinstance(command_timeout_seconds, bool)
                or not isinstance(command_timeout_seconds, int)
                or not 1 <= command_timeout_seconds <= 60):
            raise ValueError("Git command timeout must be between 1 and 60 seconds")
        if (isinstance(lock_timeout_seconds, bool)
                or not isinstance(lock_timeout_seconds, (int, float))
                or not 0.1 <= lock_timeout_seconds <= 60):
            raise ValueError("Git lock timeout must be between 0.1 and 60 seconds")
        self.git_executable = git_executable
        self.command_timeout_seconds = command_timeout_seconds
        self.lock_timeout_seconds = float(lock_timeout_seconds)
        if lock_file is None:
            self.lock_file: Path | None = None
        else:
            configured_lock = Path(lock_file)
            if not configured_lock.is_absolute() or configured_lock.name in {"", ".", ".."}:
                raise ValueError("PromptOps lock_file must be an absolute file path")
            lock_parent = configured_lock.parent.resolve(strict=True)
            if not lock_parent.is_dir():
                raise ValueError("PromptOps lock_file parent must be an existing directory")
            if configured_lock.is_symlink():
                raise ValueError("PromptOps lock_file must not be a symbolic link")
            self.lock_file = lock_parent / configured_lock.name
        self._git_dir_cache: Path | None = None

    def _run(self, *args: str, allow_failure: bool = False) -> bytes:
        if any(not isinstance(item, str) or "\x00" in item for item in args):
            raise ValueError("Git command arguments must be NUL-free strings")
        # Strip Git environment overrides so GIT_DIR/GIT_WORK_TREE cannot redirect
        # this host inspector away from its configured checkout.
        environment = {
            key: value for key, value in os.environ.items()
            if not key.upper().startswith("GIT_")
        }
        environment.update({
            "GIT_OPTIONAL_LOCKS": "0",
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_NO_LAZY_FETCH": "1",
        })
        try:
            completed = subprocess.run(
                [self.git_executable, "-C", str(self.repo_root), *args],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
                shell=False,
                timeout=self.command_timeout_seconds,
                env=environment,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise TrustedGitInspectorError("Unable to execute bounded read-only Git inspection") from exc
        if completed.returncode != 0 and not allow_failure:
            raise TrustedGitInspectorError("Git inspection command failed")
        return completed.stdout

    @staticmethod
    def _decode_output(value: bytes, field: str) -> str:
        try:
            decoded = value.decode("utf-8").strip()
        except UnicodeDecodeError as exc:
            raise TrustedGitInspectorError(f"Git returned non-UTF-8 {field}") from exc
        if not decoded:
            raise TrustedGitInspectorError(f"Git returned an empty {field}")
        return decoded

    def _git_dir(self) -> Path:
        # Revalidate on every inspection, including when RuntimeHost supplies an
        # external lock path instead of locking inside .git.
        raw = self._decode_output(self._run("rev-parse", "--absolute-git-dir"), "git directory")
        candidate = Path(raw)
        if candidate.is_symlink():
            raise TrustedGitInspectorError("Git metadata directory must not be a symbolic link")
        resolved = candidate.resolve(strict=True)
        if not resolved.is_dir():
            raise TrustedGitInspectorError("Git metadata path is not a directory")
        if self._git_dir_cache is not None and self._git_dir_cache != resolved:
            raise TrustedGitInspectorError("Git metadata directory changed during PromptOps host lifetime")
        self._git_dir_cache = resolved
        return resolved

    @classmethod
    def _repository_slug(cls, remote_url: str) -> str:
        value = remote_url.strip()
        scp = cls._SCP_REMOTE.fullmatch(value)
        if scp:
            owner, repository = scp.groups()
        else:
            parsed = urlparse(value)
            if (parsed.scheme not in {"https", "ssh"}
                    or parsed.hostname is None
                    or parsed.hostname.lower() != "github.com"
                    or parsed.query or parsed.fragment):
                raise TrustedGitInspectorError("WI origin must be a direct GitHub remote")
            pieces = [part for part in parsed.path.split("/") if part]
            if len(pieces) != 2:
                raise TrustedGitInspectorError("WI origin must identify exactly one GitHub repository")
            owner, repository = pieces
        repository = repository[:-4] if repository.endswith(".git") else repository
        if not owner or not repository or "/" in owner or "/" in repository:
            raise TrustedGitInspectorError("WI origin repository identity is malformed")
        return owner + "/" + repository

    def _inspect_unlocked(self) -> RepositoryObservation:
        self._git_dir()
        top = Path(self._decode_output(
            self._run("rev-parse", "--show-toplevel"), "repository root"
        )).resolve(strict=True)
        if top != self.repo_root:
            raise TrustedGitInspectorError("Git top-level directory differs from configured WI checkout")

        remote = self._decode_output(self._run("remote", "get-url", "origin"), "origin URL")
        repository = self._repository_slug(remote)
        if repository != self.EXPECTED_REPOSITORY:
            raise PermissionError("Trusted Git inspector is restricted to Neopram/whetzy-intelligence")

        branch = self._decode_output(
            self._run("symbolic-ref", "--quiet", "--short", "HEAD"), "current branch"
        )
        if branch.startswith("-") or len(branch) > 255:
            raise TrustedGitInspectorError("Git branch name is not allowed")

        head_sha = self._decode_output(
            self._run("rev-parse", "--verify", "HEAD^{commit}"), "full commit SHA"
        )
        if not self._SHA.fullmatch(head_sha):
            raise TrustedGitInspectorError("WI checkout must use a full 40-character commit SHA")

        status = self._run(
            "status", "--porcelain=v1", "--untracked-files=all", "--ignore-submodules=none"
        )
        return RepositoryObservation(
            repository=repository,
            branch=branch,
            head_sha=head_sha,
            repository_root=self.repo_root,
            is_clean=(status == b""),
        )

    @contextmanager
    def _sidecar_lock(self) -> Iterator[None]:
        lock_path = self.lock_file or (self._git_dir() / "wi-promptops-host.lock")
        flags = os.O_CREAT | os.O_RDWR
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        descriptor = os.open(lock_path, flags, 0o600)
        locked = False
        deadline = time.monotonic() + self.lock_timeout_seconds
        try:
            if os.name == "nt":
                import msvcrt

                if os.fstat(descriptor).st_size == 0:
                    os.write(descriptor, b"\0")
                    os.fsync(descriptor)
                while time.monotonic() < deadline:
                    try:
                        os.lseek(descriptor, 0, os.SEEK_SET)
                        msvcrt.locking(descriptor, msvcrt.LK_NBLCK, 1)
                        locked = True
                        break
                    except OSError:
                        time.sleep(0.05)
            else:
                import fcntl

                while time.monotonic() < deadline:
                    try:
                        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        locked = True
                        break
                    except BlockingIOError:
                        time.sleep(0.05)
            if not locked:
                raise TrustedGitInspectorError("Timed out acquiring the PromptOps checkout read lock")
            yield
        finally:
            if locked:
                if os.name == "nt":
                    import msvcrt

                    os.lseek(descriptor, 0, os.SEEK_SET)
                    msvcrt.locking(descriptor, msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(descriptor, fcntl.LOCK_UN)
            os.close(descriptor)

    @contextmanager
    def locked_observation(self) -> Iterator[RepositoryObservation]:
        """Hold the host sidecar lock while inspecting and reading the checkout."""
        with self._sidecar_lock():
            yield self._inspect_unlocked()

    def read_source_blobs(
        self,
        observation: RepositoryObservation,
        paths: list[str] | tuple[str, ...],
        *,
        max_source_bytes: int = MAX_SOURCE_BYTES,
        max_total_bytes: int = MAX_TOTAL_BYTES,
    ) -> dict[str, bytes]:
        """Read bounded committed blobs from the observation's immutable full HEAD SHA."""
        self._validate_observation_identity(observation)
        if not isinstance(paths, (list, tuple)) or not paths:
            raise ValueError("At least one allowlisted source path is required")
        if (isinstance(max_source_bytes, bool) or not isinstance(max_source_bytes, int)
                or not 1 <= max_source_bytes <= self.MAX_SOURCE_BYTES
                or isinstance(max_total_bytes, bool) or not isinstance(max_total_bytes, int)
                or not 1 <= max_total_bytes <= self.MAX_TOTAL_BYTES):
            raise ValueError("Git blob limits exceed the fixed PromptOps safety bounds")
        result: dict[str, bytes] = {}
        total_bytes = 0
        for raw_path in paths:
            relative = _safe_relative_path(raw_path).as_posix()
            if relative in result:
                raise ValueError("Git source paths must be unique")
            object_spec = f"{observation.head_sha}:{relative}"
            tree_raw = self._run("ls-tree", "-z", observation.head_sha, "--", relative)
            entries = [item for item in tree_raw.split(b"\0") if item]
            if len(entries) != 1 or b"\t" not in entries[0]:
                raise TrustedGitInspectorError("Git source path is not one exact tracked file")
            header, tree_path = entries[0].split(b"\t", 1)
            try:
                mode, object_type, _object_sha = header.decode("ascii").split(" ", 2)
                decoded_tree_path = tree_path.decode("utf-8")
            except (UnicodeDecodeError, ValueError) as exc:
                raise TrustedGitInspectorError("Git returned an invalid source tree entry") from exc
            if (decoded_tree_path != relative or mode not in {"100644", "100755"}
                    or object_type != "blob"):
                raise TrustedGitInspectorError("PromptOps sources must be regular tracked files; symlinks and submodules are denied")
            size_raw = self._run("cat-file", "-s", object_spec)
            try:
                source_size = int(self._decode_output(size_raw, "blob size"))
            except ValueError as exc:
                raise TrustedGitInspectorError("Git returned an invalid source blob size") from exc
            if source_size < 0 or source_size > max_source_bytes:
                raise TrustedGitInspectorError("Git source blob exceeds the per-file PromptOps size limit")
            total_bytes += source_size
            if total_bytes > max_total_bytes:
                raise TrustedGitInspectorError("Git source blobs exceed the total PromptOps size limit")
            content = self._run("cat-file", "blob", object_spec)
            if len(content) != source_size:
                raise TrustedGitInspectorError("Git source blob size changed during immutable object read")
            result[relative] = content
        return result

    def _validate_observation_identity(self, observation: RepositoryObservation) -> None:
        if not isinstance(observation, RepositoryObservation):
            raise TypeError("A trusted RepositoryObservation is required")
        if (observation.repository != self.EXPECTED_REPOSITORY
                or Path(observation.repository_root).resolve(strict=True) != self.repo_root
                or not isinstance(observation.head_sha, str)
                or not self._SHA.fullmatch(observation.head_sha)):
            raise PermissionError("Repository observation does not match the configured WI checkout")

    def verify_observation(self, observation: RepositoryObservation) -> bool:
        """Confirm branch, HEAD and clean-worktree state still match a prior observation."""
        self._validate_observation_identity(observation)
        current = self._inspect_unlocked()
        return (
            current.repository == observation.repository
            and current.branch == observation.branch
            and current.head_sha == observation.head_sha
            and current.is_clean is True
            and observation.is_clean is True
        )
