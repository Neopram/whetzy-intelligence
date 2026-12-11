"""Owner bearer authentication and durable, revocable HMAC owner sessions.

The bearer token verifier is for a trusted loopback/API boundary. HMAC session issuance
is host-side only; never expose issue() to an unauthenticated request.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from .ledger import canonical_json, utc_now


def configured_owner_id() -> str:
    """Return the single configured Founder identity; FGT is the canonical default."""
    owner_id = os.environ.get("WI_OWNER_ID", "FGT")
    if not isinstance(owner_id, str) or not owner_id.strip():
        raise ValueError("WI_OWNER_ID must be a non-empty identifier")
    return owner_id.strip()


def verify_owner_token(token: str) -> dict:
    expected = os.environ.get("WI_OWNER_ACCESS_TOKEN", "")
    if len(expected) < 32 or not isinstance(token, str) or not hmac.compare_digest(token, expected):
        raise PermissionError("Owner session is not configured or token is invalid")
    return {"actor_id": configured_owner_id(),
            "role": "OWNER", "compartments": ["GLOBAL"]}


def verify_mission_control_principal(token: str, owner_sessions: "OwnerSessionAuthority | None") -> dict:
    """Verify an Owner session strictly; bootstrap bearer is accepted only when sessions are absent."""
    if owner_sessions is None:
        return verify_owner_token(token)
    identity = owner_sessions.verify(token)
    return {"actor_id": identity.owner_id, "role": "OWNER", "compartments": ["GLOBAL"]}


class OwnerAuthenticationError(PermissionError):
    """Owner session is invalid, expired, revoked, or signed by a stale key."""


@dataclass(frozen=True)
class OwnerIdentity:
    owner_id: str
    issued_at: int
    expires_at: int
    nonce: str


class OwnerSessionAuthority:
    """Issue and verify short-lived, persistent, individually revocable owner sessions."""

    def __init__(self, secret: bytes, database: str | Path, *, owner_id: str = "FGT",
                 ttl_seconds: int = 900):
        if not isinstance(secret, bytes) or len(secret) < 32:
            raise ValueError("Owner signing secret must contain at least 32 bytes")
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id is required")
        if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or not 60 <= ttl_seconds <= 3600:
            raise ValueError("Owner session TTL must be between 60 and 3600 seconds")
        self._secret = secret
        self.database = str(database)
        self.owner_id = owner_id
        self.ttl_seconds = ttl_seconds
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        fingerprint = hashlib.sha256(secret).hexdigest()
        # sqlite3.Connection.__exit__ commits/rolls back but does not close the
        # connection. Use closing explicitly so repeated authority construction does
        # not leak file descriptors during large test suites or host reloads.
        with closing(sqlite3.connect(self.database)) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS owner_session_key_states(
                owner_id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, rotated_at TEXT NOT NULL)""")
            # The legacy singleton had no owner_id; preserve it under canonical FGT.
            legacy_exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='owner_session_key_state'").fetchone()
            if legacy_exists:
                legacy = db.execute("SELECT fingerprint,rotated_at FROM owner_session_key_state WHERE singleton_id=1").fetchone()
                if legacy:
                    db.execute("INSERT OR IGNORE INTO owner_session_key_states VALUES('FGT',?,?)", legacy)
            row = db.execute("SELECT fingerprint FROM owner_session_key_states WHERE owner_id=?", (self.owner_id,)).fetchone()
            if row is None:
                db.execute("INSERT INTO owner_session_key_states VALUES(?,?,?)", (self.owner_id,fingerprint,utc_now()))
            elif not hmac.compare_digest(row[0], fingerprint):
                raise OwnerAuthenticationError("Owner signing key is stale")
            db.execute("""CREATE TABLE IF NOT EXISTS owner_sessions(
                nonce TEXT PRIMARY KEY, owner_id TEXT NOT NULL, issued_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL, created_at TEXT NOT NULL, revoked_at TEXT)""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_owner_sessions_active ON owner_sessions(owner_id,revoked_at)")
            db.commit()

    def _assert_key_current(self, db: sqlite3.Connection) -> None:
        row = db.execute("SELECT fingerprint FROM owner_session_key_states WHERE owner_id=?", (self.owner_id,)).fetchone()
        current = hashlib.sha256(self._secret).hexdigest()
        if not row or not hmac.compare_digest(row[0], current):
            raise OwnerAuthenticationError("Owner signing key is stale; reload the trusted host secret")

    def issue_from_bootstrap(self, access_token: str) -> str:
        """Exchange the configured bootstrap credential for a short-lived owner session."""
        principal = verify_owner_token(access_token)
        if principal["actor_id"] != self.owner_id or principal["role"] != "OWNER":
            raise OwnerAuthenticationError("Bootstrap principal is not the configured Owner")
        return self.issue()

    def issue(self) -> str:
        """Issue only from a trusted, authenticated host bootstrap."""
        now = int(time.time())
        expires = now + self.ttl_seconds
        nonce = secrets.token_hex(16)
        payload = {"owner_id": self.owner_id, "issued_at": now, "expires_at": expires,
                   "nonce": nonce, "aud": "wi-owner"}
        raw = canonical_json(payload).encode("utf-8")
        signature = hmac.new(self._secret, raw, hashlib.sha256).hexdigest()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._assert_key_current(db)
            db.execute("""INSERT INTO owner_sessions
                (nonce,owner_id,issued_at,expires_at,created_at,revoked_at)
                VALUES(?,?,?,?,?,NULL)""", (nonce, self.owner_id, now, expires, utc_now()))
        return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=") + "." + signature

    def verify(self, token: str, *, _connection: sqlite3.Connection | None = None) -> OwnerIdentity:
        """Verify a session; callers may supply their active transaction to fence revocation races."""
        try:
            if not isinstance(token, str) or len(token) > 4096:
                raise ValueError("invalid token")
            encoded, signature = token.split(".", 1)
            raw = base64.urlsafe_b64decode(encoded + "=" * ((4 - len(encoded) % 4) % 4))
            expected = hmac.new(self._secret, raw, hashlib.sha256).hexdigest()
            if not hmac.compare_digest(signature, expected):
                raise ValueError("invalid signature")
            data = json.loads(raw)
            owner_id, issued, expires, nonce = (data["owner_id"], data["issued_at"],
                                                 data["expires_at"], data["nonce"])
            if (data.get("aud") != "wi-owner" or owner_id != self.owner_id
                    or isinstance(issued, bool) or not isinstance(issued, int)
                    or isinstance(expires, bool) or not isinstance(expires, int)
                    or not isinstance(nonce, str) or len(nonce) != 32
                    or expires <= int(time.time()) or expires <= issued
                    or expires - issued > self.ttl_seconds):
                raise ValueError("invalid claims")
            if _connection is None:
                with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
                    self._assert_key_current(db)
                    row = db.execute("""SELECT owner_id,issued_at,expires_at,revoked_at
                        FROM owner_sessions WHERE nonce=?""", (nonce,)).fetchone()
            else:
                self._assert_key_current(_connection)
                row = _connection.execute("""SELECT owner_id,issued_at,expires_at,revoked_at
                    FROM owner_sessions WHERE nonce=?""", (nonce,)).fetchone()
            if not row or row[3] is not None or row[:3] != (owner_id, issued, expires):
                raise ValueError("unknown or revoked session")
            return OwnerIdentity(owner_id, issued, expires, nonce)
        except Exception as exc:
            raise OwnerAuthenticationError("Invalid, expired, revoked, or unknown owner session") from exc

    def revoke(self, token: str) -> None:
        # Revalidate under the same IMMEDIATE transaction as the mutation so a
        # concurrent revocation or key rotation cannot race the authorization.
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            identity = self.verify(token, _connection=db)
            changed = db.execute("""UPDATE owner_sessions SET revoked_at=?
                WHERE nonce=? AND revoked_at IS NULL""", (utc_now(), identity.nonce)).rowcount
        if changed != 1:
            raise OwnerAuthenticationError("Owner session is already revoked")

    def revoke_all(self) -> int:
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._assert_key_current(db)
            return db.execute("""UPDATE owner_sessions SET revoked_at=?
                WHERE owner_id=? AND revoked_at IS NULL""", (utc_now(), self.owner_id)).rowcount

    def rotate_secret(self, new_secret: bytes) -> int:
        if not isinstance(new_secret, bytes) or len(new_secret) < 32:
            raise ValueError("Owner signing secret must contain at least 32 bytes")
        fingerprint = hashlib.sha256(new_secret).hexdigest()
        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self._assert_key_current(db)
            revoked = db.execute("""UPDATE owner_sessions SET revoked_at=?
                WHERE owner_id=? AND revoked_at IS NULL""", (utc_now(), self.owner_id)).rowcount
            db.execute("""UPDATE owner_session_key_states SET fingerprint=?,rotated_at=?
                WHERE owner_id=?""", (fingerprint, utc_now(), self.owner_id))
        # Do not silently adopt a rotated key in this process. Restart/reload
        # with the new secret so stale hosts fail closed.
        return revoked
