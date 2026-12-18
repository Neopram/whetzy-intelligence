"""Trusted, Owner-granted reviewer authority and runtime artifact authorship provenance."""
from __future__ import annotations
from contextlib import closing

import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any

from .asset_review import ArtifactAuthorIdentity, ReviewerIdentity, AssetReviewUnavailable

_ALLOWED = {"FUNCTIONAL", "TECHNICAL", "SECURITY", "LICENSE", "RESEARCH"}


class OwnerGrantedReviewerAuthority:
    """Resolve reviewers from live runtime sessions plus immutable Owner grants."""

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 10000")
        return db

    def __init__(self, database: str | Path, *, owner_sessions: Any,
                 runtime_sessions: Any, owner_id: str):
        if owner_sessions is None or runtime_sessions is None:
            raise ValueError("Owner and runtime session authorities are required")
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id is required")
        self.database = str(Path(database).resolve())
        self.owner_sessions = owner_sessions
        self.runtime_sessions = runtime_sessions
        self.owner_id = owner_id
        for label, authority in (("OwnerSessionAuthority", owner_sessions),
                                 ("RuntimeSessionAuthority", runtime_sessions)):
            authority_database = getattr(authority, "database", None)
            if (authority_database is None
                    or Path(authority_database).resolve() != Path(self.database).resolve()):
                raise ValueError(
                    f"OwnerGrantedReviewerAuthority and {label} must share one canonical SQLite database"
                )
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db, db:
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS reviewer_grants(
                    grant_id TEXT PRIMARY KEY, agent_id TEXT NOT NULL,
                    categories_json TEXT NOT NULL, asset_scopes_json TEXT NOT NULL,
                    clearance TEXT NOT NULL, approval_evidence_ref TEXT NOT NULL,
                    granted_by TEXT NOT NULL, granted_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS reviewer_grant_revocations(
                    revocation_id TEXT PRIMARY KEY, grant_id TEXT NOT NULL REFERENCES reviewer_grants(grant_id),
                    revoked_by TEXT NOT NULL, reason TEXT NOT NULL, revoked_at TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS reviewer_grants_no_update
                BEFORE UPDATE ON reviewer_grants BEGIN SELECT RAISE(ABORT,'reviewer grants are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS reviewer_grants_no_delete
                BEFORE DELETE ON reviewer_grants BEGIN SELECT RAISE(ABORT,'reviewer grants are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS reviewer_revocations_no_update
                BEFORE UPDATE ON reviewer_grant_revocations BEGIN SELECT RAISE(ABORT,'reviewer revocations are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS reviewer_revocations_no_delete
                BEFORE DELETE ON reviewer_grant_revocations BEGIN SELECT RAISE(ABORT,'reviewer revocations are append-only'); END;
            """)

    def _owner(self, token: str, *, _connection: sqlite3.Connection) -> None:
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Reviewer grant administration requires the active caller transaction")
        identity = self.owner_sessions.verify(token, _connection=_connection)
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise PermissionError("Only the configured Owner may grant reviewer authority")

    def grant(self, *, owner_session: str, reviewer_session: str,
              categories: list[str], asset_scopes: list[str], clearance: str,
              approval_evidence_ref: str) -> str:
        if not isinstance(categories, list) or any(not isinstance(item, str) for item in categories):
            raise ValueError("Reviewer categories must be a list of strings")
        normalized = sorted(set(item.upper() for item in categories))
        if not normalized or set(normalized) - _ALLOWED:
            raise ValueError("Reviewer grant must contain supported review categories")
        if not isinstance(asset_scopes, list) or not asset_scopes or any(
            not isinstance(item, str) or not item.strip() or len(item) > 200 for item in asset_scopes
        ):
            raise ValueError("Explicit non-empty asset scopes are required; wildcard scope is prohibited")
        if "*" in asset_scopes or len(set(asset_scopes)) != len(asset_scopes):
            raise ValueError("Wildcard and duplicate asset scopes are prohibited")
        if not isinstance(clearance, str) or not clearance.strip() or len(clearance) > 100:
            raise ValueError("A clearance label is required")
        if not isinstance(approval_evidence_ref, str) or not approval_evidence_ref.strip() or len(approval_evidence_ref) > 500:
            raise ValueError("Owner approval evidence reference is required")
        grant_id = "rg-" + uuid.uuid4().hex
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session, _connection=db)
            try:
                _, principal = self.runtime_sessions.verify(reviewer_session, _connection=db)
            except Exception as exc:
                raise PermissionError("Reviewer runtime session is invalid or revoked") from exc
            db.execute("INSERT INTO reviewer_grants VALUES(?,?,?,?,?,?,?,datetime('now'))",
                (grant_id, principal.agent_id, json.dumps(normalized), json.dumps(sorted(asset_scopes)),
                 clearance.strip(), approval_evidence_ref.strip(), self.owner_id))
        return grant_id

    def revoke(self, *, owner_session: str, grant_id: str, reason: str) -> None:
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 500:
            raise ValueError("Revocation reason is required")
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._owner(owner_session, _connection=db)
            active = db.execute("""SELECT 1 FROM reviewer_grants g
                WHERE g.grant_id=? AND NOT EXISTS(
                    SELECT 1 FROM reviewer_grant_revocations r WHERE r.grant_id=g.grant_id)""",
                (grant_id,)).fetchone()
            if not active:
                raise ValueError("Unknown or already revoked reviewer grant")
            db.execute("INSERT INTO reviewer_grant_revocations VALUES(?,?,?,?,datetime('now'))",
                       (str(uuid.uuid4()), grant_id, self.owner_id, reason.strip()))

    def verify_reviewer_in_transaction(self, session_token: str, *, category: str,
                                       scope: str, _connection: sqlite3.Connection):
        """Verify live runtime session and active Owner grant on the caller transaction."""
        if not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("An active caller-owned SQLite transaction is required")
        if not isinstance(category, str) or category.upper() not in _ALLOWED:
            raise PermissionError("Unsupported reviewer category")
        category = category.upper()
        if not isinstance(scope, str) or not scope.strip() or len(scope) > 200 or scope == "*":
            raise PermissionError("An explicit bounded reviewer scope is required")
        if getattr(self.runtime_sessions, "database", None) is None or Path(self.runtime_sessions.database).resolve() != Path(self.database).resolve():
            raise PermissionError("Runtime session authority is not bound to the reviewer database")
        try:
            _, principal = self.runtime_sessions.verify(session_token, _connection=_connection)
        except Exception as exc:
            raise PermissionError("Reviewer runtime session is invalid, expired or revoked") from exc
        rows = _connection.execute("""SELECT g.categories_json,g.asset_scopes_json,g.clearance
            FROM reviewer_grants g WHERE g.agent_id=? AND NOT EXISTS(
                SELECT 1 FROM reviewer_grant_revocations r WHERE r.grant_id=g.grant_id)""",
            (principal.agent_id,)).fetchall()
        eligible = []
        for categories_json, scopes_json, clearance in rows:
            categories = json.loads(categories_json)
            scopes = json.loads(scopes_json)
            if category in categories and scope in scopes:
                eligible.append((tuple(sorted(categories)), tuple(sorted(scopes)), clearance))
        if not eligible:
            raise AssetReviewUnavailable("No active Owner-granted reviewer authority covers this category and scope")
        all_clearances = {row[2] for row in rows}
        all_scopes = {tuple(sorted(json.loads(row[1]))) for row in rows}
        if len(all_clearances) != 1 or len(all_scopes) != 1:
            raise AssetReviewUnavailable("Conflicting reviewer grants require Owner reconciliation")
        return ReviewerIdentity(principal.agent_id, (category,), (scope,), eligible[0][2], True)

    def resolve_reviewer(self, session_token: str) -> ReviewerIdentity:
        """Legacy preflight lookup only; never use this result to authorize a decision.

        Decision recording must call verify_reviewer_in_transaction on the exact
        transaction connection that inserts the review decision.
        """
        _, principal = self.runtime_sessions.verify(session_token)
        with closing(self._connect()) as db, db:
            rows = db.execute("""SELECT g.categories_json,g.asset_scopes_json,g.clearance
                FROM reviewer_grants g WHERE g.agent_id=? AND NOT EXISTS(
                    SELECT 1 FROM reviewer_grant_revocations r WHERE r.grant_id=g.grant_id)""",
                (principal.agent_id,)).fetchall()
        if not rows:
            raise AssetReviewUnavailable("No active Owner-granted reviewer authority exists")
        categories, scope_sets, clearances = set(), set(), set()
        for row in rows:
            categories.update(json.loads(row[0]))
            scope_sets.add(tuple(sorted(json.loads(row[1]))))
            clearances.add(row[2])
        if len(clearances) != 1 or len(scope_sets) != 1:
            raise AssetReviewUnavailable("Conflicting clearance or asset scopes require Owner reconciliation")
        return ReviewerIdentity(principal.agent_id, tuple(sorted(categories)),
                                next(iter(scope_sets)), next(iter(clearances)), True)


class RuntimeArtifactAuthorshipAuthority:
    """Resolve authors only from durable runtime_runs records matching ref and SHA-256."""

    def __init__(self, database: str | Path):
        self.database = str(database)

    def resolve_author(self, *, version_id: str, artifact_ref: str,
                       artifact_sha256: str) -> ArtifactAuthorIdentity:
        if not isinstance(artifact_ref, str) or not artifact_ref.startswith("sha256:"):
            raise AssetReviewUnavailable("Artifact reference is not content-addressed")
        if not isinstance(artifact_sha256, str) or len(artifact_sha256) != 64:
            raise AssetReviewUnavailable("Artifact hash is invalid")
        if artifact_ref != "sha256:" + artifact_sha256:
            raise AssetReviewUnavailable("Artifact reference and SHA-256 do not match")
        with closing(sqlite3.connect(self.database)) as db, db:
            columns = {row[1] for row in db.execute("PRAGMA table_info(runtime_runs)")}
            if not {"run_id", "agent_id", "artifact_ref", "artifact_hash"} <= columns:
                raise AssetReviewUnavailable("Runtime authorship ledger is unavailable")
            rows = db.execute("""SELECT run_id,agent_id FROM runtime_runs
                WHERE artifact_ref=? AND artifact_hash=? ORDER BY created_at""",
                (artifact_ref, artifact_sha256)).fetchall()
        authors = {row[1] for row in rows}
        if len(authors) != 1 or not rows:
            raise AssetReviewUnavailable("Artifact authorship is missing or ambiguous in runtime execution records")
        author_id = next(iter(authors))
        refs = tuple(sorted({f"runtime-run:{row[0]}" for row in rows}))
        return ArtifactAuthorIdentity(author_id, refs, True)
