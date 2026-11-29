"""Evidence-gated token launch research and paper-market agent.

This module deliberately has no blockchain, wallet, exchange, payment, mint,
transfer, deployment, or external-publication integration.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone
from pathlib import Path


class TokenAgentError(ValueError):
    """Raised when a proposal, interest declaration, or paper intent is invalid."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _bounded(value: str, field: str, limit: int = 500) -> str:
    result = str(value).strip()
    if not result or len(result) > limit:
        raise TokenAgentError(f"{field} is required and must be <= {limit} characters")
    return result


def _positive_decimal(value: str, field: str, *, allow_zero: bool = False) -> Decimal:
    raw = _bounded(value, field, 80)
    try:
        number = Decimal(raw)
    except (InvalidOperation, ValueError) as exc:
        raise TokenAgentError(f"{field} must be a finite decimal string") from exc
    if (not number.is_finite() or abs(number.adjusted()) > 80
            or len(number.as_tuple().digits) > 80
            or (number < 0 if allow_zero else number <= 0)):
        qualifier = "non-negative" if allow_zero else "positive"
        raise TokenAgentError(f"{field} must be a bounded finite {qualifier} decimal")
    return number


def _sha(value: str) -> str:
    digest = str(value).lower().strip()
    if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise TokenAgentError("Evidence reference must be a lowercase SHA-256 digest")
    return digest


