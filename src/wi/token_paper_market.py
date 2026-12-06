"""Deterministic paper-only token market simulation; no exchange or wallet adapter."""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_DOWN, localcontext
from pathlib import Path
from typing import Any


class TokenPaperMarketError(ValueError):
    pass


def _d(value: Any,field: str,*,positive: bool=False)->Decimal:
    if not isinstance(value,str) or len(value)>80 or not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.[0-9]+)?",value):
        raise TokenPaperMarketError(f"{field} must be a non-negative decimal string")
    try: result=Decimal(value)
    except InvalidOperation as exc: raise TokenPaperMarketError(f"{field} is invalid") from exc
    if not result.is_finite() or abs(result.adjusted())>30:
        raise TokenPaperMarketError(f"{field} is outside supported magnitude")
    if positive and result<=0: raise TokenPaperMarketError(f"{field} must be positive")
    return result


def _sha(value: str,field: str)->str:
    if not isinstance(value,str) or not re.fullmatch(r"[0-9a-f]{64}",value):
        raise TokenPaperMarketError(f"{field} must be a lowercase SHA-256 digest")
    return value


class TokenPaperMarketEngine:
    """Owner-created fixed assumptions plus opt-in Agent paper intents."""

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.database, timeout=10)
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 10000")
        return db

    def __init__(self,database: str|Path,*,owner_sessions: Any,runtime_sessions: Any,owner_id: str="FGT"):
        if owner_sessions is None or runtime_sessions is None:
            raise ValueError("Owner and runtime session authorities are required")
        self.database=str(Path(database).resolve());self.owner_sessions=owner_sessions
        self.runtime_sessions=runtime_sessions;self.owner_id=owner_id
        for label,authority in (("OwnerSessionAuthority",owner_sessions),("RuntimeSessionAuthority",runtime_sessions)):
            authority_database=getattr(authority,"database",None)
            if authority_database is not None and Path(authority_database).resolve()!=Path(self.database).resolve():
                raise ValueError(f"Token paper market and {label} must share one canonical SQLite database")
        Path(self.database).parent.mkdir(parents=True,exist_ok=True)
        with self._connect() as db:
            db.executescript("""BEGIN IMMEDIATE;
            CREATE TABLE IF NOT EXISTS token_paper_markets(
                market_id TEXT PRIMARY KEY,proposal_id TEXT NOT NULL,scenario_id TEXT NOT NULL,
                reference_price TEXT NOT NULL,liquidity_capacity TEXT NOT NULL,
                fee_bps INTEGER NOT NULL,slippage_bps INTEGER NOT NULL,
                virtual_quote_budget TEXT NOT NULL,source_sha256 TEXT NOT NULL,
                observed_at TEXT NOT NULL,created_by TEXT NOT NULL,created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS token_paper_orders(
                order_id TEXT PRIMARY KEY,market_id TEXT NOT NULL REFERENCES token_paper_markets(market_id),
                proposal_id TEXT NOT NULL,agent_id TEXT NOT NULL,side TEXT NOT NULL CHECK(side IN ('BUY','SELL')),
                quantity TEXT NOT NULL,execution_price TEXT NOT NULL,gross_quote TEXT NOT NULL,
                fee_quote TEXT NOT NULL,net_quote TEXT NOT NULL,realized_pnl TEXT NOT NULL,
                rationale_sha256 TEXT NOT NULL,idempotency_key TEXT NOT NULL,payload_sha256 TEXT NOT NULL,
                created_at TEXT NOT NULL,UNIQUE(market_id,agent_id,idempotency_key));
            CREATE TRIGGER IF NOT EXISTS token_paper_markets_no_update
            BEFORE UPDATE ON token_paper_markets BEGIN SELECT RAISE(ABORT,'paper market snapshots are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS token_paper_markets_no_delete
            BEFORE DELETE ON token_paper_markets BEGIN SELECT RAISE(ABORT,'paper market snapshots are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS token_paper_orders_no_update
            BEFORE UPDATE ON token_paper_orders BEGIN SELECT RAISE(ABORT,'paper orders are immutable'); END;
            CREATE TRIGGER IF NOT EXISTS token_paper_orders_no_delete
            BEFORE DELETE ON token_paper_orders BEGIN SELECT RAISE(ABORT,'paper orders are immutable'); END;
            """)

    def _owner(self,token: str,*,_connection:sqlite3.Connection)->str:
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Owner authorization requires the active paper-market transaction")
        try: ident=self.owner_sessions.verify(token,_connection=_connection)
        except Exception as exc: raise PermissionError("Valid FGT Owner session required") from exc
        if getattr(ident,"owner_id",None)!=self.owner_id:
            raise PermissionError("Constitutional FGT Owner authorization required")
        return self.owner_id

    def _agent(self,token: str,*,_connection:sqlite3.Connection):
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Agent authorization requires the active paper-market transaction")
        try: return self.runtime_sessions.verify(token,_connection=_connection)
        except Exception as exc: raise PermissionError("Verified internal Agent session required") from exc

    def create_market(self,*,owner_session: str,proposal_id: str,scenario_id: str,
                      reference_price: str,liquidity_capacity: str,fee_bps: int,
                      slippage_bps: int,virtual_quote_budget: str,
                      source_sha256: str,observed_at: str)->dict[str,Any]:
        price=_d(reference_price,"reference_price",positive=True)
        capacity=_d(liquidity_capacity,"liquidity_capacity",positive=True)
        budget=_d(virtual_quote_budget,"virtual_quote_budget",positive=True)
        if isinstance(fee_bps,bool) or not isinstance(fee_bps,int) or not 0<=fee_bps<=1000:
            raise TokenPaperMarketError("fee_bps must be between 0 and 1000")
        if isinstance(slippage_bps,bool) or not isinstance(slippage_bps,int) or not 0<=slippage_bps<=1000:
            raise TokenPaperMarketError("slippage_bps must be between 0 and 1000")
        source=_sha(source_sha256,"source_sha256")
        try:
            observed=datetime.fromisoformat(observed_at)
            if observed.tzinfo is None: raise ValueError()
        except (TypeError,ValueError) as exc:
            raise TokenPaperMarketError("observed_at must be timezone-aware ISO-8601") from exc
        market_id="tpm-"+uuid.uuid4().hex
        now=datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            actor=self._owner(owner_session,_connection=db)
            proposal=db.execute("SELECT status FROM token_readiness_proposals WHERE proposal_id=?",(proposal_id,)).fetchone()
            if proposal is None: raise TokenPaperMarketError("Unknown token proposal")
            if proposal[0]=="NO_GO": raise TokenPaperMarketError("NO_GO proposal cannot create paper market snapshots")
            scenario=db.execute("SELECT proposal_id FROM tokenomics_scenarios WHERE scenario_id=?",(scenario_id,)).fetchone()
            if scenario is None or scenario[0]!=proposal_id:
                raise TokenPaperMarketError("Tokenomics scenario must belong to the same proposal")
            db.execute("INSERT INTO token_paper_markets VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (market_id,proposal_id,scenario_id,str(price),str(capacity),fee_bps,slippage_bps,
                 str(budget),source,observed.isoformat(),actor,now))
        return {"market_id":market_id,"proposal_id":proposal_id,"scenario_id":scenario_id,
            "status":"PAPER_ASSUMPTIONS_ONLY_NOT_MARKET_VERIFIED","quote_unit":"SIM_QUOTE",
            "reference_price":str(price),"virtual_quote_budget":str(budget),
            "exchange":"DISABLED","wallet":"DISABLED","live_orders":"DISABLED"}

    def _portfolio(self,db,market: sqlite3.Row,agent_id: str)->dict[str,Decimal]:
        cash=Decimal(market["virtual_quote_budget"]);tokens=Decimal(0);cost=Decimal(0);realized=Decimal(0)
        rows=db.execute("SELECT * FROM token_paper_orders WHERE market_id=? AND agent_id=? ORDER BY created_at,order_id",
            (market["market_id"],agent_id)).fetchall()
        with localcontext() as ctx:
            ctx.prec=80
            for row in rows:
                qty=Decimal(row["quantity"]);gross=Decimal(row["gross_quote"]);fee=Decimal(row["fee_quote"])
                net=Decimal(row["net_quote"]);pnl=Decimal(row["realized_pnl"])
                if row["side"]=="BUY":
                    cash-=gross+fee;tokens+=qty;cost+=gross+fee
                else:
                    avg=cost/tokens if tokens else Decimal(0)
                    removed=avg*qty
                    tokens-=qty;cost-=removed;cash+=net;realized+=pnl
        return {"virtual_quote":cash,"paper_tokens":tokens,"remaining_cost_basis":cost,"realized_paper_pnl":realized}

    def submit_order(self,*,agent_token: str,market_id: str,side: str,quantity: str,
                     rationale_sha256: str,idempotency_key: str)->dict[str,Any]:
        if side not in {"BUY","SELL"}: raise TokenPaperMarketError("side must be BUY or SELL")
        qty=_d(quantity,"quantity",positive=True)
        rationale=_sha(rationale_sha256,"rationale_sha256")
        key=_text(idempotency_key,"idempotency_key",128)
        now=datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as db:
            db.row_factory=sqlite3.Row;db.execute("BEGIN IMMEDIATE")
            _,principal=self._agent(agent_token,_connection=db)
            agent_id=getattr(principal,"agent_id",None)
            departments={str(x).casefold() for x in (getattr(principal,"departments",()) or ())}
            if not isinstance(agent_id,str) or not agent_id: raise PermissionError("Verified Agent identity unavailable")
            if "whetzy" in departments: raise PermissionError("Whetzy-domain agents are excluded from WI paper markets")
            market=db.execute("SELECT * FROM token_paper_markets WHERE market_id=?",(market_id,)).fetchone()
            if market is None: raise TokenPaperMarketError("Unknown paper market")
            # Participation must be currently opted in for PAPER_SIMULATION.
            opt=db.execute("""SELECT interested,scope FROM token_agent_interest_declarations
                WHERE proposal_id=? AND agent_id=? ORDER BY version DESC LIMIT 1""",
                (market["proposal_id"],agent_id)).fetchone()
            if not opt or not opt["interested"] or opt["scope"]!="PAPER_SIMULATION":
                raise PermissionError("Agent must explicitly opt in to PAPER_SIMULATION for this proposal")
            scenario=db.execute("SELECT outputs_json FROM tokenomics_scenarios WHERE scenario_id=?",
                (market["scenario_id"],)).fetchone()
            decimals=json.loads(scenario["outputs_json"])["decimals"]
            unit=Decimal(1).scaleb(-decimals)
            if qty.quantize(unit)!=qty: raise TokenPaperMarketError("quantity exceeds proposal token precision")
            # Resolve idempotency before capacity/budget checks: a replay must return
            # the original result and must never be treated as a second order.
            existing=db.execute("""SELECT order_id,payload_sha256 FROM token_paper_orders
                WHERE market_id=? AND agent_id=? AND idempotency_key=?""",
                (market_id,agent_id,key)).fetchone()
            payload={"market_id":market_id,"agent_id":agent_id,"side":side,"quantity":str(qty),
                "rationale_sha256":rationale,"idempotency_key":key}
            digest=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()
            if existing:
                if existing["payload_sha256"]!=digest: raise TokenPaperMarketError("Idempotency key reused with different paper order")
                return {"order_id":existing["order_id"],"status":"PAPER_FILLED_IDEMPOTENT_REPLAY","exchange":"DISABLED"}
            used_rows=db.execute("SELECT quantity FROM token_paper_orders WHERE market_id=?",(market_id,)).fetchall()
            used=sum((Decimal(row[0]) for row in used_rows),Decimal(0))
            if used+qty>Decimal(market["liquidity_capacity"]):
                raise TokenPaperMarketError("order exceeds remaining assumed paper liquidity capacity")
            state=self._portfolio(db,market,agent_id)
            price=Decimal(market["reference_price"]);slip=Decimal(market["slippage_bps"])/Decimal(10000)
            fee_rate=Decimal(market["fee_bps"])/Decimal(10000)
            execution=price*(Decimal(1)+slip if side=="BUY" else Decimal(1)-slip)
            gross=(qty*execution).quantize(Decimal("0.00000001"),rounding=ROUND_DOWN)
            fee=(gross*fee_rate).quantize(Decimal("0.00000001"),rounding=ROUND_DOWN)
            realized=Decimal(0)
            if side=="BUY":
                if state["virtual_quote"]<gross+fee: raise TokenPaperMarketError("Insufficient virtual paper quote budget")
                net=gross+fee
            else:
                if state["paper_tokens"]<qty: raise TokenPaperMarketError("Insufficient paper token position")
                average=state["remaining_cost_basis"]/state["paper_tokens"]
                removed=average*qty
                net=gross-fee
                realized=net-removed
            order_id="tpo-"+uuid.uuid4().hex
            db.execute("INSERT INTO token_paper_orders VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (order_id,market_id,market["proposal_id"],agent_id,side,str(qty),str(execution),
                 str(gross),str(fee),str(net),str(realized),rationale,key,digest,now))
        return {"order_id":order_id,"market_id":market_id,"side":side,"quantity":str(qty),
            "execution_price":str(execution),"gross_quote":str(gross),"fee_quote":str(fee),
            "net_quote":str(net),"realized_paper_pnl":str(realized),
            "status":"PAPER_FILLED_NOT_REAL","quote_unit":"SIM_QUOTE",
            "exchange":"DISABLED","wallet":"DISABLED","live_orders":"DISABLED"}

    def list_markets(self,*,owner_session: str,limit: int=50)->list[dict[str,Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:
            raise TokenPaperMarketError("limit must be between 1 and 200")
        with self._connect() as db:
            db.execute("BEGIN")
            self._owner(owner_session,_connection=db)
            db.row_factory=sqlite3.Row
            rows=db.execute("SELECT * FROM token_paper_markets ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()
            return [{"market_id":r["market_id"],"proposal_id":r["proposal_id"],"scenario_id":r["scenario_id"],
                "reference_price":r["reference_price"],"liquidity_capacity":r["liquidity_capacity"],
                "fee_bps":r["fee_bps"],"slippage_bps":r["slippage_bps"],
                "virtual_quote_budget":r["virtual_quote_budget"],"source_sha256":r["source_sha256"],
                "observed_at":r["observed_at"],"quote_unit":"SIM_QUOTE",
                "market_data_verification":"NOT_VERIFIED","exchange":"DISABLED","wallet":"DISABLED"} for r in rows]

    def portfolio(self,*,owner_session: str,market_id: str,limit: int=100)->dict[str,Any]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=300:
            raise TokenPaperMarketError("limit must be between 1 and 300")
        with self._connect() as db:
            db.execute("BEGIN")
            self._owner(owner_session,_connection=db)
            db.row_factory=sqlite3.Row
            market=db.execute("SELECT * FROM token_paper_markets WHERE market_id=?",(market_id,)).fetchone()
            if market is None: raise TokenPaperMarketError("Unknown paper market")
            rows=db.execute("SELECT DISTINCT agent_id FROM token_paper_orders WHERE market_id=? ORDER BY agent_id LIMIT ?",
                (market_id,limit)).fetchall()
            positions=[]
            for row in rows:
                state=self._portfolio(db,market,row["agent_id"])
                positions.append({"agent_id":row["agent_id"],"virtual_quote":str(state["virtual_quote"]),
                    "paper_tokens":str(state["paper_tokens"]),"remaining_cost_basis":str(state["remaining_cost_basis"]),
                    "realized_paper_pnl":str(state["realized_paper_pnl"]),"realized_status":"PAPER_ONLY_NOT_CASH"})
        return {"market_id":market_id,"positions":positions,"quote_unit":"SIM_QUOTE",
            "actual_cash":"NONE","actual_tokens":"NONE","valuation":"NOT_COMPUTED",
            "exchange":"DISABLED","wallet":"DISABLED","live_orders":"DISABLED"}


def _text(value: Any,field: str,limit: int)->str:
    if not isinstance(value,str) or not value.strip() or len(value.strip())>limit:
        raise TokenPaperMarketError(f"{field} is required and bounded")
    return value.strip()
