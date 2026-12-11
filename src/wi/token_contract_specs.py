"""Chain-neutral, design-only token contract specification registry."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from contextlib import closing
import uuid
from datetime import datetime, timezone
from pathlib import Path
from .service_authorization import require_canonical_authority_database
from typing import Any


class TokenContractSpecError(ValueError):
    pass


THREATS={"ADMIN_KEY_COMPROMISE","UPGRADE_ABUSE","REENTRANCY","ARITHMETIC_PRECISION",
    "ORACLE_MANIPULATION","BRIDGE_RISK","GOVERNANCE_CAPTURE","MEV","PHISHING",
    "SANCTIONS_EXPOSURE","IRREVERSIBLE_ACTION","ACCESS_CONTROL_FAILURE"}
INVARIANTS={"MAX_SUPPLY_ENFORCED","NO_UNAUTHORIZED_MINT","NO_UNAUTHORIZED_BURN",
    "VESTING_CANNOT_BE_BYPASSED","PAUSE_AUTHORIZATION_SCOPED","UPGRADE_AUTHORIZATION_SCOPED",
    "NO_CROSS_DOMAIN_ASSET_FLOW","DECIMAL_PRECISION_BOUNDED","EVENTS_AUDITABLE",
    "RECOVERY_PATH_DOCUMENTED"}


def _bounded(value: Any,field: str,limit: int)->str:
    if not isinstance(value,str) or not value.strip() or len(value.strip())>limit:
        raise TokenContractSpecError(f"{field} is required and bounded")
    return value.strip()


def _sha(value: str,field: str)->str:
    result=_bounded(value,field,64)
    if not re.fullmatch(r"[0-9a-f]{64}",result):
        raise TokenContractSpecError(f"{field} must be a lowercase SHA-256 digest")
    return result


def _items(value: Any,field: str,allowed: set[str],minimum: int=1)->list[str]:
    if not isinstance(value,list) or not minimum<=len(value)<=len(allowed):
        raise TokenContractSpecError(f"{field} must be a bounded list")
    if any(not isinstance(x,str) or x not in allowed for x in value) or len(set(value))!=len(value):
        raise TokenContractSpecError(f"{field} contains unsupported or duplicate entries")
    return sorted(value)


class TokenContractSpecRegistry:
    """Persists specifications only; no compiler, signer, RPC, chain or deployer exists."""

    CHAINS={"CHAIN_AGNOSTIC","EVM_COMPATIBLE","SOLANA","COSMOS","OTHER"}
    STANDARDS={"UNDECIDED","ERC20_CANDIDATE","ERC721_CANDIDATE","ERC1155_CANDIDATE","SPL_CANDIDATE","OTHER"}

    def __init__(self,database: str|Path,*,owner_sessions: Any,owner_id: str="FGT"):
        if owner_sessions is None: raise ValueError("FGT Owner session authority is required")
        if owner_id != "FGT": raise ValueError("TokenContractSpecRegistry requires the canonical FGT Owner identity")
        self.database=require_canonical_authority_database(database,OwnerSessionAuthority=owner_sessions);self.owner_sessions=owner_sessions;self.owner_id=owner_id
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.database)) as db, db:
            db.executescript("""BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS token_contract_specs(
                spec_id TEXT PRIMARY KEY,proposal_id TEXT NOT NULL,spec_version INTEGER NOT NULL,
                chain_family TEXT NOT NULL,token_standard TEXT NOT NULL,upgradeability_model TEXT NOT NULL,
                privileged_roles_json TEXT NOT NULL,supply_cap_rule TEXT NOT NULL,vesting_rule TEXT NOT NULL,
                emergency_controls TEXT NOT NULL,recovery_model TEXT NOT NULL,threats_json TEXT NOT NULL,
                invariants_json TEXT NOT NULL,source_spec_sha256 TEXT NOT NULL,
                invariant_test_plan_sha256 TEXT NOT NULL,payload_sha256 TEXT NOT NULL,
                recorded_by TEXT NOT NULL,created_at TEXT NOT NULL,
                UNIQUE(proposal_id,spec_version));
            CREATE TRIGGER IF NOT EXISTS token_contract_specs_no_update
            BEFORE UPDATE ON token_contract_specs BEGIN SELECT RAISE(ABORT,'contract specifications are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS token_contract_specs_no_delete
            BEFORE DELETE ON token_contract_specs BEGIN SELECT RAISE(ABORT,'contract specifications are immutable'); END;
            """)
    def _owner(self,token: str,*,_connection:sqlite3.Connection)->str:
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Owner authorization requires the active contract-spec transaction")
        try: identity=self.owner_sessions.verify(token,_connection=_connection)
        except Exception as exc: raise PermissionError("Valid FGT Owner session required") from exc
        if getattr(identity,"owner_id",None)!=self.owner_id:
            raise PermissionError("Constitutional FGT Owner authorization required")
        return self.owner_id

    def record_spec(self,*,owner_session: str,proposal_id: str,spec_version: int,
                    chain_family: str,token_standard: str,upgradeability_model: str,
                    privileged_roles: list[str],supply_cap_rule: str,vesting_rule: str,
                    emergency_controls: str,recovery_model: str,threats: list[str],
                    invariants: list[str],source_spec_sha256: str,
                    invariant_test_plan_sha256: str)->dict[str,Any]:
        if isinstance(spec_version,bool) or not isinstance(spec_version,int) or not 1<=spec_version<=10000:
            raise TokenContractSpecError("spec_version must be a positive bounded integer")
        if chain_family not in self.CHAINS or token_standard not in self.STANDARDS:
            raise TokenContractSpecError("Unsupported chain or token standard hypothesis")
        upgrade=_bounded(upgradeability_model,"upgradeability_model",800)
        roles=privileged_roles
        if not isinstance(roles,list) or not 1<=len(roles)<=20 or any(not isinstance(x,str) or not x.strip() or len(x)>120 for x in roles):
            raise TokenContractSpecError("privileged_roles must be a bounded non-empty list")
        roles=[x.strip() for x in roles]
        if len(set(roles))!=len(roles): raise TokenContractSpecError("privileged_roles must be unique")
        cap=_bounded(supply_cap_rule,"supply_cap_rule",1000)
        vesting=_bounded(vesting_rule,"vesting_rule",1000)
        emergency=_bounded(emergency_controls,"emergency_controls",1000)
        recovery=_bounded(recovery_model,"recovery_model",1000)
        threat_items=_items(threats,"threats",THREATS,minimum=5)
        invariant_items=_items(invariants,"invariants",INVARIANTS,minimum=5)
        source=_sha(source_spec_sha256,"source_spec_sha256")
        test_plan=_sha(invariant_test_plan_sha256,"invariant_test_plan_sha256")
        spec_id="tcs-"+uuid.uuid4().hex
        now=datetime.now(timezone.utc).isoformat(timespec="seconds")
        payload={"proposal_id":proposal_id,"spec_version":spec_version,"chain_family":chain_family,
            "token_standard":token_standard,"upgradeability_model":upgrade,"privileged_roles":roles,
            "supply_cap_rule":cap,"vesting_rule":vesting,"emergency_controls":emergency,
            "recovery_model":recovery,"threats":threat_items,"invariants":invariant_items,
            "source_spec_sha256":source,"invariant_test_plan_sha256":test_plan}
        canonical=json.dumps(payload,sort_keys=True,separators=(",",":"))
        digest=hashlib.sha256(canonical.encode()).hexdigest()
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            actor=self._owner(owner_session,_connection=db)
            proposal=db.execute("SELECT status FROM token_readiness_proposals WHERE proposal_id=?",(proposal_id,)).fetchone()
            if proposal is None: raise TokenContractSpecError("Unknown token proposal")
            if proposal[0]=="NO_GO": raise TokenContractSpecError("A NO_GO proposal cannot receive a contract specification")
            previous=db.execute("SELECT MAX(spec_version) FROM token_contract_specs WHERE proposal_id=?",(proposal_id,)).fetchone()[0]
            if previous is not None and spec_version<=previous:
                raise TokenContractSpecError("spec_version must increase monotonically")
            db.execute("INSERT INTO token_contract_specs VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (spec_id,proposal_id,spec_version,chain_family,token_standard,upgrade,json.dumps(roles),
                 cap,vesting,emergency,recovery,json.dumps(threat_items),json.dumps(invariant_items),
                 source,test_plan,digest,actor,now))
        return {"spec_id":spec_id,"proposal_id":proposal_id,"spec_version":spec_version,
            "payload_sha256":digest,"compilation":"NOT_COMPILED","deployment":"DISABLED",
            "signing":"DISABLED","wallets":"DISABLED","security_review":"NOT_REVIEWED"}

    def list_specs(self,*,owner_session: str,proposal_id: str|None=None,limit: int=50)->list[dict[str,Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:
            raise TokenContractSpecError("limit must be between 1 and 200")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_session,_connection=db)
            db.row_factory=sqlite3.Row
            if proposal_id is None:
                rows=db.execute("SELECT * FROM token_contract_specs ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
            else:
                rows=db.execute("SELECT * FROM token_contract_specs WHERE proposal_id=? ORDER BY spec_version DESC LIMIT ?",(proposal_id,limit)).fetchall()
            return [{"spec_id":r["spec_id"],"proposal_id":r["proposal_id"],"spec_version":r["spec_version"],
                "chain_family":r["chain_family"],"token_standard":r["token_standard"],
                "upgradeability_model":r["upgradeability_model"],"privileged_roles":json.loads(r["privileged_roles_json"]),
                "supply_cap_rule":r["supply_cap_rule"],"vesting_rule":r["vesting_rule"],
                "emergency_controls":r["emergency_controls"],"recovery_model":r["recovery_model"],
                "threats":json.loads(r["threats_json"]),"invariants":json.loads(r["invariants_json"]),
                "source_spec_sha256":r["source_spec_sha256"],"invariant_test_plan_sha256":r["invariant_test_plan_sha256"],
                "payload_sha256":r["payload_sha256"],"compilation":"NOT_COMPILED",
                "deployment":"DISABLED","signing":"DISABLED","security_review":"NOT_REVIEWED"} for r in rows]
