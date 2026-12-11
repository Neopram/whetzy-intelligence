"""Owner-authenticated, non-dispatching JARVIS MissionContract preparation.

This service binds a structured proposal to an existing Founder Direct Line
message. It validates but never persists missions, starts workers, calls models,
or dispatches work. The canonical MissionPlanDispatcher remains the only task
dispatch authority.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from contextlib import closing
from typing import Any

from .agent_operating_system import build_mission_contract
from .ledger import canonical_json

_SHA256 = re.compile(r"^[a-f0-9]{64}$")
_MESSAGE_ID = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._:@/-]{0,127}$")
_PROPOSAL_FIELDS = {
    "title", "objective", "department", "compartment", "scope_in", "scope_out",
    "deliverables", "acceptance_tests", "data_classification", "risk_level",
    "autonomy_tier", "allowed_tools", "prohibited_actions", "resource_limits",
    "created_at", "deadline", "assumptions", "open_questions", "reserved_actions",
    "work_packages",
}
_REQUIRED_PROPOSAL_FIELDS = {
    "title", "objective", "department", "compartment", "scope_in", "scope_out",
    "deliverables", "acceptance_tests", "data_classification", "risk_level",
    "autonomy_tier", "allowed_tools", "prohibited_actions", "resource_limits",
    "created_at",
}


class JarvisMissionContractError(RuntimeError):
    """Founder request could not be safely bound to a mission proposal."""


class JarvisMissionContractService:
    def __init__(self, *, coordination: Any, executive_authority: Any, owner_id: str = "FGT"):
        if coordination is None or not callable(getattr(coordination, "_principal", None)):
            raise ValueError("Authenticated CoordinationFabric is required")
        if not isinstance(owner_id, str) or owner_id != "FGT":
            raise ValueError("JARVIS constitutional Owner must be FGT")
        if executive_authority is None or not callable(getattr(executive_authority, "authorize", None)):
            raise ValueError("Bounded ExecutiveAuthority is required")
        authority_owner = getattr(executive_authority, "owner_id", None)
        coordination_owner = getattr(coordination, "owner_id", None)
        authority_db = getattr(executive_authority, "database", None)
        coordination_db = getattr(coordination, "database", None)
        coordination_ledger = getattr(coordination, "ledger", None)
        if (authority_owner != owner_id or coordination_owner != owner_id
                or not authority_db or not coordination_db
                or not callable(getattr(coordination_ledger, "verify_chain_in_transaction", None))
                or not callable(getattr(coordination_ledger, "_require_same_database", None))):
            raise ValueError("Coordination, EventLedger and ExecutiveAuthority configuration is invalid")
        from pathlib import Path
        if Path(authority_db).resolve() != Path(coordination_db).resolve():
            raise ValueError("CoordinationFabric and ExecutiveAuthority must share one canonical database")
        self.coordination = coordination
        self.executive_authority = executive_authority
        self.owner_id = owner_id
        self.database = str(Path(coordination_db).resolve())

    def prepare(
        self, *, owner_token: str, founder_request_id: str, proposal: dict[str, Any]
    ) -> dict[str, Any]:
        if not isinstance(founder_request_id, str) or not _MESSAGE_ID.fullmatch(founder_request_id):
            raise ValueError("founder_request_id must be a bounded Founder Direct Line message ID")
        if not isinstance(proposal, dict) or set(proposal) - _PROPOSAL_FIELDS:
            raise ValueError("proposal must contain only structured MissionContract v1 fields")
        missing_fields=_REQUIRED_PROPOSAL_FIELDS-set(proposal)
        if missing_fields:
            raise ValueError("MissionContract proposal is missing required fields: "
                + ", ".join(sorted(missing_fields)))
        principal = self.coordination._principal(owner_token)
        if principal.get("role") != "OWNER" or principal.get("actor_id") != self.owner_id:
            raise PermissionError("Only authenticated constitutional Owner FGT may prepare a JARVIS MissionContract")

        with closing(sqlite3.connect(self.database, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")
            self.coordination.ledger._require_same_database(db)
            row = db.execute("""SELECT message_id,correlation_id,sender_id,recipient_id,message_type,
                priority,subject,body,evidence_json,payload_digest
                FROM coordination_messages WHERE message_id=?""", (founder_request_id,)).fetchone()
            event_rows = db.execute("""SELECT event_id,actor_id,actor_version,domain,correlation_id,payload_json
                FROM ledger_events WHERE aggregate_id=? AND event_type='coordination.message_sent'
                ORDER BY event_id""", (founder_request_id,)).fetchall()
            chain_valid, first_bad_event_id = self.coordination.ledger.verify_chain_in_transaction(db)
            if not chain_valid:
                raise JarvisMissionContractError(
                    "Append-only EventLedger chain failed integrity verification at event "
                    + str(first_bad_event_id))
            if row is None:
                raise KeyError(founder_request_id)
            if row["sender_id"] != self.owner_id:
                raise PermissionError("MissionContract source message must have been authored by Founder FGT")
            if row["recipient_id"] != "JARVIS":
                raise JarvisMissionContractError("Founder source message must be addressed to JARVIS")
            if not isinstance(row["body"], str) or not row["body"].strip():
                raise JarvisMissionContractError("Founder source message has no verifiable body")
            try:
                evidence_refs = json.loads(row["evidence_json"])
            except (TypeError, ValueError) as exc:
                raise JarvisMissionContractError("Founder source message evidence metadata is malformed") from exc
            if (not isinstance(evidence_refs, list) or len(evidence_refs) > 30
                    or any(not isinstance(item, str) or not item.strip() or len(item) > 500
                           for item in evidence_refs)):
                raise JarvisMissionContractError("Founder source evidence references are malformed")
            source_payload = {
                "correlation_id": row["correlation_id"], "sender_id": row["sender_id"],
                "recipient_id": row["recipient_id"], "message_type": row["message_type"],
                "priority": row["priority"], "subject": row["subject"], "body": row["body"],
                "evidence_refs": evidence_refs,
            }
            computed_digest = hashlib.sha256(canonical_json(source_payload).encode("utf-8")).hexdigest()
            stored_digest = row["payload_digest"]
            if (not isinstance(stored_digest, str) or not _SHA256.fullmatch(stored_digest)
                    or stored_digest != computed_digest):
                raise JarvisMissionContractError("Founder source message digest failed integrity verification")
            if (len(event_rows) != 1 or event_rows[0]["actor_id"] != self.owner_id
                    or event_rows[0]["domain"] != "coordination"
                    or event_rows[0]["correlation_id"] != row["correlation_id"]):
                raise JarvisMissionContractError(
                    "Founder source message does not match the append-only CoordinationFabric ledger")
            try:
                event_payload = json.loads(event_rows[0]["payload_json"])
            except (TypeError, ValueError) as exc:
                raise JarvisMissionContractError("Founder source ledger metadata is malformed") from exc
            if (not isinstance(event_payload, dict)
                    or event_payload.get("payload_digest") != computed_digest
                    or event_payload.get("recipient_id") != row["recipient_id"]
                    or event_payload.get("message_type") != row["message_type"]
                    or event_payload.get("priority") != row["priority"]
                    or event_payload.get("subject") != row["subject"]
                    or event_payload.get("evidence_count") != len(evidence_refs)):
                raise JarvisMissionContractError(
                    "Founder source message does not match the append-only CoordinationFabric ledger payload")

        try:
            proposal_digest = hashlib.sha256(canonical_json(proposal).encode("utf-8")).hexdigest()
        except (TypeError, ValueError) as exc:
            raise ValueError("MissionContract proposal must be canonical JSON-safe data") from exc
        mission_id = "jarvis-" + hashlib.sha256(
            (founder_request_id + ":" + proposal_digest).encode("utf-8")
        ).hexdigest()[:32]
        contract = build_mission_contract(
            mission_id=mission_id,
            founder_request_id=founder_request_id,
            founder_request_sha256=computed_digest,
            **proposal,
        )
        # The pure builder intentionally cannot authenticate a person or source message.
        # Only this Owner-session + CoordinationFabric + EventLedger service can set VERIFIED.
        contract["founder_request"]["source_verified"] = True
        contract["founder_request"]["source_verification"] = (
            "OWNER_SESSION_COORDINATION_ROW_AND_EVENTLEDGER_HASH_CHAIN"
        )
        contract.pop("contract_digest", None)
        contract["contract_digest"] = hashlib.sha256(
            canonical_json(contract).encode("utf-8")
        ).hexdigest()
        authority = self.executive_authority.authorize(
            owner_token=owner_token,
            action="DRAFT_PLAN",
            scope="PREPARE",
            target_id=mission_id,
            context={
                "founder_request_id": founder_request_id,
                "founder_request_sha256": computed_digest,
                "proposal_sha256": proposal_digest,
                "contract_digest": contract["contract_digest"],
                "contract_status": contract["status"],
                "dispatch_permitted": False,
            },
        )
        if not authority.get("allowed") or authority.get("execution_performed") or authority.get("authority_granted"):
            raise PermissionError("JARVIS MissionContract preparation is outside the current mandate")
        return {
            "status": "PROPOSAL_PREPARED",
            "contract": contract,
            "authority_check": authority,
            "dispatch_permitted": False,
            "mission_persisted": False,
        }
