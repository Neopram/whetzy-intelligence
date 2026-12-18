"""Authenticated host facade for bounded PromptOps persistence.

The adapter intentionally depends on a trusted repository inspector supplied by
the application host. It does not execute Git, accept caller-supplied HEAD values,
issue Owner sessions, evaluate proposals, approve prompt changes, or activate prompts.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, ContextManager, Mapping, Protocol

from .owner_auth import OwnerSessionAuthority
from .promptops_governance import (
    PromptOpsRegistry,
    build_context_snapshot,
    validate_context_source_paths,
)


@dataclass(frozen=True)
class RepositoryObservation:
    """Immutable observation produced by a trusted, host-owned Git inspector."""

    repository: str
    branch: str
    head_sha: str
    repository_root: Path
    is_clean: bool


class TrustedRepositoryInspector(Protocol):
    """Host integration that locks and reports the exact repository checkout.

    Implementations must obtain repository, branch, HEAD and cleanliness from the
    trusted local checkout, not from request payloads, prompt content, environment
    supplied by an untrusted caller, or an agent-selected repository reference.
    The returned context manager must prevent checkout/worktree mutation until the
    caller exits the context, for example with a read lock or immutable worktree.
    """

    def locked_observation(self) -> ContextManager[RepositoryObservation]:
        """Hold a stable checkout view and yield its repository observation."""

    def read_source_blobs(
        self, observation: RepositoryObservation, paths: list[str] | tuple[str, ...]
    ) -> dict[str, bytes]:
        """Read each requested committed source from the observed immutable HEAD."""

    def verify_observation(self, observation: RepositoryObservation) -> bool:
        """Return whether branch, HEAD and clean state still match the observation."""


class PromptOpsHostAdapter:
    """Owner-authenticated facade for run-boundary snapshots and proposals.

    The configured repository root and source allowlist are host-owned immutable
    configuration. Requesters may select from that allowlist but cannot enlarge it.
    Owner identity is derived from the signed session; caller-supplied actor IDs are
    never accepted. Every write is re-authenticated inside the same BEGIN IMMEDIATE
    SQLite transaction that writes the PromptOps record and EventLedger event.
    """

    REPOSITORY = "Neopram/whetzy-intelligence"
    DEFAULT_ALLOWED_SOURCES = (
        ".opencode/AGENTS.md",
        "WI_ARCHITECTURE.md",
        "WI_SECURITY.md",
        "WORKING_AGREEMENT.md",
        "docs/promptops/README.md",
        "docs/promptops/MASTER_PROMPT.md",
        "docs/promptops/manifest.json",
        "docs/promptops/PROMPT_EVOLUTION_POLICY.json",
        "docs/promptops/schemas/PROMPT_EVOLUTION_POLICY.schema.json",
        "docs/promptops/prompts/01_BOOTSTRAP_STATE_RECONCILIATION.md",
        "docs/promptops/prompts/02_F0_CANONICAL_BASELINE.md",
        "docs/promptops/prompts/03_F1_SECURITY_AUTHORIZATION.md",
        "docs/promptops/prompts/04_F2_EVENTLEDGER_INTEGRITY.md",
        "docs/promptops/prompts/05_F3_PERSISTENCE_RECOVERY.md",
        "docs/promptops/prompts/06_F4_INTEGRATION_FUNCTIONALITY.md",
        "docs/promptops/prompts/07_F5_QUALITY_VERIFICATION.md",
        "docs/promptops/prompts/08_F6_RELEASE_DEPLOYMENT_READINESS.md",
        "docs/promptops/prompts/09_F7_INDEPENDENT_CERTIFICATION.md",
        "docs/promptops/prompts/10_ADAPTIVE_PROMPT_GOVERNANCE.md",
    )

    def __init__(
        self,
        *,
        repo_root: str | Path,
        registry: PromptOpsRegistry,
        owner_sessions: OwnerSessionAuthority,
        inspector: TrustedRepositoryInspector,
        allowed_sources: list[str] | tuple[str, ...],
    ) -> None:
        raw_root = Path(repo_root)
        if raw_root.is_symlink():
            raise ValueError("configured repository root must not be a symbolic link")
        resolved_root = raw_root.resolve(strict=True)
        if not resolved_root.is_dir():
            raise ValueError("configured repository root must be a directory")
        if not isinstance(allowed_sources, (list, tuple)) or not allowed_sources:
            raise ValueError("host source allowlist must be a non-empty list or tuple")
        if any(not isinstance(item, str) or not item.strip() for item in allowed_sources):
            raise ValueError("host source allowlist entries must be non-empty strings")

        registry_database = Path(registry.database).resolve()
        authority_database = Path(owner_sessions.database).resolve()
        if registry_database != authority_database:
            raise ValueError("Owner sessions and PromptOps registry must share one database")

        self.repo_root = resolved_root
        self.registry = registry
        self.owner_sessions = owner_sessions
        self.inspector = inspector
        self.allowed_sources = tuple(allowed_sources)

    def _owner(self, owner_token: str):
        if not isinstance(owner_token, str) or not owner_token:
            raise PermissionError("a valid Owner session is required")
        return self.owner_sessions.verify(owner_token)

    def _validate_observation(self, observed: RepositoryObservation) -> RepositoryObservation:
        if not isinstance(observed, RepositoryObservation):
            raise TypeError("trusted repository inspector returned an invalid observation")
        if observed.repository != self.REPOSITORY:
            raise PermissionError("PromptOps host is restricted to Neopram/whetzy-intelligence")
        observed_root = Path(observed.repository_root)
        if observed_root.is_symlink():
            raise PermissionError("trusted repository observation points through a symbolic link")
        if observed_root.resolve(strict=True) != self.repo_root:
            raise PermissionError("trusted repository observation does not match configured checkout")
        if observed.is_clean is not True:
            raise PermissionError("PromptOps context capture requires a clean, locked checkout")
        if not isinstance(observed.branch, str) or not observed.branch.strip():
            raise ValueError("trusted repository inspector returned an invalid branch")
        return observed

    def capture_context(
        self,
        owner_token: str,
        *,
        requested_sources: list[str],
    ) -> dict[str, Any]:
        """Capture a bounded run-boundary snapshot from the host allowlist."""
        identity = self._owner(owner_token)
        # Keep the host-provided checkout read lock until its bytes are hashed and
        # the matching snapshot/event have committed to the shared database.
        with self.inspector.locked_observation() as raw_observation:
            observed = self._validate_observation(raw_observation)
            authorized_sources = validate_context_source_paths(
                requested_sources, list(self.allowed_sources)
            )
            source_contents = self.inspector.read_source_blobs(observed, authorized_sources)
            snapshot = build_context_snapshot(
                self.repo_root,
                repository=self.REPOSITORY,
                branch=observed.branch,
                expected_head_sha=observed.head_sha,
                observed_head_sha=observed.head_sha,
                requested_sources=authorized_sources,
                allowlisted_sources=list(self.allowed_sources),
                created_by=identity.owner_id,
                source_contents=source_contents,
            )
            if self.inspector.verify_observation(observed) is not True:
                raise PermissionError("WI repository HEAD or clean-worktree state changed during context capture")
            return self.registry.save_context_snapshot(
                snapshot,
                actor_id=identity.owner_id,
                owner_sessions=self.owner_sessions,
                owner_token=owner_token,
            )

    def pin_effective_bundle(
        self,
        owner_token: str,
        bundle: Mapping[str, Any],
    ) -> dict[str, Any]:
        """Persist a validated, version-pinned bundle; this does not activate it."""
        identity = self._owner(owner_token)
        if not isinstance(bundle, Mapping):
            raise TypeError("effective prompt bundle must be a mapping")
        if bundle.get("created_by") != identity.owner_id:
            raise PermissionError("effective bundle creator must be the authenticated Owner")
        return self.registry.pin_effective_bundle(
            bundle,
            actor_id=identity.owner_id,
            owner_sessions=self.owner_sessions,
            owner_token=owner_token,
        )

    def submit_change_proposal(
        self,
        owner_token: str,
        proposal: Mapping[str, Any],
    ) -> dict[str, Any]:
        """Record a persistent prompt proposal without review, approval or activation."""
        identity = self._owner(owner_token)
        if not isinstance(proposal, Mapping):
            raise TypeError("prompt change proposal must be a mapping")
        document = dict(proposal)
        supplied_actor = document.get("created_by")
        if supplied_actor is not None and supplied_actor != identity.owner_id:
            raise PermissionError("proposal creator is derived from the authenticated Owner session")
        document["created_by"] = identity.owner_id
        return self.registry.create_proposal(
            document,
            actor_id=identity.owner_id,
            owner_sessions=self.owner_sessions,
            owner_token=owner_token,
        )
