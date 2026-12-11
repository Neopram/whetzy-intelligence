"""Deterministic Decimal-only tokenomics scenario modelling; no token or money ledger."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import uuid
from decimal import Decimal, InvalidOperation, ROUND_DOWN, localcontext
from datetime import datetime, timezone
from pathlib import Path
from .service_authorization import require_canonical_authority_database
from typing import Any


class TokenomicsScenarioError(ValueError):
    pass


CATEGORIES={"FOUNDER_HYPOTHESIS","AGENT_RESERVE_HYPOTHESIS","WI_TREASURY_HYPOTHESIS",
    "COMMUNITY_HYPOTHESIS","CONTRIBUTOR_POOL_HYPOTHESIS","LIQUIDITY_HYPOTHESIS","UNALLOCATED"}


def _decimal_string(value: Any, field: str, *, minimum: Decimal | None = None,
                    maximum: Decimal | None = None) -> Decimal:
    if not isinstance(value,str) or not value or len(value)>80:
        raise TokenomicsScenarioError(f"{field} must be a decimal string (never a float)")
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?",value):
        raise TokenomicsScenarioError(f"{field} is not a canonical decimal string")
    try:
        number=Decimal(value)
    except InvalidOperation as exc:
        raise TokenomicsScenarioError(f"{field} is invalid") from exc
    if not number.is_finite() or abs(number.adjusted())>30 or abs(number.as_tuple().exponent)>30:
        raise TokenomicsScenarioError(f"{field} is non-finite or outside supported magnitude")
    if minimum is not None and number<minimum:
        raise TokenomicsScenarioError(f"{field} is below its minimum")
    if maximum is not None and number>maximum:
        raise TokenomicsScenarioError(f"{field} exceeds its maximum")
    return number


class TokenomicsScenarioEngine:
    """Stores immutable, reproducible scenario outputs; creates no balances or entitlements."""

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 10000")
        return db

    def __init__(self,database: str | Path,*,owner_sessions: Any,owner_id: str="FGT"):
        if owner_sessions is None: raise ValueError("FGT Owner session authority is required")
        if owner_id != "FGT": raise ValueError("TokenomicsScenarioEngine requires the canonical FGT Owner identity")
        self.database=require_canonical_authority_database(database,OwnerSessionAuthority=owner_sessions);self.owner_sessions=owner_sessions;self.owner_id=owner_id
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with self._connect() as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.executescript("""BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS tokenomics_scenarios(
                scenario_id TEXT PRIMARY KEY,proposal_id TEXT NOT NULL,proposal_revision INTEGER NOT NULL,
                scenario_name TEXT NOT NULL,assumptions_json TEXT NOT NULL,assumptions_sha256 TEXT NOT NULL,
                outputs_json TEXT NOT NULL,created_by TEXT NOT NULL,created_at TEXT NOT NULL);
            CREATE TRIGGER IF NOT EXISTS tokenomics_scenarios_no_update
            BEFORE UPDATE ON tokenomics_scenarios BEGIN SELECT RAISE(ABORT,'tokenomics scenarios are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS tokenomics_scenarios_no_delete
            BEFORE DELETE ON tokenomics_scenarios BEGIN SELECT RAISE(ABORT,'tokenomics scenarios are immutable'); END;
            """)

    def _owner(self,token: str,*,_connection:sqlite3.Connection)->str:
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Owner authorization requires the active tokenomics transaction")
        try: identity=self.owner_sessions.verify(token,_connection=_connection)
        except Exception as exc: raise PermissionError("Valid FGT Owner session required") from exc
        if getattr(identity,"owner_id",None)!=self.owner_id:
            raise PermissionError("Constitutional FGT Owner authorization required")
        return self.owner_id

    def create_scenario(self,*,owner_session: str,proposal_id: str,scenario_name: str,
                        max_supply: str,decimals: int,allocation_percentages: dict[str,str],
                        vesting_schedule: dict[str,dict[str,Any]])->dict[str,Any]:
        if not isinstance(scenario_name,str) or not scenario_name.strip() or len(scenario_name)>120:
            raise TokenomicsScenarioError("scenario_name is required and bounded")
        if isinstance(decimals,bool) or not isinstance(decimals,int) or not 0<=decimals<=18:
            raise TokenomicsScenarioError("decimals must be an integer from 0 to 18")
        supply=_decimal_string(max_supply,"max_supply",minimum=Decimal("0.000000000000000001"))
        unit=Decimal(1).scaleb(-decimals)
        with localcontext() as ctx:
            ctx.prec=80
            if supply.quantize(unit)!=supply:
                raise TokenomicsScenarioError("max_supply exceeds the declared token decimal precision")
            if not isinstance(allocation_percentages,dict) or not 2<=len(allocation_percentages)<=len(CATEGORIES):
                raise TokenomicsScenarioError("allocation_percentages must be a bounded category map")
            if "UNALLOCATED" not in allocation_percentages:
                raise TokenomicsScenarioError("An explicit UNALLOCATED allocation bucket is mandatory")
            if set(allocation_percentages)-CATEGORIES:
                raise TokenomicsScenarioError("Unsupported allocation category")
            allocations={k:_decimal_string(v,f"allocation_percentages.{k}",minimum=Decimal("0"),maximum=Decimal("100"))
                for k,v in allocation_percentages.items()}
            if sum(allocations.values(),Decimal(0))!=Decimal("100"):
                raise TokenomicsScenarioError("Allocation percentages must sum exactly to 100")
            if not isinstance(vesting_schedule,dict) or set(vesting_schedule)!=set(allocations):
                raise TokenomicsScenarioError("Vesting schedule must cover exactly every allocation category")
            token_allocations={}
            vesting={}
            for category,percentage in allocations.items():
                amount=(supply*percentage/Decimal(100))
                if amount.quantize(unit)!=amount:
                    raise TokenomicsScenarioError(f"{category} allocation is not representable at declared token precision")
                token_allocations[category]=amount
                schedule=vesting_schedule[category]
                if not isinstance(schedule,dict) or set(schedule)!={"cliff_months","vesting_months","tge_unlock_percent"}:
                    raise TokenomicsScenarioError(f"{category} vesting schedule has missing or unknown fields")
                cliff=schedule["cliff_months"];months=schedule["vesting_months"]
                if isinstance(cliff,bool) or not isinstance(cliff,int) or not 0<=cliff<=1200:
                    raise TokenomicsScenarioError("cliff_months must be an integer from 0 to 1200")
                if isinstance(months,bool) or not isinstance(months,int) or not 0<=months<=1200:
                    raise TokenomicsScenarioError("vesting_months must be an integer from 0 to 1200")
                tge=_decimal_string(schedule["tge_unlock_percent"],f"{category}.tge_unlock_percent",
                    minimum=Decimal(0),maximum=Decimal(100))
                vesting[category]={"cliff_months":cliff,"vesting_months":months,"tge_unlock_percent":str(tge)}
            unlock=[]
            for month in (0,3,6,12,24,36,60):
                total=Decimal(0);by_category={}
                for category,amount in token_allocations.items():
                    schedule=vesting[category];cliff=schedule["cliff_months"];months=schedule["vesting_months"]
                    if month<cliff: released=Decimal(0)
                    else:
                        initial=amount*Decimal(schedule["tge_unlock_percent"])/Decimal(100)
                        if months==0: released=amount
                        else:
                            elapsed=min(month-cliff,months)
                            released=initial+(amount-initial)*Decimal(elapsed)/Decimal(months)
                    released=released.quantize(unit,rounding=ROUND_DOWN)
                    by_category[category]=format(released,f".{decimals}f");total+=released
                unlock.append({"month":month,"total_unlocked":format(total,f".{decimals}f"),
                    "unlocked_by_category":by_category,"remaining_locked":format(supply-total,f".{decimals}f")})
            ordered=sorted(allocations.values(),reverse=True)
            concentration={"largest_allocation_percent":str(ordered[0]),
                "top_two_allocation_percent":str(sum(ordered[:2],Decimal(0))),
                "allocation_count":len(allocations)}
            assumptions={"max_supply":max_supply,"decimals":decimals,
                "allocation_percentages":{k:str(v) for k,v in allocations.items()},
                "vesting_schedule":vesting}
            outputs={"max_supply":format(supply,f".{decimals}f"),"decimals":decimals,
                "token_allocations":{k:format(v,f".{decimals}f") for k,v in token_allocations.items()},
                "concentration":concentration,"unlock_schedule":unlock,
                "stress_cases":[
                    {"case":"NO_DEMAND","market_value":"NOT_COMPUTED","implication":"No demand; no liquidity or proceeds assumed"},
                    {"case":"ZERO_PRICE","market_value":"ZERO_ASSUMPTION_ONLY","implication":"No positive valuation or proceeds may be inferred"},
                    {"case":"NO_LIQUIDITY","market_value":"NOT_COMPUTED","implication":"No exit or tradability assumed"},
                    {"case":"MAXIMUM_UNLOCK","market_value":"NOT_COMPUTED","implication":"Concentration and sell-pressure risk require independent review"}],
                "market_price":"NOT_MODELLED","valuation":"NOT_COMPUTED","returns":"NOT_COMPUTED",
                "financial_entitlements_created":False,"wallets":"DISABLED","issuance":"DISABLED"}
        scenario_id="tks-"+uuid.uuid4().hex
        now=datetime.now(timezone.utc).isoformat(timespec="seconds")
        canonical=json.dumps(assumptions,sort_keys=True,separators=(",",":"))
        digest=hashlib.sha256(canonical.encode()).hexdigest()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor=self._owner(owner_session,_connection=db)
            proposal=db.execute("SELECT current_revision,status FROM token_readiness_proposals WHERE proposal_id=?",(proposal_id,)).fetchone()
            if proposal is None:
                raise TokenomicsScenarioError("Unknown token readiness proposal")
            if proposal[1]=="NO_GO":
                raise TokenomicsScenarioError("A NO_GO proposal cannot receive new tokenomics scenarios")
            revision=proposal[0]
            db.execute("INSERT INTO tokenomics_scenarios VALUES(?,?,?,?,?,?,?,?,?)",
                (scenario_id,proposal_id,revision,scenario_name.strip(),canonical,digest,
                 json.dumps(outputs,sort_keys=True),actor,now))
        return {"scenario_id":scenario_id,"proposal_id":proposal_id,"proposal_revision":revision,
            "assumptions_sha256":digest,"outputs":outputs,"status":"SIMULATION_ONLY_NOT_AWARD",
            "issuance":"DISABLED","wallets":"DISABLED"}

    def list_scenarios(self,*,owner_session: str,proposal_id: str | None=None,limit: int=50)->list[dict[str,Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:
            raise TokenomicsScenarioError("limit must be between 1 and 200")
        with self._connect() as db:
            db.execute("BEGIN")
            self._owner(owner_session,_connection=db)
            db.row_factory=sqlite3.Row
            if proposal_id is None:
                rows=db.execute("SELECT * FROM tokenomics_scenarios ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
            else:
                rows=db.execute("SELECT * FROM tokenomics_scenarios WHERE proposal_id=? ORDER BY created_at DESC LIMIT ?",(proposal_id,limit)).fetchall()
            return [{"scenario_id":r["scenario_id"],"proposal_id":r["proposal_id"],
                "proposal_revision":r["proposal_revision"],"scenario_name":r["scenario_name"],
                "assumptions_sha256":r["assumptions_sha256"],"outputs":json.loads(r["outputs_json"]),
                "status":"SIMULATION_ONLY_NOT_AWARD","issuance":"DISABLED"} for r in rows]