class TokenLaunchAgent:
    """Local token research registry, voluntary agent interest, and paper-only orders."""

    LAUNCH_GATES = (
        "TOKEN_CLASSIFICATION_AND_LEGAL_MEMO",
        "LEGAL_ISSUER_AND_ACCOUNTABILITY",
        "MICA_WHITEPAPER_AND_NOTIFICATION_AS_APPLICABLE",
        "TOKEN_CONTRACT_INDEPENDENT_AUDIT",
        "TOKENOMICS_AND_CONFLICTS_REVIEW",
        "TREASURY_AND_CUSTODY_CONTROLS",
        "TESTNET_AND_INVARIANT_TESTS",
        "OWNER_SIGNED_LAUNCH_MANDATE",
        "PUBLIC_DISCLOSURES_AND_MARKETING_REVIEW",
    )

    def __init__(self, database: str | Path):
        self.database = str(database)
        if self.database == ":memory:":
            raise ValueError("Use a file-backed database for durable audit records")
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self):
        db = sqlite3.connect(self.database, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=10000")
        return db

    def _initialize(self):
        with self._connect() as db:
            db.executescript("""BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS token_proposals (
                    proposal_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    purpose TEXT NOT NULL,
                    max_supply TEXT NOT NULL,
                    decimals INTEGER NOT NULL CHECK(decimals BETWEEN 0 AND 18),
                    status TEXT NOT NULL CHECK(status IN ('RESEARCH','DESIGN','BLOCKED','READY_FOR_OWNER_REVIEW')),
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS launch_evidence (
                    proposal_id TEXT NOT NULL REFERENCES token_proposals(proposal_id),
                    gate TEXT NOT NULL,
                    evidence_sha256 TEXT NOT NULL,
                    reviewer_id TEXT NOT NULL,
                    reviewed_at TEXT NOT NULL,
                    PRIMARY KEY(proposal_id, gate)
                );
                CREATE TABLE IF NOT EXISTS agent_interest (
                    proposal_id TEXT NOT NULL REFERENCES token_proposals(proposal_id),
                    agent_id TEXT NOT NULL,
                    interested INTEGER NOT NULL CHECK(interested IN (0,1)),
                    conflict_disclosure_sha256 TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY(proposal_id, agent_id)
                );
                CREATE TABLE IF NOT EXISTS paper_orders (
                    order_id TEXT PRIMARY KEY,
                    proposal_id TEXT NOT NULL REFERENCES token_proposals(proposal_id),
                    agent_id TEXT NOT NULL,
                    side TEXT NOT NULL CHECK(side IN ('BUY','SELL')),
                    quantity TEXT NOT NULL,
                    reference_price TEXT NOT NULL,
                    rationale_sha256 TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS token_agent_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    proposal_id TEXT NOT NULL REFERENCES token_proposals(proposal_id),
                    actor_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    payload_sha256 TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TRIGGER IF NOT EXISTS token_events_no_update
                BEFORE UPDATE ON token_agent_events BEGIN
                  SELECT RAISE(ABORT,'token agent events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS token_events_no_delete
                BEFORE DELETE ON token_agent_events BEGIN
                  SELECT RAISE(ABORT,'token agent events are append-only'); END;
                CREATE TRIGGER IF NOT EXISTS launch_evidence_no_update
                BEFORE UPDATE ON launch_evidence BEGIN
                  SELECT RAISE(ABORT,'launch evidence is immutable'); END;
                CREATE TRIGGER IF NOT EXISTS launch_evidence_no_delete
                BEFORE DELETE ON launch_evidence BEGIN
                  SELECT RAISE(ABORT,'launch evidence is immutable'); END;
                CREATE TRIGGER IF NOT EXISTS paper_orders_no_update
                BEFORE UPDATE ON paper_orders BEGIN
                  SELECT RAISE(ABORT,'paper orders are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS paper_orders_no_delete
                BEFORE DELETE ON paper_orders BEGIN
                  SELECT RAISE(ABORT,'paper orders are immutable'); END;
            """)

    def _event(self, db, proposal_id: str, actor_id: str, event: str, payload: str):
        db.execute(
            "INSERT INTO token_agent_events(proposal_id,actor_id,event_type,payload_sha256,created_at) "
            "VALUES (?,?,?,?,?)",
            (proposal_id, actor_id, event, payload, _now()),
        )

    def create_proposal(self, *, name: str, symbol: str, purpose: str,
                        max_supply: str, decimals: int = 18,
                        proposer_id: str = "wi:token-agent") -> str:
        name = _bounded(name, "name", 100)
        symbol = _bounded(symbol, "symbol", 20).upper()
        purpose = _bounded(purpose, "purpose", 1200)
        supply = _bounded(max_supply, "max_supply", 80)
        proposer = _bounded(proposer_id, "proposer_id", 160)
        if not symbol.replace("_", "").isalnum():
            raise TokenAgentError("Symbol must contain only letters, digits, or underscore")
        _positive_decimal(supply, "max_supply")
        if isinstance(decimals, bool) or not isinstance(decimals, int) or not 0 <= decimals <= 18:
            raise TokenAgentError("decimals must be an integer from 0 to 18")
        proposal_id = str(uuid.uuid4())
        payload = hashlib.sha256(
            f"{name}|{symbol}|{purpose}|{supply}|{decimals}".encode()
        ).hexdigest()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "INSERT INTO token_proposals VALUES (?,?,?,?,?,?,'RESEARCH',?)",
                (proposal_id, name, symbol, purpose, supply, decimals, _now()),
            )
            self._event(db, proposal_id, proposer, "PROPOSAL_CREATED", payload)
        return proposal_id

    def record_gate_evidence(self, proposal_id: str, *, gate: str,
                             evidence_sha256: str, reviewer_id: str) -> None:
        if gate not in self.LAUNCH_GATES:
            raise TokenAgentError("Unknown launch gate")
        digest = _sha(evidence_sha256)
        reviewer = _bounded(reviewer_id, "reviewer_id", 160)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            exists = db.execute(
                "SELECT 1 FROM token_proposals WHERE proposal_id=?", (proposal_id,)
            ).fetchone()
            if not exists:
                raise TokenAgentError("Unknown token proposal")
            db.execute(
                "INSERT INTO launch_evidence VALUES (?,?,?,?,?)",
                (proposal_id, gate, digest, reviewer, _now()),
            )
            self._event(db, proposal_id, reviewer, f"GATE_EVIDENCE:{gate}", digest)

    def launch_readiness(self, proposal_id: str) -> dict:
        with self._connect() as db:
            proposal = db.execute(
                "SELECT * FROM token_proposals WHERE proposal_id=?", (proposal_id,)
            ).fetchone()
            if proposal is None:
                raise TokenAgentError("Unknown token proposal")
            rows = db.execute(
                "SELECT gate,evidence_sha256,reviewer_id FROM launch_evidence WHERE proposal_id=?",
                (proposal_id,),
            ).fetchall()
        present = {row["gate"]: dict(row) for row in rows}
        missing = [gate for gate in self.LAUNCH_GATES if gate not in present]
        return {
            "proposal": dict(proposal),
            "status": "BLOCKED" if missing else "READY_FOR_OWNER_REVIEW",
            "missing_gates": missing,
            "evidence": present,
            "live_deployment_enabled": False,
        }

    def set_agent_interest(self, proposal_id: str, *, agent_id: str,
                           interested: bool, conflict_disclosure_sha256: str) -> None:
        agent = _bounded(agent_id, "agent_id", 160)
        if not isinstance(interested, bool):
            raise TokenAgentError("interested must be a boolean opt-in/opt-out")
        disclosure = _sha(conflict_disclosure_sha256)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute(
                "SELECT 1 FROM token_proposals WHERE proposal_id=?", (proposal_id,)
            ).fetchone():
                raise TokenAgentError("Unknown token proposal")
            db.execute(
                "INSERT INTO agent_interest VALUES (?,?,?,?,?) "
                "ON CONFLICT(proposal_id,agent_id) DO UPDATE SET "
                "interested=excluded.interested, "
                "conflict_disclosure_sha256=excluded.conflict_disclosure_sha256, "
                "updated_at=excluded.updated_at",
                (proposal_id, agent, int(interested), disclosure, _now()),
            )
            self._event(
                db, proposal_id, agent, "INTEREST_OPT_IN" if interested else "INTEREST_OPT_OUT",
                disclosure,
            )

    def submit_paper_order(self, proposal_id: str, *, agent_id: str, side: str,
                           quantity: str, reference_price: str,
                           rationale_sha256: str) -> str:
        agent = _bounded(agent_id, "agent_id", 160)
        direction = str(side).upper()
        if direction not in {"BUY", "SELL"}:
            raise TokenAgentError("Paper side must be BUY or SELL")
        qty = _bounded(quantity, "quantity", 80)
        price = _bounded(reference_price, "reference_price", 80)
        _positive_decimal(qty, "quantity")
        _positive_decimal(price, "reference_price", allow_zero=True)
        rationale = _sha(rationale_sha256)
        order_id = str(uuid.uuid4())
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            proposal = db.execute(
                "SELECT 1 FROM token_proposals WHERE proposal_id=?", (proposal_id,)
            ).fetchone()
            interest = db.execute(
                "SELECT interested FROM agent_interest WHERE proposal_id=? AND agent_id=?",
                (proposal_id, agent),
            ).fetchone()
            if not proposal:
                raise TokenAgentError("Unknown token proposal")
            if not interest or not interest["interested"]:
                raise TokenAgentError("Agent must explicitly opt in before paper trading")
            db.execute(
                "INSERT INTO paper_orders VALUES (?,?,?,?,?,?,?,?)",
                (order_id, proposal_id, agent, direction, qty, price, rationale, _now()),
            )
            self._event(db, proposal_id, agent, f"PAPER_{direction}", rationale)
        return order_id

    def summary(self, proposal_id: str) -> dict:
        readiness = self.launch_readiness(proposal_id)
        with self._connect() as db:
            interests = db.execute(
                "SELECT agent_id,interested,conflict_disclosure_sha256 FROM agent_interest "
                "WHERE proposal_id=? ORDER BY agent_id", (proposal_id,)
            ).fetchall()
            orders = db.execute(
                "SELECT order_id,agent_id,side,quantity,reference_price,rationale_sha256,created_at "
                "FROM paper_orders WHERE proposal_id=? ORDER BY created_at", (proposal_id,)
            ).fetchall()
        readiness["agent_interest"] = [dict(row) for row in interests]
        readiness["paper_orders"] = [dict(row) for row in orders]
        readiness["real_orders_enabled"] = False
        readiness["wallet_or_signer_connected"] = False
        return readiness
