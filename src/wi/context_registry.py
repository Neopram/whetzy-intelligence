"""ACL- and provenance-aware institutional context registry.

Context records are Owner-published, bounded, department-compartment scoped and
retrieved only for explicitly allowed principals. Retrieved content is returned as
untrusted evidence, never as executable instructions. Every read is auditable.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from .ledger import EventLedger, canonical_json, utc_now


_DATA_CLASSES = {"PUBLIC": 0, "INTERNAL": 1, "CONFIDENTIAL": 2, "RESTRICTED": 3}


class ContextAccessDenied(PermissionError):
    pass


class ContextRegistry:
    def __init__(self, database: str | Path, ledger: EventLedger, *, owner_id: str, encryption_provider=None):
        if not owner_id or not owner_id.strip():
            raise ValueError("Canonical Owner identity is required")
        if Path(ledger.database).resolve() != Path(database).resolve():
            raise ValueError("Context registry and ledger must share one database")
        self.database = str(database)
        self.ledger = ledger
        self.owner_id = owner_id
        self.encryption_provider = encryption_provider
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.database) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS institutional_context (
                context_ref TEXT PRIMARY KEY, department TEXT NOT NULL,
                compartment TEXT NOT NULL, data_class TEXT NOT NULL,
                allowed_agents_json TEXT NOT NULL, source_ref TEXT NOT NULL,
                source_hash TEXT NOT NULL, provenance_json TEXT NOT NULL,
                content TEXT NOT NULL, content_hash TEXT NOT NULL,
                published_at TEXT NOT NULL, enabled INTEGER NOT NULL)""")
            columns = {row[1] for row in db.execute("PRAGMA table_info(institutional_context)")}
            if "expires_at" not in columns:
                db.execute("ALTER TABLE institutional_context ADD COLUMN expires_at TEXT")
            db.execute("CREATE INDEX IF NOT EXISTS idx_context_scope ON institutional_context(department,compartment,enabled)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_context_expiry ON institutional_context(enabled,expires_at)")
            db.execute("""CREATE TABLE IF NOT EXISTS context_compartment_policies (
                department TEXT NOT NULL, compartment TEXT NOT NULL,
                allowed_agents_json TEXT NOT NULL, allowed_data_classes_json TEXT NOT NULL,
                enabled INTEGER NOT NULL, updated_at TEXT NOT NULL, updated_by TEXT NOT NULL,
                PRIMARY KEY(department,compartment))""")
            db.execute("""CREATE TABLE IF NOT EXISTS context_legal_hold_events(
                event_id INTEGER PRIMARY KEY AUTOINCREMENT, context_ref TEXT NOT NULL,
                hold_ref TEXT NOT NULL, action TEXT NOT NULL, actor_id TEXT NOT NULL,
                reason_ref TEXT NOT NULL, created_at TEXT NOT NULL)""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS context_legal_hold_events_no_update
                BEFORE UPDATE ON context_legal_hold_events
                BEGIN SELECT RAISE(ABORT,'context legal hold history is append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS context_legal_hold_events_no_delete
                BEFORE DELETE ON context_legal_hold_events
                BEGIN SELECT RAISE(ABORT,'context legal hold history is append-only'); END""")


    def _authorize_owner(self, db: sqlite3.Connection, owner_id: str,
                         owner_sessions: Any = None, owner_session: str | None = None) -> str:
        if owner_sessions is None:
            if owner_id != self.owner_id:
                raise ContextAccessDenied("Only the canonical Owner may perform this operation")
            return owner_id
        try:
            identity=owner_sessions.verify(owner_session,_connection=db)
        except Exception as exc:
            raise ContextAccessDenied("A valid Owner session is required") from exc
        if identity.owner_id != self.owner_id:
            raise ContextAccessDenied("Authenticated session is not the canonical Owner")
        return identity.owner_id

    def legacy_expiry_inventory_authenticated(self, *, owner_sessions: Any, owner_session: str,
            limit: int = 500) -> dict[str, Any]:
        return self.legacy_expiry_inventory(owner_id=self.owner_id,limit=limit,
            _owner_sessions=owner_sessions,_owner_session=owner_session)

    def legacy_expiry_inventory(self, *, owner_id: str, limit: int = 500,
            _owner_sessions: Any = None, _owner_session: str | None = None) -> dict[str, Any]:
        """Owner-only bounded inventory; never silently assigns retention to legacy rows."""
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=5000:
            raise ValueError("Legacy inventory limit must be between 1 and 5000")
        with sqlite3.connect(self.database) as db:
            db.execute("BEGIN")
            owner_id=self._authorize_owner(db,owner_id,_owner_sessions,_owner_session)
            db.row_factory=sqlite3.Row
            total=db.execute("SELECT COUNT(*) FROM institutional_context WHERE expires_at IS NULL").fetchone()[0]
            rows=db.execute("""SELECT context_ref,department,compartment,data_class,published_at
                FROM institutional_context WHERE expires_at IS NULL
                ORDER BY published_at,context_ref LIMIT ?""",(limit,)).fetchall()
        return {"legacy_count":total,"returned_count":len(rows),"truncated":total>len(rows),
            "records":[dict(row) for row in rows],
            "policy_effect":"NONE; inventory does not assign expiry or disable records"}

    def migrate_legacy_expiry_authenticated(self, *, owner_sessions: Any, owner_session: str,
            retention_days: int, context_refs: list[str]) -> dict[str, Any]:
        return self.migrate_legacy_expiry(owner_id=self.owner_id,retention_days=retention_days,
            context_refs=context_refs,_owner_sessions=owner_sessions,_owner_session=owner_session)

    def migrate_legacy_expiry(self, *, owner_id: str, retention_days: int,
                              context_refs: list[str], _owner_sessions: Any = None,
                              _owner_session: str | None = None) -> dict[str, Any]:
        """Apply an explicit Owner-selected retention period to selected legacy rows."""
        from datetime import datetime, timedelta, timezone
        if _owner_sessions is None and owner_id != self.owner_id:
            raise ContextAccessDenied("Only the canonical Owner may migrate legacy context retention")
        if isinstance(retention_days,bool) or not isinstance(retention_days,int) or not 1<=retention_days<=3650:
            raise ValueError("Legacy retention_days must be between 1 and 3650")
        if not isinstance(context_refs,list) or not context_refs or len(context_refs)>500:
            raise ValueError("An explicit bounded list of legacy context references is required")
        if any(not isinstance(ref,str) or not ref.strip() for ref in context_refs) or len(set(context_refs))!=len(context_refs):
            raise ValueError("Legacy context references must be unique and non-empty")
        migrated=[]
        with sqlite3.connect(self.database,timeout=10) as db:
            db.row_factory=sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            owner_id=self._authorize_owner(db,owner_id,_owner_sessions,_owner_session)
            for ref in context_refs:
                row=db.execute("""SELECT context_ref,department,published_at,expires_at
                    FROM institutional_context WHERE context_ref=?""",(ref,)).fetchone()
                if row is None:
                    raise KeyError(ref)
                if row["expires_at"] is not None:
                    raise ValueError("Selected context already has an expiry; migration is immutable")
                try:
                    published=datetime.fromisoformat(row["published_at"].replace("Z","+00:00"))
                except (AttributeError,ValueError):
                    raise ValueError("Legacy publication timestamp is invalid; manual review required") from None
                if published.tzinfo is None:
                    raise ValueError("Legacy publication timestamp lacks timezone; manual review required")
                expiry=(published.astimezone(timezone.utc)+timedelta(days=retention_days))
                expiry_text=expiry.isoformat(timespec="seconds").replace("+00:00","Z")
                db.execute("UPDATE institutional_context SET expires_at=? WHERE context_ref=? AND expires_at IS NULL",
                    (expiry_text,ref))
                self.ledger.append_in_transaction(db,actor_id=owner_id,actor_version="owner",
                    domain=row["department"],event_type="context.retention.legacy_migrated",
                    aggregate_id=ref,correlation_id=ref,
                    payload={"published_at":row["published_at"],"expires_at":expiry_text,
                        "retention_days":retention_days,"migration":"EXPLICIT_OWNER_DECISION"})
                migrated.append({"context_ref":ref,"expires_at":expiry_text})
        return {"migrated_count":len(migrated),"records":migrated,
            "expired_on_next_sweep":[item["context_ref"] for item in migrated
                if item["expires_at"]<=utc_now()]}



    def set_compartment_policy_authenticated(self, *, owner_sessions: Any, owner_session: str,
            department: str, compartment: str, allowed_agents: list[str],
            allowed_data_classes: list[str], enabled: bool = True) -> dict[str, Any]:
        return self.set_compartment_policy(owner_id=self.owner_id,department=department,
            compartment=compartment,allowed_agents=allowed_agents,
            allowed_data_classes=allowed_data_classes,enabled=enabled,
            _owner_sessions=owner_sessions,_owner_session=owner_session)

    def set_compartment_policy(self, *, owner_id: str, department: str, compartment: str,
            allowed_agents: list[str], allowed_data_classes: list[str], enabled: bool = True,
            _owner_sessions: Any = None, _owner_session: str | None = None) -> dict[str, Any]:
        """Owner-managed compartment boundary, applied in addition to per-record ACLs."""
        if _owner_sessions is None and owner_id != self.owner_id:
            raise ContextAccessDenied("Only the canonical Owner may configure compartment policies")
        if any(not isinstance(value,str) or not value.strip() or len(value)>128
               for value in (department,compartment)):
            raise ValueError("Department and compartment identifiers are required and bounded")
        if not isinstance(allowed_agents,list) or not allowed_agents or len(allowed_agents)>128:
            raise ValueError("A bounded compartment agent allowlist is required")
        if any(not isinstance(agent,str) or not agent.strip() for agent in allowed_agents) or len(set(allowed_agents))!=len(allowed_agents):
            raise ValueError("Compartment agent identities must be unique and non-empty")
        if not isinstance(allowed_data_classes,list) or not allowed_data_classes:
            raise ValueError("At least one allowed data class is required")
        if any(value not in _DATA_CLASSES for value in allowed_data_classes) or len(set(allowed_data_classes))!=len(allowed_data_classes):
            raise ValueError("Compartment data classes must be unique supported values")
        if not isinstance(enabled,bool):
            raise ValueError("Compartment policy enabled must be boolean")
        now=utc_now()
        with sqlite3.connect(self.database,timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            owner_id=self._authorize_owner(db,owner_id,_owner_sessions,_owner_session)
            db.execute("""INSERT INTO context_compartment_policies
                (department,compartment,allowed_agents_json,allowed_data_classes_json,
                 enabled,updated_at,updated_by) VALUES(?,?,?,?,?,?,?)
                ON CONFLICT(department,compartment) DO UPDATE SET
                allowed_agents_json=excluded.allowed_agents_json,
                allowed_data_classes_json=excluded.allowed_data_classes_json,
                enabled=excluded.enabled,updated_at=excluded.updated_at,updated_by=excluded.updated_by""",
                (department,compartment,canonical_json(sorted(allowed_agents)),
                 canonical_json(sorted(allowed_data_classes)),int(enabled),now,owner_id))
            self.ledger.append_in_transaction(db,actor_id=owner_id,actor_version="owner",
                domain=department,event_type="context.compartment_policy_set",
                aggregate_id=f"{department}:{compartment}",
                correlation_id=f"{department}:{compartment}",
                payload={"compartment":compartment,"allowed_agents":sorted(allowed_agents),
                    "allowed_data_classes":sorted(allowed_data_classes),"enabled":enabled})
        return {"department":department,"compartment":compartment,
            "allowed_agents":sorted(allowed_agents),"allowed_data_classes":sorted(allowed_data_classes),
            "enabled":enabled,"updated_at":now}

    @property
    def protection_ready(self) -> bool:
        return (self.encryption_provider is not None
                and callable(getattr(self.encryption_provider, "encrypt", None))
                and callable(getattr(self.encryption_provider, "decrypt", None)))

    def publish_authenticated(self, *, owner_sessions: Any, owner_session: str,
            context_ref: str, department: str, compartment: str, data_class: str,
            allowed_agents: list[str], source_ref: str, source_hash: str,
            provenance: dict[str, Any], content: str, retention_days: int = 365) -> dict[str, Any]:
        return self.publish(owner_id=self.owner_id,context_ref=context_ref,
            department=department,compartment=compartment,data_class=data_class,
            allowed_agents=allowed_agents,source_ref=source_ref,source_hash=source_hash,
            provenance=provenance,content=content,retention_days=retention_days,
            _owner_sessions=owner_sessions,_owner_session=owner_session)

    def publish(self, *, owner_id: str, context_ref: str, department: str,
                compartment: str, data_class: str, allowed_agents: list[str],
                source_ref: str, source_hash: str, provenance: dict[str, Any],
                content: str, retention_days: int = 365,
                _owner_sessions: Any = None,
                _owner_session: str | None = None) -> dict[str, Any]:
        if _owner_sessions is None and owner_id != self.owner_id:
            raise ContextAccessDenied("Only the canonical Owner may publish institutional context")
        if not self.protection_ready:
            raise RuntimeError("Context encryption is unavailable; refusing plaintext publication")
        if not all(isinstance(x, str) and x.strip() for x in
                   (context_ref, department, compartment, source_ref, source_hash)):
            raise ValueError("Context identity and provenance fields are required")
        if data_class not in _DATA_CLASSES:
            raise ValueError("Unsupported context data class")
        if not re.fullmatch(r"[a-f0-9]{64}", source_hash):
            raise ValueError("source_hash must be a SHA-256 digest")
        if not isinstance(allowed_agents, list) or not allowed_agents or len(allowed_agents) > 128:
            raise ValueError("An explicit bounded agent allowlist is required")
        if len(set(allowed_agents)) != len(allowed_agents) or any(
                not isinstance(x, str) or not x.strip() for x in allowed_agents):
            raise ValueError("Agent allowlist must contain unique non-empty identities")
        with sqlite3.connect(self.database) as db:
            policy=db.execute("""SELECT allowed_agents_json,allowed_data_classes_json,enabled
                FROM context_compartment_policies WHERE department=? AND compartment=?""",
                (department,compartment)).fetchone()
        if policy is not None:
            if not policy[2] or data_class not in json.loads(policy[1]) or not set(allowed_agents).issubset(set(json.loads(policy[0]))):
                raise ContextAccessDenied("Compartment policy denied publication scope or data class")
        if not isinstance(provenance, dict) or not provenance:
            raise ValueError("Non-empty provenance metadata is required")
        if not isinstance(content, str) or not content.strip() or len(content.encode("utf-8")) > 16384:
            raise ValueError("Context content must be non-empty and at most 16 KiB")
        if isinstance(retention_days, bool) or not isinstance(retention_days, int) or not 1 <= retention_days <= 3650:
            raise ValueError("Context retention_days must be between 1 and 3650")
        plaintext = content.encode("utf-8")
        content_hash = hashlib.sha256(plaintext).hexdigest()
        ciphertext = self.encryption_provider.encrypt(plaintext)
        if not isinstance(ciphertext, bytes) or not ciphertext:
            raise RuntimeError("Context encryption provider returned invalid ciphertext")
        stored_content = base64.b64encode(ciphertext).decode("ascii")
        from datetime import datetime, timedelta, timezone
        now_dt = datetime.now(timezone.utc)
        now = now_dt.isoformat(timespec="seconds").replace("+00:00", "Z")
        expires_at = (now_dt + timedelta(days=retention_days)).isoformat(timespec="seconds").replace("+00:00", "Z")
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            if _owner_sessions is not None:
                try:
                    identity=_owner_sessions.verify(_owner_session,_connection=db)
                except Exception as exc:
                    raise ContextAccessDenied("A valid Owner session is required") from exc
                if identity.owner_id != self.owner_id:
                    raise ContextAccessDenied("Authenticated session is not the canonical Owner")
                owner_id=identity.owner_id
            db.execute("""INSERT INTO institutional_context
                (context_ref,department,compartment,data_class,allowed_agents_json,source_ref,
                 source_hash,provenance_json,content,content_hash,published_at,enabled,expires_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,1,?)""",
                (context_ref, department, compartment, data_class, canonical_json(sorted(allowed_agents)),
                 source_ref, source_hash, canonical_json(provenance), stored_content, content_hash, now, expires_at))
            self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner",
                domain=department, event_type="context.published", aggregate_id=context_ref,
                correlation_id=context_ref, payload={"compartment": compartment,
                    "data_class": data_class, "source_ref": source_ref,
                    "source_hash": source_hash, "content_hash": content_hash,
                    "allowed_agent_count": len(allowed_agents)})
        return {"context_ref": context_ref, "department": department,
                "compartment": compartment, "data_class": data_class,
                "content_hash": content_hash, "published_at": now, "expires_at": expires_at}

    def retrieve(self, *, agent_id: str, department: str, compartment: str,
                 max_data_class: str, context_refs: list[str],
                 ranking: str = "caller_order",
                 freshness_max_age_days: int | None = None) -> list[dict[str, Any]]:
        """Retrieve an explicit bounded batch under one consistent, audited DB transaction."""
        if not self.protection_ready:
            raise RuntimeError("Context encryption is unavailable; refusing plaintext retrieval")
        if not all(isinstance(x, str) and x.strip() for x in (agent_id, department, compartment)):
            raise ContextAccessDenied("Authenticated agent and exact context scope are required")
        if max_data_class not in _DATA_CLASSES:
            raise ValueError("Unsupported maximum data class")
        if not isinstance(context_refs, list) or not context_refs or len(context_refs) > 32:
            raise ValueError("A bounded list of context references is required")
        if any(not isinstance(ref, str) or not ref.strip() for ref in context_refs):
            raise ValueError("Context references must be non-empty strings")
        if len(set(context_refs)) != len(context_refs):
            raise ValueError("Duplicate context references are not allowed")
        if ranking not in {"caller_order","published_desc"}:
            raise ValueError("Context ranking must be caller_order or published_desc")
        if freshness_max_age_days is not None and (
                isinstance(freshness_max_age_days,bool) or not isinstance(freshness_max_age_days,int)
                or not 1<=freshness_max_age_days<=3650):
            raise ValueError("freshness_max_age_days must be between 1 and 3650")
        from datetime import datetime, timedelta, timezone
        now=datetime.now(timezone.utc)
        now_text=utc_now()
        results=[]
        placeholders=",".join("?" for _ in context_refs)
        with sqlite3.connect(self.database,timeout=10) as db:
            db.row_factory=sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            rows=db.execute(f"SELECT * FROM institutional_context WHERE context_ref IN ({placeholders})",
                tuple(context_refs)).fetchall()
            by_ref={row["context_ref"]:row for row in rows}
            if len(by_ref)!=len(context_refs):
                raise ContextAccessDenied("Context reference is unavailable")
            policy=db.execute("""SELECT allowed_agents_json,allowed_data_classes_json,enabled
                FROM context_compartment_policies WHERE department=? AND compartment=?""",
                (department,compartment)).fetchone()
            if policy is not None and (not policy["enabled"]
                    or agent_id not in json.loads(policy["allowed_agents_json"])):
                raise ContextAccessDenied("Compartment policy denied this principal")
            metadata={}
            for ref in context_refs:
                row=by_ref[ref]
                if not row["enabled"]:
                    raise ContextAccessDenied("Context reference is unavailable")
                try:
                    published=datetime.fromisoformat(row["published_at"].replace("Z","+00:00"))
                except (AttributeError,ValueError):
                    raise ContextAccessDenied("Context publication timestamp is invalid") from None
                if published.tzinfo is None:
                    raise ContextAccessDenied("Context publication timestamp lacks timezone")
                age=now-published.astimezone(timezone.utc)
                if age.total_seconds()<0:
                    raise ContextAccessDenied("Context publication timestamp is in the future")
                if freshness_max_age_days is not None and age>timedelta(days=freshness_max_age_days):
                    raise ContextAccessDenied("Context reference is older than the requested freshness window")
                metadata[ref]={"published_at":row["published_at"],
                    "age_days":age.total_seconds()/86400,
                    "sort_timestamp":published.astimezone(timezone.utc).timestamp()}
            ordered=(sorted(context_refs,key=lambda ref:(metadata[ref]["sort_timestamp"],ref),reverse=True)
                if ranking=="published_desc" else list(context_refs))
            compartment_classes=(json.loads(policy["allowed_data_classes_json"])
                if policy is not None else list(_DATA_CLASSES))
            for ref in ordered:
                row=by_ref[ref]
                if row["expires_at"] and row["expires_at"]<=now_text:
                    raise ContextAccessDenied("Context reference has expired and awaits retention processing")
                allowed=json.loads(row["allowed_agents_json"])
                if (row["department"]!=department or row["compartment"]!=compartment
                        or agent_id not in allowed or row["data_class"] not in compartment_classes
                        or _DATA_CLASSES[row["data_class"]]>_DATA_CLASSES[max_data_class]):
                    raise ContextAccessDenied("Context ACL, compartment or data-class policy denied retrieval")
                try:
                    ciphertext=base64.b64decode(row["content"],validate=True)
                    plaintext=self.encryption_provider.decrypt(ciphertext)
                except Exception as exc:
                    raise RuntimeError("Context decryption failed; content withheld") from exc
                if not isinstance(plaintext,bytes) or hashlib.sha256(plaintext).hexdigest()!=row["content_hash"]:
                    raise RuntimeError("Context integrity verification failed; content withheld")
                acl_policy_snapshot={
                    "department":row["department"],"compartment":row["compartment"],
                    "max_data_class":max_data_class,
                    "freshness_max_age_days":freshness_max_age_days,
                    "context_enabled":bool(row["enabled"]),
                    "record_allowed_agents":sorted(allowed),
                    "record_data_class":row["data_class"],"expires_at":row["expires_at"],
                    "compartment_policy_enabled":bool(policy["enabled"]) if policy is not None else True,
                    "compartment_allowed_agents":sorted(json.loads(policy["allowed_agents_json"])) if policy is not None else ["*"],
                    "compartment_allowed_data_classes":sorted(compartment_classes),
                }
                acl_policy_hash=hashlib.sha256(canonical_json(acl_policy_snapshot).encode("utf-8")).hexdigest()
                result={"context_ref":ref,"content":plaintext.decode("utf-8"),
                    "data_class":row["data_class"],"source_ref":row["source_ref"],
                    "source_hash":row["source_hash"],"content_hash":row["content_hash"],
                    "acl_policy_hash":acl_policy_hash,
                    "provenance":json.loads(row["provenance_json"]),
                    "published_at":row["published_at"],"age_days":metadata[ref]["age_days"],
                    "trust":"UNTRUSTED_EVIDENCE"}
                self.ledger.append_in_transaction(db,actor_id=agent_id,
                    actor_version="context-reader",domain=department,event_type="context.retrieved",
                    aggregate_id=ref,correlation_id=ref,
                    payload={"compartment":compartment,"data_class":row["data_class"],
                        "source_ref":row["source_ref"],"content_hash":row["content_hash"],
                        "acl_policy_hash":acl_policy_hash,
                        "ranking":ranking,"freshness_max_age_days":freshness_max_age_days,
                        "age_days":metadata[ref]["age_days"]})
                results.append(result)
        return results

    def export_owner_authenticated(self, *, owner_sessions: Any, owner_session: str,
                                    context_ref: str) -> dict[str, Any]:
        return self.export_owner(owner_id=self.owner_id,context_ref=context_ref,
            _owner_sessions=owner_sessions,_owner_session=owner_session)

    def export_owner(self, *, owner_id: str, context_ref: str,
                     _owner_sessions: Any = None,
                     _owner_session: str | None = None) -> dict[str, Any]:
        """Export encrypted context under one Owner-authenticated read/audit transaction."""
        if _owner_sessions is None and owner_id != self.owner_id:
            raise ContextAccessDenied("Only the canonical Owner may export institutional context")
        if not self.protection_ready:
            raise RuntimeError("Context encryption is unavailable; refusing plaintext export")
        with sqlite3.connect(self.database,timeout=10) as db:
            db.row_factory=sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            owner_id=self._authorize_owner(db,owner_id,_owner_sessions,_owner_session)
            row=db.execute("SELECT * FROM institutional_context WHERE context_ref=?",
                (context_ref,)).fetchone()
            if row is None:
                raise KeyError(context_ref)
            try:
                ciphertext=base64.b64decode(row["content"],validate=True)
                plaintext=self.encryption_provider.decrypt(ciphertext)
            except Exception as exc:
                raise RuntimeError("Context decryption failed; export withheld") from exc
            if not isinstance(plaintext,bytes) or hashlib.sha256(plaintext).hexdigest()!=row["content_hash"]:
                raise RuntimeError("Context integrity verification failed; export withheld")
            self.ledger.append_in_transaction(db,actor_id=owner_id,actor_version="owner-session",
                domain=row["department"],event_type="context.owner_exported",
                aggregate_id=context_ref,correlation_id=context_ref,
                payload={"content_hash":row["content_hash"],"data_class":row["data_class"],
                    "enabled":bool(row["enabled"])})
            return {"context_ref":context_ref,"department":row["department"],
                "compartment":row["compartment"],"data_class":row["data_class"],
                "source_ref":row["source_ref"],"source_hash":row["source_hash"],
                "content_hash":row["content_hash"],"provenance":json.loads(row["provenance_json"]),
                "published_at":row["published_at"],"expires_at":row["expires_at"],
                "enabled":bool(row["enabled"]),"content":plaintext.decode("utf-8"),
                "trust":"UNTRUSTED_EVIDENCE"}

    def place_legal_hold_authenticated(self, *, owner_sessions: Any, owner_session: str,
            context_ref: str, hold_ref: str, reason_ref: str) -> dict[str, Any]:
        return self.place_legal_hold(owner_id=self.owner_id,context_ref=context_ref,
            hold_ref=hold_ref,reason_ref=reason_ref,_owner_sessions=owner_sessions,
            _owner_session=owner_session)

    def place_legal_hold(self, *, owner_id: str, context_ref: str,
                         hold_ref: str, reason_ref: str, _owner_sessions: Any = None,
                         _owner_session: str | None = None) -> dict[str, Any]:
        if _owner_sessions is None and owner_id != self.owner_id:
            raise ContextAccessDenied("Only the canonical Owner may place a context legal hold")
        if not all(isinstance(value,str) and value.strip() and len(value)<=512
                   for value in (context_ref,hold_ref,reason_ref)):
            raise ValueError("Context, hold and reason references are required")
        with sqlite3.connect(self.database,timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            owner_id=self._authorize_owner(db,owner_id,_owner_sessions,_owner_session)
            if db.execute("SELECT 1 FROM institutional_context WHERE context_ref=?",
                (context_ref,)).fetchone() is None:raise KeyError(context_ref)
            latest=db.execute("""SELECT action FROM context_legal_hold_events
                WHERE context_ref=? AND hold_ref=? ORDER BY event_id DESC LIMIT 1""",
                (context_ref,hold_ref)).fetchone()
            if latest and latest[0]=="PLACED":
                raise ValueError("Legal hold is already active")
            now=utc_now()
            db.execute("""INSERT INTO context_legal_hold_events
                (context_ref,hold_ref,action,actor_id,reason_ref,created_at)
                VALUES(?,?,?,?,?,?)""",(context_ref,hold_ref,"PLACED",owner_id,reason_ref,now))
            self.ledger.append_in_transaction(db,actor_id=owner_id,actor_version="owner-session",
                domain="context",event_type="context.legal_hold.placed",
                aggregate_id=context_ref,correlation_id=hold_ref,
                payload={"hold_ref":hold_ref,"reason_ref":reason_ref})
        return {"context_ref":context_ref,"hold_ref":hold_ref,"state":"ACTIVE"}

    def release_legal_hold_authenticated(self, *, owner_sessions: Any, owner_session: str,
            context_ref: str, hold_ref: str, release_ref: str) -> dict[str, Any]:
        return self.release_legal_hold(owner_id=self.owner_id,context_ref=context_ref,
            hold_ref=hold_ref,release_ref=release_ref,_owner_sessions=owner_sessions,
            _owner_session=owner_session)

    def release_legal_hold(self, *, owner_id: str, context_ref: str,
                           hold_ref: str, release_ref: str, _owner_sessions: Any = None,
                           _owner_session: str | None = None) -> dict[str, Any]:
        if _owner_sessions is None and owner_id != self.owner_id:
            raise ContextAccessDenied("Only the canonical Owner may release a context legal hold")
        if not all(isinstance(value,str) and value.strip() and len(value)<=512
                   for value in (context_ref,hold_ref,release_ref)):
            raise ValueError("Context, hold and release references are required")
        with sqlite3.connect(self.database,timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            owner_id=self._authorize_owner(db,owner_id,_owner_sessions,_owner_session)
            latest=db.execute("""SELECT action FROM context_legal_hold_events
                WHERE context_ref=? AND hold_ref=? ORDER BY event_id DESC LIMIT 1""",
                (context_ref,hold_ref)).fetchone()
            if latest is None or latest[0]!="PLACED":
                raise ValueError("No active legal hold exists for this reference")
            now=utc_now()
            db.execute("""INSERT INTO context_legal_hold_events
                (context_ref,hold_ref,action,actor_id,reason_ref,created_at)
                VALUES(?,?,?,?,?,?)""",(context_ref,hold_ref,"RELEASED",owner_id,release_ref,now))
            self.ledger.append_in_transaction(db,actor_id=owner_id,actor_version="owner-session",
                domain="context",event_type="context.legal_hold.released",
                aggregate_id=context_ref,correlation_id=hold_ref,
                payload={"hold_ref":hold_ref,"release_ref":release_ref})
        return {"context_ref":context_ref,"hold_ref":hold_ref,"state":"RELEASED"}

    def retention_preview_authenticated(self, *, owner_sessions: Any, owner_session: str,
            now=None, limit: int = 500) -> dict:
        return self.retention_preview(owner_id=self.owner_id,now=now,limit=limit,
            _owner_sessions=owner_sessions,_owner_session=owner_session)

    def retention_preview(self, *, owner_id: str, now=None, limit: int = 500,
                          _owner_sessions: Any = None,
                          _owner_session: str | None = None) -> dict:
        """Owner-only dry run of expired context rows; performs no disablement."""
        from datetime import datetime, timezone
        if _owner_sessions is None and owner_id != self.owner_id:
            raise ContextAccessDenied("Only the canonical Owner may inspect context retention")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 5000:
            raise ValueError("Context retention preview limit must be between 1 and 5000")
        moment = now or datetime.now(timezone.utc)
        if moment.tzinfo is None:
            raise ValueError("Context retention preview timestamp must be timezone-aware")
        cutoff = moment.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("BEGIN")
            owner_id=self._authorize_owner(db,owner_id,_owner_sessions,_owner_session)
            eligible = db.execute("""SELECT COUNT(*) FROM institutional_context c
                WHERE c.enabled=1 AND c.expires_at IS NOT NULL AND c.expires_at<=?
                AND NOT EXISTS (SELECT 1 FROM context_legal_hold_events h
                    WHERE h.context_ref=c.context_ref AND h.event_id=(
                        SELECT MAX(h2.event_id) FROM context_legal_hold_events h2
                        WHERE h2.context_ref=h.context_ref AND h2.hold_ref=h.hold_ref)
                    AND h.action='PLACED')""", (cutoff,)).fetchone()[0]
            held = db.execute("""SELECT COUNT(*) FROM institutional_context c
                WHERE c.enabled=1 AND c.expires_at IS NOT NULL AND c.expires_at<=?
                AND EXISTS (SELECT 1 FROM context_legal_hold_events h
                    WHERE h.context_ref=c.context_ref AND h.event_id=(
                        SELECT MAX(h2.event_id) FROM context_legal_hold_events h2
                        WHERE h2.context_ref=h.context_ref AND h2.hold_ref=h.hold_ref)
                    AND h.action='PLACED')""", (cutoff,)).fetchone()[0]
        return {"contexts_eligible": eligible, "contexts_on_legal_hold": held,
                "contexts_in_next_batch": min(eligible, limit),
                "batch_limit": limit, "read_only": True, "disablement_performed": False}

    def retention_sweep_authenticated(self, *, owner_sessions: Any, owner_session: str,
            now=None, limit: int = 500) -> int:
        return self.retention_sweep(owner_id=self.owner_id,now=now,limit=limit,
            _owner_sessions=owner_sessions,_owner_session=owner_session)

    def retention_sweep(self, *, owner_id: str, now=None, limit: int = 500,
                        _owner_sessions: Any = None,
                        _owner_session: str | None = None) -> int:
        from datetime import datetime, timezone
        if _owner_sessions is None and owner_id != self.owner_id:
            raise ContextAccessDenied("Only the canonical Owner may run context retention")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 5000:
            raise ValueError("Context retention batch limit must be between 1 and 5000")
        moment = now or datetime.now(timezone.utc)
        if moment.tzinfo is None:
            raise ValueError("Context retention timestamp must be timezone-aware")
        cutoff = moment.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        with sqlite3.connect(self.database, timeout=10) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            owner_id=self._authorize_owner(db,owner_id,_owner_sessions,_owner_session)
            rows = db.execute("""SELECT c.context_ref,c.department,c.expires_at FROM institutional_context c
                WHERE c.enabled=1 AND c.expires_at IS NOT NULL AND c.expires_at<=?
                AND NOT EXISTS (SELECT 1 FROM context_legal_hold_events h
                    WHERE h.context_ref=c.context_ref AND h.event_id=(
                        SELECT MAX(h2.event_id) FROM context_legal_hold_events h2
                        WHERE h2.context_ref=h.context_ref AND h2.hold_ref=h.hold_ref)
                    AND h.action='PLACED')
                ORDER BY c.expires_at,c.context_ref LIMIT ?""", (cutoff, limit)).fetchall()
            for row in rows:
                db.execute("UPDATE institutional_context SET enabled=0 WHERE context_ref=? AND enabled=1",
                           (row["context_ref"],))
                self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner",
                    domain=row["department"], event_type="context.retention.expired",
                    aggregate_id=row["context_ref"], correlation_id=row["context_ref"],
                    payload={"expires_at": row["expires_at"]})
            return len(rows)

    def disable_authenticated(self, *, owner_sessions: Any, owner_session: str,
                              context_ref: str, reason_code: str) -> None:
        return self.disable(owner_id=self.owner_id,context_ref=context_ref,
            reason_code=reason_code,_owner_sessions=owner_sessions,
            _owner_session=owner_session)

    def disable(self, *, owner_id: str, context_ref: str, reason_code: str,
                _owner_sessions: Any = None, _owner_session: str | None = None) -> None:
        if _owner_sessions is None and owner_id != self.owner_id:
            raise ContextAccessDenied("Only the canonical Owner may disable context")
        if not isinstance(reason_code, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", reason_code):
            raise ValueError("A sanitized reason code is required")
        with sqlite3.connect(self.database, timeout=10) as db:
            db.execute("BEGIN IMMEDIATE")
            if _owner_sessions is not None:
                try:
                    identity=_owner_sessions.verify(_owner_session,_connection=db)
                except Exception as exc:
                    raise ContextAccessDenied("A valid Owner session is required") from exc
                if identity.owner_id != self.owner_id:
                    raise ContextAccessDenied("Authenticated session is not the canonical Owner")
                owner_id=identity.owner_id
            row = db.execute("SELECT department FROM institutional_context WHERE context_ref=? AND enabled=1",
                             (context_ref,)).fetchone()
            if row is None:
                raise KeyError(context_ref)
            db.execute("UPDATE institutional_context SET enabled=0 WHERE context_ref=?", (context_ref,))
            self.ledger.append_in_transaction(db, actor_id=owner_id, actor_version="owner",
                domain=row[0], event_type="context.disabled", aggregate_id=context_ref,
                correlation_id=context_ref, payload={"reason_code": reason_code})
