"""Commercial experiment and revenue-evidence ledger for WI Venture Foundry.

This module records evidence supplied by authorized operators. It does not contact
buyers, issue invoices, accept payments, sign contracts, or create revenue. Monetary
values are integer minor units and evidence states are deliberately distinct.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import uuid
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class CommercialEvidenceError(ValueError):
    """Commercial experiment or evidence violates its governance contract."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _currency(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z]{3}", value):
        raise CommercialEvidenceError("Currency must be a three-letter ISO-style code")
    return value.upper()


class CommercialEvidenceLedger:
    EXPERIMENT_STATES = {"DRAFT", "APPROVED", "ACTIVE", "STOPPED", "COMPLETED"}
    PIPELINE_STATES = {"LEAD", "QUALIFIED", "PROPOSAL", "SIGNED", "INVOICED", "COLLECTED", "REFUNDED", "LOST"}
    EVIDENCE_TYPES = {
        "PUBLIC_DEMAND_SIGNAL", "BUYER_INTERVIEW", "WILLINGNESS_TO_PAY",
        "SIGNED_CONTRACT", "INVOICE_ISSUED", "PAYMENT_COLLECTED",
        "REFUND_ISSUED", "CUSTOMER_OUTCOME", "OTHER",
        "PAYMENT_PROCESSING_FEE", "INFRASTRUCTURE_COST", "SUPPORT_COST",
        "ACQUISITION_COST", "OTHER_VARIABLE_COST", "FIXED_COST",
    }
    REVENUE_EVIDENCE_TYPES = {"SIGNED_CONTRACT", "INVOICE_ISSUED", "PAYMENT_COLLECTED", "REFUND_ISSUED"}
    COST_EVIDENCE_TYPES = {
        "PAYMENT_PROCESSING_FEE", "INFRASTRUCTURE_COST", "SUPPORT_COST",
        "ACQUISITION_COST", "OTHER_VARIABLE_COST", "FIXED_COST",
    }
    MAX_MINOR_UNITS = (1 << 63) - 1

    def __init__(self, database: str | Path, *, owner_id: str = "owner"):
        self.database = str(database)
        if self.database == ":memory:":
            raise ValueError("Commercial evidence ledger requires a file-backed database")
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("owner_id must be non-empty")
        self.owner_id = owner_id
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as db:
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS commercial_experiments (
                    experiment_id TEXT PRIMARY KEY,
                    venture_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    hypothesis TEXT NOT NULL,
                    target_buyer TEXT NOT NULL,
                    metric TEXT NOT NULL,
                    cohort TEXT NOT NULL,
                    stop_rule TEXT NOT NULL,
                    currency TEXT NOT NULL,
                    max_cost_minor INTEGER NOT NULL CHECK(max_cost_minor=0),
                    state TEXT NOT NULL CHECK(state IN ('DRAFT','APPROVED','ACTIVE','STOPPED','COMPLETED')),
                    approval_ref TEXT,
                    created_by TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS commercial_buyers (
                    buyer_ref TEXT PRIMARY KEY,
                    experiment_id TEXT NOT NULL REFERENCES commercial_experiments(experiment_id),
                    consent_ref TEXT NOT NULL,
                    pipeline_state TEXT NOT NULL CHECK(pipeline_state IN
                      ('LEAD','QUALIFIED','PROPOSAL','SIGNED','INVOICED','COLLECTED','REFUNDED','LOST')),
                    currency TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    recorded_by TEXT NOT NULL DEFAULT 'legacy:unknown'
                );
                CREATE TABLE IF NOT EXISTS commercial_evidence (
                    evidence_id TEXT PRIMARY KEY,
                    experiment_id TEXT NOT NULL REFERENCES commercial_experiments(experiment_id),
                    buyer_ref TEXT REFERENCES commercial_buyers(buyer_ref),
                    evidence_type TEXT NOT NULL,
                    source_ref TEXT NOT NULL,
                    source_sha256 TEXT NOT NULL,
                    consent_ref TEXT,
                    amount_minor INTEGER,
                    currency TEXT,
                    recorded_by TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    UNIQUE(experiment_id,source_sha256,evidence_type)
                );
                CREATE TABLE IF NOT EXISTS commercial_events (
                    event_id TEXT PRIMARY KEY,
                    experiment_id TEXT NOT NULL REFERENCES commercial_experiments(experiment_id),
                    actor_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    occurred_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS commercial_evidence_reviews (
                    review_id TEXT PRIMARY KEY,
                    evidence_id TEXT NOT NULL REFERENCES commercial_evidence(evidence_id),
                    reviewer_id TEXT NOT NULL,
                    reviewer_runtime_version TEXT NOT NULL,
                    review_state TEXT NOT NULL CHECK(review_state IN (
                        'SOURCE_REFERENCE_REVIEWED','NEEDS_MORE_EVIDENCE','REJECTED')),
                    confidence REAL NOT NULL CHECK(confidence >= 0 AND confidence <= 1),
                    rationale_ref TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(evidence_id,reviewer_id)
                );
                CREATE INDEX IF NOT EXISTS idx_commercial_evidence_review
                    ON commercial_evidence_reviews(evidence_id,created_at);
                CREATE TRIGGER IF NOT EXISTS prevent_commercial_review_update
                BEFORE UPDATE ON commercial_evidence_reviews
                BEGIN SELECT RAISE(ABORT, 'commercial evidence reviews are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_commercial_review_delete
                BEFORE DELETE ON commercial_evidence_reviews
                BEGIN SELECT RAISE(ABORT, 'commercial evidence reviews are immutable'); END;
                CREATE INDEX IF NOT EXISTS idx_commercial_buyers_exp
                  ON commercial_buyers(experiment_id,pipeline_state);
                CREATE INDEX IF NOT EXISTS idx_commercial_evidence_exp
                  ON commercial_evidence(experiment_id,evidence_type,created_at);
                CREATE TRIGGER IF NOT EXISTS prevent_commercial_event_update
                BEFORE UPDATE ON commercial_events
                BEGIN SELECT RAISE(ABORT, 'commercial events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_commercial_event_delete
                BEFORE DELETE ON commercial_events
                BEGIN SELECT RAISE(ABORT, 'commercial events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_commercial_evidence_update
                BEFORE UPDATE ON commercial_evidence
                BEGIN SELECT RAISE(ABORT, 'commercial evidence is immutable'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_commercial_evidence_delete
                BEFORE DELETE ON commercial_evidence
                BEGIN SELECT RAISE(ABORT, 'commercial evidence cannot be deleted'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_commercial_experiment_payload_update
                BEFORE UPDATE ON commercial_experiments
                WHEN OLD.experiment_id IS NOT NEW.experiment_id
                  OR OLD.venture_id IS NOT NEW.venture_id
                  OR OLD.title IS NOT NEW.title
                  OR OLD.hypothesis IS NOT NEW.hypothesis
                  OR OLD.target_buyer IS NOT NEW.target_buyer
                  OR OLD.metric IS NOT NEW.metric
                  OR OLD.cohort IS NOT NEW.cohort
                  OR OLD.stop_rule IS NOT NEW.stop_rule
                  OR OLD.currency IS NOT NEW.currency
                  OR OLD.max_cost_minor IS NOT NEW.max_cost_minor
                  OR OLD.created_by IS NOT NEW.created_by
                  OR OLD.created_at IS NOT NEW.created_at
                BEGIN SELECT RAISE(ABORT, 'commercial experiment definition is immutable'); END;
                CREATE TRIGGER IF NOT EXISTS enforce_commercial_experiment_states
                BEFORE UPDATE OF state ON commercial_experiments
                WHEN NOT (
                  OLD.state = NEW.state
                  OR (OLD.state = 'DRAFT' AND NEW.state = 'APPROVED')
                  OR (OLD.state = 'APPROVED' AND NEW.state IN ('ACTIVE','STOPPED'))
                  OR (OLD.state = 'ACTIVE' AND NEW.state IN ('STOPPED','COMPLETED'))
                )
                BEGIN SELECT RAISE(ABORT, 'invalid commercial experiment state transition'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_commercial_experiment_delete
                BEFORE DELETE ON commercial_experiments
                BEGIN SELECT RAISE(ABORT, 'commercial experiments cannot be deleted'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_commercial_buyer_delete
                BEFORE DELETE ON commercial_buyers
                BEGIN SELECT RAISE(ABORT, 'commercial buyer records cannot be deleted'); END;
                CREATE TRIGGER IF NOT EXISTS prevent_commercial_buyer_identity_update
                BEFORE UPDATE ON commercial_buyers
                WHEN OLD.buyer_ref IS NOT NEW.buyer_ref
                  OR OLD.experiment_id IS NOT NEW.experiment_id
                  OR OLD.consent_ref IS NOT NEW.consent_ref
                  OR OLD.currency IS NOT NEW.currency
                  OR OLD.created_at IS NOT NEW.created_at
                BEGIN SELECT RAISE(ABORT, 'commercial buyer identity is immutable'); END;
                CREATE TRIGGER IF NOT EXISTS enforce_commercial_buyer_states
                BEFORE UPDATE OF pipeline_state ON commercial_buyers
                WHEN NOT (
                  OLD.pipeline_state = NEW.pipeline_state
                  OR (OLD.pipeline_state = 'LEAD' AND NEW.pipeline_state IN ('QUALIFIED','LOST'))
                  OR (OLD.pipeline_state = 'QUALIFIED' AND NEW.pipeline_state IN ('PROPOSAL','LOST'))
                  OR (OLD.pipeline_state = 'PROPOSAL' AND NEW.pipeline_state IN ('SIGNED','LOST'))
                  OR (OLD.pipeline_state = 'SIGNED' AND NEW.pipeline_state IN ('INVOICED','LOST'))
                  OR (OLD.pipeline_state = 'INVOICED' AND NEW.pipeline_state IN ('COLLECTED','LOST'))
                  OR (OLD.pipeline_state = 'COLLECTED' AND NEW.pipeline_state = 'REFUNDED')
                )
                BEGIN SELECT RAISE(ABORT, 'invalid commercial buyer pipeline transition'); END;
            """)
            buyer_columns = {row[1] for row in db.execute("PRAGMA table_info(commercial_buyers)")}
            if "recorded_by" not in buyer_columns:
                db.execute("ALTER TABLE commercial_buyers ADD COLUMN recorded_by TEXT NOT NULL DEFAULT 'legacy:unknown'")
            db.execute("""CREATE TRIGGER IF NOT EXISTS prevent_commercial_buyer_recorder_update
                BEFORE UPDATE OF recorded_by ON commercial_buyers
                WHEN OLD.recorded_by IS NOT NEW.recorded_by
                BEGIN SELECT RAISE(ABORT, 'commercial buyer recorder is immutable'); END""")

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=10000")
        return db

    @contextmanager
    def _connection(self):
        db = self._connect()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def _connection_scope(self, connection: sqlite3.Connection | None = None):
        if connection is None:
            return self._connection()
        if not isinstance(connection, sqlite3.Connection) or not connection.in_transaction:
            raise CommercialEvidenceError("Shared commercial writes require an active caller transaction")
        return nullcontext(connection)

    def _event(self, db, experiment_id: str, actor_id: str, event_type: str, payload: dict[str, Any]):
        db.execute(
            "INSERT INTO commercial_events VALUES (?,?,?,?,?,?)",
            (str(uuid.uuid4()), experiment_id, actor_id, event_type,
             _hash(_canonical(payload)), _now()),
        )

    def create_experiment(
        self, *, actor_id: str, experiment_id: str, venture_id: str, title: str,
        hypothesis: str, target_buyer: str, metric: str, cohort: str,
        stop_rule: str, currency: str = "EUR",
        _connection: sqlite3.Connection | None = None,
    ) -> dict[str, Any]:
        if actor_id != self.owner_id:
            raise PermissionError("Only Owner can create a commercial experiment")
        fields = {
            "experiment_id": experiment_id, "venture_id": venture_id, "title": title,
            "hypothesis": hypothesis, "target_buyer": target_buyer, "metric": metric,
            "cohort": cohort, "stop_rule": stop_rule,
        }
        for name, value in fields.items():
            if not isinstance(value, str) or not value.strip() or len(value) > 1000:
                raise CommercialEvidenceError(f"{name} must be a non-empty bounded string")
        curr = _currency(currency)
        now = _now()
        with self._connection_scope(_connection) as db:
            try:
                db.execute(
                    """INSERT INTO commercial_experiments
                    VALUES (?,?,?,?,?,?,?,?,?,0,'DRAFT',NULL,?,?,?)""",
                    (experiment_id, venture_id, title, hypothesis, target_buyer,
                     metric, cohort, stop_rule, curr, actor_id, now, now),
                )
            except sqlite3.IntegrityError as exc:
                raise CommercialEvidenceError("Experiment ID already exists or violates a constraint") from exc
            self._event(db, experiment_id, actor_id, "EXPERIMENT_CREATED", fields | {"currency": curr})
            return self._experiment(db, experiment_id)

    @staticmethod
    def _experiment(db, experiment_id: str) -> dict[str, Any]:
        row = db.execute(
            "SELECT * FROM commercial_experiments WHERE experiment_id=?",
            (experiment_id,),
        ).fetchone()
        if row is None:
            raise CommercialEvidenceError("Unknown experiment")
        return dict(row)

    def approve_experiment(self, *, actor_id: str, experiment_id: str, approval_ref: str,
                           _connection: sqlite3.Connection | None = None) -> dict[str, Any]:
        if actor_id != self.owner_id:
            raise PermissionError("Only Owner can approve an experiment")
        if not isinstance(approval_ref, str) or not approval_ref.strip() or len(approval_ref) > 500:
            raise CommercialEvidenceError("Owner approval reference is required")
        with self._connection_scope(_connection) as db:
            experiment = self._experiment(db, experiment_id)
            if experiment["state"] != "DRAFT":
                raise CommercialEvidenceError("Only a draft experiment can be approved")
            db.execute(
                "UPDATE commercial_experiments SET state='APPROVED',approval_ref=?,updated_at=? WHERE experiment_id=?",
                (approval_ref, _now(), experiment_id),
            )
            self._event(db, experiment_id, actor_id, "EXPERIMENT_APPROVED",
                        {"approval_ref": approval_ref, "max_cost_minor": 0})
            return self._experiment(db, experiment_id)

    def activate_experiment(self, *, actor_id: str, experiment_id: str,
                            _connection: sqlite3.Connection | None = None) -> dict[str, Any]:
        if actor_id != self.owner_id:
            raise PermissionError("Only Owner can activate an experiment")
        with self._connection_scope(_connection) as db:
            experiment = self._experiment(db, experiment_id)
            if experiment["state"] != "APPROVED":
                raise CommercialEvidenceError("Experiment must be Owner-approved before activation")
            db.execute(
                "UPDATE commercial_experiments SET state='ACTIVE',updated_at=? WHERE experiment_id=?",
                (_now(), experiment_id),
            )
            self._event(db, experiment_id, actor_id, "EXPERIMENT_ACTIVATED", {})
            return self._experiment(db, experiment_id)

    def stop_experiment(self, *, actor_id: str, experiment_id: str, reason_ref: str,
                        _connection: sqlite3.Connection | None = None) -> dict[str, Any]:
        if actor_id != self.owner_id:
            raise PermissionError("Only Owner can stop an experiment")
        if not isinstance(reason_ref, str) or not reason_ref.strip():
            raise CommercialEvidenceError("Stop reason evidence is required")
        with self._connection_scope(_connection) as db:
            experiment = self._experiment(db, experiment_id)
            if experiment["state"] not in {"APPROVED", "ACTIVE"}:
                raise CommercialEvidenceError("Only approved or active experiments can be stopped")
            db.execute(
                "UPDATE commercial_experiments SET state='STOPPED',updated_at=? WHERE experiment_id=?",
                (_now(), experiment_id),
            )
            self._event(db, experiment_id, actor_id, "EXPERIMENT_STOPPED", {"reason_ref": reason_ref})
            return self._experiment(db, experiment_id)

    def register_buyer(
        self, *, actor_id: str, experiment_id: str, buyer_ref: str,
        consent_ref: str, currency: str | None = None,
        _connection: sqlite3.Connection | None = None,
    ) -> dict[str, Any]:
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise CommercialEvidenceError("Recorded-by identity is required")
        if (not isinstance(buyer_ref, str)
                or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{2,159}", buyer_ref)):
            raise CommercialEvidenceError("Use a pseudonymous buyer reference, not direct personal information")
        if not isinstance(consent_ref, str) or not consent_ref.strip() or len(consent_ref) > 500:
            raise CommercialEvidenceError("Consent/legitimate-basis evidence reference is required")
        with self._connection_scope(_connection) as db:
            experiment = self._experiment(db, experiment_id)
            if experiment["state"] != "ACTIVE":
                raise CommercialEvidenceError("Buyer records require an active approved experiment")
            curr = _currency(currency or experiment["currency"])
            if curr != experiment["currency"]:
                raise CommercialEvidenceError("Buyer currency must match the experiment currency")
            now = _now()
            try:
                db.execute(
                    """INSERT INTO commercial_buyers
                       (buyer_ref,experiment_id,consent_ref,pipeline_state,currency,created_at,updated_at,recorded_by)
                       VALUES (?,?,?,'LEAD',?,?,?,?)""",
                    (buyer_ref, experiment_id, consent_ref, curr, now, now, actor_id),
                )
            except sqlite3.IntegrityError as exc:
                raise CommercialEvidenceError("Buyer reference already exists or is invalid") from exc
            self._event(db, experiment_id, actor_id, "BUYER_REGISTERED",
                        {"buyer_ref": buyer_ref, "consent_ref": consent_ref})
            row = db.execute("SELECT * FROM commercial_buyers WHERE buyer_ref=?", (buyer_ref,)).fetchone()
            return dict(row)

    def transition_buyer(
        self, *, actor_id: str, buyer_ref: str, target: str, evidence_ref: str,
        _connection: sqlite3.Connection | None = None,
    ) -> dict[str, Any]:
        allowed = {
            "LEAD": {"QUALIFIED", "LOST"},
            "QUALIFIED": {"PROPOSAL", "LOST"},
            "PROPOSAL": {"SIGNED", "LOST"},
            "SIGNED": {"INVOICED", "LOST"},
            "INVOICED": {"COLLECTED", "LOST"},
            "COLLECTED": {"REFUNDED"},
            "REFUNDED": set(), "LOST": set(),
        }
        if not isinstance(evidence_ref, str) or not evidence_ref.strip() or len(evidence_ref) > 500:
            raise CommercialEvidenceError("Every pipeline transition requires evidence")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise CommercialEvidenceError("Actor identity is required")
        state = str(target).upper()
        with self._connection_scope(_connection) as db:
            row = db.execute("SELECT * FROM commercial_buyers WHERE buyer_ref=?", (buyer_ref,)).fetchone()
            if row is None:
                raise CommercialEvidenceError("Unknown buyer reference")
            if state not in allowed.get(row["pipeline_state"], set()):
                raise CommercialEvidenceError(f"Invalid pipeline transition: {row['pipeline_state']} -> {state}")
            if state in {"SIGNED", "INVOICED", "COLLECTED", "REFUNDED"} and actor_id != self.owner_id:
                raise PermissionError("Owner authorization is required for contractual or financial pipeline states")
            required_types = {
                "QUALIFIED": {"PUBLIC_DEMAND_SIGNAL", "BUYER_INTERVIEW", "WILLINGNESS_TO_PAY"},
                "PROPOSAL": {"WILLINGNESS_TO_PAY"},
                "SIGNED": {"SIGNED_CONTRACT"},
                "INVOICED": {"INVOICE_ISSUED"},
                "COLLECTED": {"PAYMENT_COLLECTED"},
                "REFUNDED": {"REFUND_ISSUED"},
            }
            if state in required_types:
                placeholders = ",".join("?" for _ in required_types[state])
                found = db.execute(
                    f"SELECT 1 FROM commercial_evidence WHERE buyer_ref=? AND source_ref=? AND evidence_type IN ({placeholders}) LIMIT 1",
                    (buyer_ref, evidence_ref, *sorted(required_types[state])),
                ).fetchone()
                if found is None:
                    raise CommercialEvidenceError(f"{state} requires a matching recorded evidence item")
            db.execute(
                "UPDATE commercial_buyers SET pipeline_state=?,updated_at=? WHERE buyer_ref=?",
                (state, _now(), buyer_ref),
            )
            self._event(db, row["experiment_id"], actor_id, "BUYER_PIPELINE_CHANGED",
                        {"buyer_ref": buyer_ref, "from": row["pipeline_state"], "to": state,
                         "evidence_ref": evidence_ref})
            updated = db.execute("SELECT * FROM commercial_buyers WHERE buyer_ref=?", (buyer_ref,)).fetchone()
            return dict(updated)

    def record_evidence(
        self, *, actor_id: str, experiment_id: str, evidence_type: str,
        source_ref: str, source_sha256: str, buyer_ref: str | None = None,
        consent_ref: str | None = None, amount_minor: int | None = None,
        currency: str | None = None,
        _connection: sqlite3.Connection | None = None,
    ) -> dict[str, Any]:
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise CommercialEvidenceError("Recorded-by identity is required")
        kind = str(evidence_type).upper()
        if kind not in self.EVIDENCE_TYPES:
            raise CommercialEvidenceError("Unknown commercial evidence type")
        if not isinstance(source_ref, str) or not source_ref.strip() or len(source_ref) > 1000:
            raise CommercialEvidenceError("Evidence source reference is required")
        if not isinstance(source_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", source_sha256):
            raise CommercialEvidenceError("Evidence must include a lowercase SHA-256 digest")
        if buyer_ref is not None and (not isinstance(buyer_ref, str) or not buyer_ref.strip()):
            raise CommercialEvidenceError("Invalid buyer reference")
        if kind in {"BUYER_INTERVIEW", "WILLINGNESS_TO_PAY"}:
            if not buyer_ref or not isinstance(consent_ref, str) or not consent_ref.strip():
                raise CommercialEvidenceError("Buyer interview/WTP evidence requires a pseudonymous buyer and consent reference")
        if kind in self.REVENUE_EVIDENCE_TYPES | self.COST_EVIDENCE_TYPES:
            if actor_id != self.owner_id:
                raise PermissionError("Owner must record contractual and financial evidence")
            if kind in self.REVENUE_EVIDENCE_TYPES and not buyer_ref:
                raise CommercialEvidenceError("Contractual/collection evidence must reference a pseudonymous buyer")
            if isinstance(amount_minor, bool) or not isinstance(amount_minor, int) or not 0 <= amount_minor <= self.MAX_MINOR_UNITS:
                raise CommercialEvidenceError("A non-negative integer amount_minor is required")
        elif amount_minor is not None and (isinstance(amount_minor, bool) or not isinstance(amount_minor, int) or not 0 <= amount_minor <= self.MAX_MINOR_UNITS):
            raise CommercialEvidenceError("amount_minor must be a non-negative integer")
        evidence_id = str(uuid.uuid4())
        now = _now()
        payload = {
            "experiment_id": experiment_id, "buyer_ref": buyer_ref, "evidence_type": kind,
            "source_ref": source_ref, "source_sha256": source_sha256, "consent_ref": consent_ref,
            "amount_minor": amount_minor, "currency": currency,
        }
        with self._connection_scope(_connection) as db:
            experiment = self._experiment(db, experiment_id)
            if experiment["state"] not in {"ACTIVE", "COMPLETED", "STOPPED"}:
                raise CommercialEvidenceError("Evidence can only be attached to an approved active or closed experiment")
            if buyer_ref:
                buyer = db.execute(
                    "SELECT experiment_id,currency FROM commercial_buyers WHERE buyer_ref=?",
                    (buyer_ref,),
                ).fetchone()
                if buyer is None or buyer["experiment_id"] != experiment_id:
                    raise CommercialEvidenceError("Buyer reference does not belong to this experiment")
            curr = _currency(currency or experiment["currency"]) if amount_minor is not None else None
            if curr and curr != experiment["currency"]:
                raise CommercialEvidenceError("Evidence currency must match experiment currency")
            payload["currency"] = curr
            payload_hash = _hash(_canonical(payload))
            try:
                db.execute(
                    """INSERT INTO commercial_evidence
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (evidence_id, experiment_id, buyer_ref, kind, source_ref, source_sha256,
                     consent_ref, amount_minor, curr, actor_id, now, payload_hash),
                )
            except sqlite3.IntegrityError as exc:
                raise CommercialEvidenceError("Duplicate evidence source/type or invalid evidence reference") from exc
            self._event(db, experiment_id, actor_id, "COMMERCIAL_EVIDENCE_RECORDED",
                        {"evidence_id": evidence_id, "evidence_type": kind,
                         "source_sha256": source_sha256, "buyer_ref": buyer_ref})
            return {
                "evidence_id": evidence_id, "experiment_id": experiment_id,
                "buyer_ref": buyer_ref, "evidence_type": kind, "source_ref": source_ref,
                "source_sha256": source_sha256, "amount_minor": amount_minor,
                "currency": curr, "created_at": now,
            }

    def record_evidence_review(
        self, *, evidence_id: str, reviewer_id: str, reviewer_runtime_version: str,
        review_state: str, confidence: float, rationale_ref: str,
        _connection: sqlite3.Connection | None = None,
    ) -> dict[str, Any]:
        allowed = {"SOURCE_REFERENCE_REVIEWED", "NEEDS_MORE_EVIDENCE", "REJECTED"}
        if not isinstance(evidence_id, str) or not evidence_id.strip():
            raise CommercialEvidenceError("Evidence identifier is required")
        if not isinstance(reviewer_id, str) or not reviewer_id.strip():
            raise CommercialEvidenceError("Reviewer identity is required")
        if not isinstance(reviewer_runtime_version, str) or not reviewer_runtime_version.strip():
            raise CommercialEvidenceError("Reviewer runtime version is required")
        if not isinstance(review_state, str) or review_state not in allowed:
            raise CommercialEvidenceError("Unsupported evidence review state")
        if (isinstance(confidence, bool) or not isinstance(confidence, (int, float))
                or not 0 <= confidence <= 1):
            raise CommercialEvidenceError("Review confidence must be between zero and one")
        if not isinstance(rationale_ref, str) or not rationale_ref.strip() or len(rationale_ref) > 512:
            raise CommercialEvidenceError("A bounded review rationale reference is required")
        now = _now()
        review_id = str(uuid.uuid4())
        with self._connection_scope(_connection) as db:
            evidence = db.execute(
                """SELECT experiment_id,evidence_type,recorded_by,buyer_ref,consent_ref
                   FROM commercial_evidence WHERE evidence_id=?""",
                (evidence_id,),
            ).fetchone()
            if evidence is None:
                raise CommercialEvidenceError("Unknown commercial evidence")
            if evidence["recorded_by"] == reviewer_id:
                raise PermissionError("Evidence authors cannot independently review their own evidence")
            if evidence["evidence_type"] in {"BUYER_INTERVIEW", "WILLINGNESS_TO_PAY"}:
                if not evidence["buyer_ref"] or not evidence["consent_ref"]:
                    raise CommercialEvidenceError("Buyer evidence lacks pseudonymous identity or consent provenance")
            try:
                db.execute(
                    """INSERT INTO commercial_evidence_reviews
                       VALUES(?,?,?,?,?,?,?,?)""",
                    (review_id, evidence_id, reviewer_id, reviewer_runtime_version,
                     review_state, float(confidence), rationale_ref.strip(), now),
                )
            except sqlite3.IntegrityError as exc:
                raise CommercialEvidenceError("Reviewer has already submitted an immutable review for this evidence") from exc
            self._event(db, evidence["experiment_id"], reviewer_id, "COMMERCIAL_EVIDENCE_REVIEWED",
                {"review_id": review_id, "evidence_id": evidence_id,
                 "review_state": review_state, "confidence": float(confidence),
                 "rationale_ref": rationale_ref.strip()})
        return {
            "review_id": review_id, "evidence_id": evidence_id,
            "reviewer_id": reviewer_id, "review_state": review_state,
            "confidence": float(confidence), "rationale_ref": rationale_ref.strip(),
            "created_at": now, "external_source_independently_verified": False,
        }

    def metrics(self, experiment_id: str, *,
                _connection: sqlite3.Connection | None = None) -> dict[str, Any]:
        """Aggregate counts and integer amounts without SQLite SUM overflow."""
        if _connection is not None and (
            not isinstance(_connection, sqlite3.Connection) or not _connection.in_transaction
        ):
            raise CommercialEvidenceError("Shared metrics reads require an active caller transaction")
        with (self._connection() if _connection is None else nullcontext(_connection)) as db:
            experiment = self._experiment(db, experiment_id)
            buyer_rows = db.execute(
                "SELECT pipeline_state,COUNT(*) AS n FROM commercial_buyers WHERE experiment_id=? GROUP BY pipeline_state",
                (experiment_id,),
            ).fetchall()
            evidence_rows = db.execute(
                """SELECT evidence_type,amount_minor FROM commercial_evidence
                   WHERE experiment_id=? ORDER BY evidence_type,evidence_id""",
                (experiment_id,),
            ).fetchall()
        buyers = {row["pipeline_state"]: row["n"] for row in buyer_rows}
        evidence: dict[str, dict[str, int]] = {}
        for row in evidence_rows:
            bucket = evidence.setdefault(row["evidence_type"], {"count": 0, "amount_minor": 0})
            bucket["count"] += 1
            if row["amount_minor"] is not None:
                amount = int(row["amount_minor"])
                if amount < 0 or amount > self.MAX_MINOR_UNITS:
                    raise CommercialEvidenceError("Stored evidence amount is outside the supported minor-unit range")
                if bucket["amount_minor"] > self.MAX_MINOR_UNITS - amount:
                    raise CommercialEvidenceError("Aggregated evidence amount exceeds signed 64-bit minor units")
                bucket["amount_minor"] += amount
        collected = evidence.get("PAYMENT_COLLECTED", {}).get("amount_minor", 0)
        refunds = evidence.get("REFUND_ISSUED", {}).get("amount_minor", 0)
        processing = evidence.get("PAYMENT_PROCESSING_FEE", {}).get("amount_minor", 0)
        infrastructure = evidence.get("INFRASTRUCTURE_COST", {}).get("amount_minor", 0)
        support = evidence.get("SUPPORT_COST", {}).get("amount_minor", 0)
        acquisition = evidence.get("ACQUISITION_COST", {}).get("amount_minor", 0)
        other_variable = evidence.get("OTHER_VARIABLE_COST", {}).get("amount_minor", 0)
        fixed = evidence.get("FIXED_COST", {}).get("amount_minor", 0)
        net_collected = collected - refunds
        direct_costs = processing + infrastructure + support + other_variable
        total_documented_costs = direct_costs + acquisition + fixed
        if total_documented_costs > self.MAX_MINOR_UNITS:
            raise CommercialEvidenceError("Total documented costs exceed signed 64-bit minor units")
        budget_ceiling = int(experiment["max_cost_minor"])
        budget_overrun = max(0, total_documented_costs - budget_ceiling)
        contribution_before_acquisition = net_collected - direct_costs
        contribution_after_acquisition = contribution_before_acquisition - acquisition
        return {
            "experiment_id": experiment_id, "state": experiment["state"],
            "currency": experiment["currency"], "max_cost_minor": budget_ceiling,
            "documented_total_costs_minor": total_documented_costs,
            "budget_overrun_minor": budget_overrun,
            "budget_status": "OVER_BUDGET_EVIDENCE_RECORDED" if budget_overrun else "WITHIN_APPROVED_CEILING",
            "revenue_integrity_status": "REFUNDS_EXCEED_COLLECTIONS" if refunds > collected else "RECORDED_EVIDENCE_CONSISTENT",
            "pipeline_counts": {state: buyers.get(state, 0) for state in sorted(self.PIPELINE_STATES)},
            "evidence": evidence,
            "revenue_collected_minor": collected,
            "refunds_minor": refunds,
            "net_collected_before_costs_minor": net_collected,
            "direct_variable_costs_minor": direct_costs,
            "contribution_before_acquisition_minor": contribution_before_acquisition,
            "acquisition_costs_minor": acquisition,
            "contribution_after_acquisition_minor": contribution_after_acquisition,
            "fixed_costs_minor": fixed,
            "contribution_after_fixed_costs_before_tax_minor": contribution_after_acquisition - fixed,
            "warning": "Evidence-backed records only; not an accounting ledger, bank reconciliation, tax calculation or proof of cash settlement. Tax/VAT, FX and statutory accounting are excluded.",
        }
