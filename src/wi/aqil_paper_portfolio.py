"""W10.8 general-purpose Decimal paper portfolio; no external execution."""
from __future__ import annotations
import hashlib,json,re,sqlite3,uuid
from datetime import datetime,timezone
from decimal import Decimal,InvalidOperation,localcontext
from typing import Any
from pathlib import Path

class AQILPaperPortfolioError(ValueError):pass
_DEC=re.compile(r"(?:0|[1-9][0-9]{0,37})(?:\.[0-9]{1,18})?")
_SHA=re.compile(r"[0-9a-f]{64}")

def _decimal(value,field,positive=False):
 if not isinstance(value,str) or not _DEC.fullmatch(value):raise AQILPaperPortfolioError(field+" must be a non-negative Decimal string")
 try:d=Decimal(value)
 except InvalidOperation as e:raise AQILPaperPortfolioError(field+" is invalid") from e
 if not d.is_finite() or (positive and d<=0):raise AQILPaperPortfolioError(field+" must be finite and positive")
 return d
def _time(value):
 if not isinstance(value,str) or len(value)>64:raise AQILPaperPortfolioError("as_of must be timezone-aware ISO-8601")
 try:d=datetime.fromisoformat(value.replace("Z","+00:00"))
 except ValueError as e:raise AQILPaperPortfolioError("as_of must be timezone-aware ISO-8601") from e
 if d.tzinfo is None or d.utcoffset() is None:raise AQILPaperPortfolioError("as_of requires timezone offset")
 return d.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
def _fmt(d):return format(d,"f")

class AQILPaperPortfolio:
 OWNER_ID="FGT"
 def _connect(self) -> sqlite3.Connection:
     db = sqlite3.connect(self.database, timeout=10)
     db.execute("PRAGMA foreign_keys = ON")
     db.execute("PRAGMA busy_timeout = 10000")
     return db

 def __init__(self,database:str,*,owner_sessions:Any,owner_id="FGT"):
  if owner_sessions is None or owner_id!=self.OWNER_ID:raise ValueError("FGT Owner session authority is required")
  self.database=str(Path(database).resolve());self.owner_sessions=owner_sessions
  authority_database=getattr(owner_sessions,"database",None)
  if authority_database is not None and Path(authority_database).resolve()!=Path(self.database).resolve():
   raise ValueError("Paper portfolio and OwnerSessionAuthority must share one canonical database")
  with self._connect() as db:
   db.executescript("""BEGIN IMMEDIATE;
   CREATE TABLE IF NOT EXISTS aqil_paper_portfolios(
    portfolio_id TEXT PRIMARY KEY,name TEXT NOT NULL,base_currency TEXT NOT NULL,
    initial_cash TEXT NOT NULL,created_at TEXT NOT NULL,status TEXT NOT NULL CHECK(status='PAPER_ONLY'));
   CREATE TABLE IF NOT EXISTS aqil_paper_market_snapshots(
    snapshot_id TEXT PRIMARY KEY,instrument_id TEXT NOT NULL,price TEXT NOT NULL,currency TEXT NOT NULL,
    as_of TEXT NOT NULL,source_data_sha256 TEXT NOT NULL,status TEXT NOT NULL CHECK(status='UNVERIFIED_SIMULATION_INPUT'),
    created_at TEXT NOT NULL);
   CREATE TABLE IF NOT EXISTS aqil_paper_orders(
    order_id TEXT PRIMARY KEY,portfolio_id TEXT NOT NULL REFERENCES aqil_paper_portfolios(portfolio_id),
    instrument_id TEXT NOT NULL,side TEXT NOT NULL CHECK(side IN ('BUY','SELL')),
    requested_quantity TEXT NOT NULL,filled_quantity TEXT NOT NULL,fill_price TEXT,
    fee_amount TEXT NOT NULL,market_snapshot_id TEXT NOT NULL REFERENCES aqil_paper_market_snapshots(snapshot_id),
    idempotency_key TEXT NOT NULL,request_sha256 TEXT NOT NULL,assumptions_json TEXT NOT NULL,
    status TEXT NOT NULL,created_at TEXT NOT NULL,UNIQUE(portfolio_id,idempotency_key));
   CREATE TABLE IF NOT EXISTS aqil_paper_fills(
    fill_id TEXT PRIMARY KEY,order_id TEXT NOT NULL UNIQUE REFERENCES aqil_paper_orders(order_id),
    portfolio_id TEXT NOT NULL,instrument_id TEXT NOT NULL,side TEXT NOT NULL,
    quantity TEXT NOT NULL,price TEXT NOT NULL,notional TEXT NOT NULL,fee TEXT NOT NULL,
    cash_delta TEXT NOT NULL,created_at TEXT NOT NULL);
   CREATE TABLE IF NOT EXISTS aqil_paper_events(
    event_id TEXT PRIMARY KEY,actor_id TEXT NOT NULL CHECK(actor_id='FGT'),
    event_type TEXT NOT NULL,aggregate_id TEXT NOT NULL,payload_sha256 TEXT NOT NULL,occurred_at TEXT NOT NULL);
   """)
   for table in ("aqil_paper_portfolios","aqil_paper_market_snapshots","aqil_paper_orders","aqil_paper_fills","aqil_paper_events"):
    for action in ("UPDATE","DELETE"):
     name=f"{table}_no_{action.lower()}"
     db.execute(f"CREATE TRIGGER IF NOT EXISTS {name} BEFORE {action} ON {table} BEGIN SELECT RAISE(ABORT,'paper records are immutable'); END")
 def _owner(self,token,*,_connection):
  if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
   raise PermissionError("Owner authorization requires an active caller-owned paper-portfolio transaction")
  database_row=_connection.execute("PRAGMA database_list").fetchone()
  if database_row is None or Path(database_row[2]).resolve()!=Path(self.database).resolve():
   raise PermissionError("Owner authorization must use the canonical paper-portfolio database")
  identity=self.owner_sessions.verify(token,_connection=_connection)
  if getattr(identity,"owner_id",None)!=self.OWNER_ID:raise PermissionError("Constitutional FGT Owner authorization required")
 def _event(self,db,kind,aggregate,payload,now):
  digest=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
  db.execute("INSERT INTO aqil_paper_events VALUES(?,?,?,?,?,?)",(str(uuid.uuid4()),self.OWNER_ID,kind,aggregate,digest,now))
 def create_portfolio(self,*,owner_session,name,base_currency,initial_cash):
  if not isinstance(name,str) or not name.strip() or len(name.strip())>100:raise AQILPaperPortfolioError("name is required and bounded")
  if not isinstance(base_currency,str) or not re.fullmatch(r"[A-Za-z]{3}",base_currency):raise AQILPaperPortfolioError("base_currency must be a three-letter code")
  cash=_decimal(initial_cash,"initial_cash")
  pid="aqil-paper-"+uuid.uuid4().hex;now=datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
  with self._connect() as db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   db.execute("INSERT INTO aqil_paper_portfolios VALUES(?,?,?,?,?,'PAPER_ONLY')",(pid,name.strip(),base_currency.upper(),_fmt(cash),now))
   self._event(db,"PAPER_PORTFOLIO_CREATED",pid,{"base_currency":base_currency.upper(),"initial_cash":_fmt(cash)},now)
  return {"portfolio_id":pid,"status":"PAPER_ONLY","base_currency":base_currency.upper(),"initial_cash":_fmt(cash),"live_execution":"DISABLED"}
 def record_market_snapshot(self,*,owner_session,instrument_id,price,currency,as_of,source_data_sha256):
  amount=_decimal(price,"price",positive=True)
  if not isinstance(currency,str) or not re.fullmatch(r"[A-Za-z]{3}",currency):raise AQILPaperPortfolioError("currency must be a three-letter code")
  if not isinstance(source_data_sha256,str) or not _SHA.fullmatch(source_data_sha256):raise AQILPaperPortfolioError("source_data_sha256 must be lowercase SHA-256")
  timestamp=_time(as_of);sid="aqil-paper-market-"+uuid.uuid4().hex
  now=datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
  with self._connect() as db:
   db.execute("BEGIN IMMEDIATE")
   self._owner(owner_session,_connection=db)
   instrument=db.execute("SELECT currency FROM aqil_instruments WHERE instrument_id=?",(instrument_id,)).fetchone()
   if instrument is None:raise AQILPaperPortfolioError("Instrument must exist in the AQIL catalog")
   if instrument[0]!=currency.upper():raise AQILPaperPortfolioError("Market snapshot currency must match catalog instrument currency")
   db.execute("INSERT INTO aqil_paper_market_snapshots VALUES(?,?,?,?,?,?, 'UNVERIFIED_SIMULATION_INPUT',?)",
    (sid,instrument_id,_fmt(amount),currency.upper(),timestamp,source_data_sha256,now))
   self._event(db,"PAPER_MARKET_SNAPSHOT_RECORDED",sid,{"instrument_id":instrument_id,"price":_fmt(amount),"currency":currency.upper(),"source_data_sha256":source_data_sha256},now)
  return {"market_snapshot_id":sid,"status":"UNVERIFIED_SIMULATION_INPUT","market_data_verified":False}
 def simulate_order(self,*,owner_session,portfolio_id,instrument_id,side,quantity,market_snapshot_id,
  idempotency_key,fee_bps,spread_bps,slippage_bps,latency_ms):
  if side not in {"BUY","SELL"}:raise AQILPaperPortfolioError("side must be BUY or SELL")
  qty=_decimal(quantity,"quantity",positive=True)
  if not isinstance(idempotency_key,str) or not 1<=len(idempotency_key)<=128:raise AQILPaperPortfolioError("idempotency_key is required and bounded")
  for field,value in (("fee_bps",fee_bps),("spread_bps",spread_bps),("slippage_bps",slippage_bps)):
   if isinstance(value,bool) or not isinstance(value,int) or not 0<=value<=2000:raise AQILPaperPortfolioError(field+" must be an integer from 0 to 2000")
  if isinstance(latency_ms,bool) or not isinstance(latency_ms,int) or not 0<=latency_ms<=60000:raise AQILPaperPortfolioError("latency_ms must be between 0 and 60000")
  assumptions={"fee_bps":fee_bps,"spread_bps":spread_bps,"slippage_bps":slippage_bps,"latency_ms":latency_ms}
  request={"portfolio_id":portfolio_id,"instrument_id":instrument_id,"side":side,"quantity":_fmt(qty),
   "market_snapshot_id":market_snapshot_id,"assumptions":assumptions}
  request_sha=hashlib.sha256(json.dumps(request,sort_keys=True,separators=(",",":")).encode()).hexdigest()
  now=datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
  with localcontext() as ctx:
   ctx.prec=60
   with self._connect() as db:
    db.execute("BEGIN IMMEDIATE")
    self._owner(owner_session,_connection=db)
    prior=db.execute("SELECT order_id,request_sha256,status,filled_quantity,fill_price,fee_amount FROM aqil_paper_orders WHERE portfolio_id=? AND idempotency_key=?",
     (portfolio_id,idempotency_key)).fetchone()
    if prior:
     if prior[1]!=request_sha:raise AQILPaperPortfolioError("Idempotency key was reused with a different order request")
     return {"order_id":prior[0],"status":prior[2],"filled_quantity":prior[3],"fill_price":prior[4],"fee_amount":prior[5],"idempotent_replay":True}
    portfolio=db.execute("SELECT base_currency,initial_cash FROM aqil_paper_portfolios WHERE portfolio_id=?",(portfolio_id,)).fetchone()
    snap=db.execute("SELECT instrument_id,price,currency,status FROM aqil_paper_market_snapshots WHERE snapshot_id=?",(market_snapshot_id,)).fetchone()
    if portfolio is None or snap is None:raise AQILPaperPortfolioError("Paper portfolio and market snapshot must exist")
    if snap[0]!=instrument_id or snap[2]!=portfolio[0]:raise AQILPaperPortfolioError("Instrument or currency does not match the paper portfolio and snapshot")
    cash=Decimal(portfolio[1])
    position=Decimal(0)
    for row in db.execute("SELECT side,quantity,cash_delta FROM aqil_paper_fills WHERE portfolio_id=? AND instrument_id=?",(portfolio_id,instrument_id)).fetchall():
     position+=Decimal(row[1]) if row[0]=="BUY" else -Decimal(row[1])
    for (delta,) in db.execute("SELECT cash_delta FROM aqil_paper_fills WHERE portfolio_id=?",(portfolio_id,)).fetchall():cash+=Decimal(delta)
    base_price=Decimal(snap[1]);spread=Decimal(spread_bps)/Decimal(20000);slippage=Decimal(slippage_bps)/Decimal(10000)
    factor=Decimal(1)+spread+slippage if side=="BUY" else Decimal(1)-spread-slippage
    if factor<=0:raise AQILPaperPortfolioError("Execution cost assumptions produce a non-positive sell price")
    fill_price=base_price*factor;fee_rate=Decimal(fee_bps)/Decimal(10000)
    if side=="BUY":
     affordable=cash/(fill_price*(Decimal(1)+fee_rate)) if cash>0 else Decimal(0)
     filled=min(qty,affordable)
     status="FILLED" if filled==qty else ("PARTIALLY_FILLED" if filled>0 else "REJECTED_INSUFFICIENT_CASH")
    else:
     filled=min(qty,position)
     status="FILLED" if filled==qty else ("PARTIALLY_FILLED" if filled>0 else "REJECTED_INSUFFICIENT_POSITION")
    order_id="aqil-paper-order-"+uuid.uuid4().hex
    notional=filled*fill_price;fee=notional*fee_rate
    cash_delta=-(notional+fee) if side=="BUY" else notional-fee
    db.execute("INSERT INTO aqil_paper_orders VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
     (order_id,portfolio_id,instrument_id,side,_fmt(qty),_fmt(filled),_fmt(fill_price) if filled>0 else None,
      _fmt(fee),market_snapshot_id,idempotency_key,request_sha,json.dumps(assumptions,sort_keys=True),status,now))
    if filled>0:
     fill_id="aqil-paper-fill-"+uuid.uuid4().hex
     db.execute("INSERT INTO aqil_paper_fills VALUES(?,?,?,?,?,?,?,?,?,?,?)",
      (fill_id,order_id,portfolio_id,instrument_id,side,_fmt(filled),_fmt(fill_price),_fmt(notional),_fmt(fee),_fmt(cash_delta),now))
    self._event(db,"PAPER_ORDER_SIMULATED",order_id,{"status":status,"filled_quantity":_fmt(filled),"fill_price":_fmt(fill_price) if filled>0 else None,"fee":_fmt(fee)},now)
  return {"order_id":order_id,"status":status,"filled_quantity":_fmt(filled),
   "fill_price":_fmt(fill_price) if filled>0 else None,"fee_amount":_fmt(fee),
   "market_data_verified":False,"live_order_submitted":False,"idempotent_replay":False}
 def snapshot(self,*,owner_session,limit=100):
  if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:raise AQILPaperPortfolioError("limit must be between 1 and 200")
  with self._connect() as db:
   db.execute("BEGIN")
   self._owner(owner_session,_connection=db)
   db.row_factory=sqlite3.Row
   portfolios=[dict(x) for x in db.execute("SELECT portfolio_id,name,base_currency,initial_cash,created_at,status FROM aqil_paper_portfolios ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()]
   orders=[dict(x) for x in db.execute("SELECT order_id,portfolio_id,instrument_id,side,requested_quantity,filled_quantity,fill_price,fee_amount,status,created_at FROM aqil_paper_orders ORDER BY created_at DESC LIMIT ?",(limit,)).fetchall()]
   fill_rows={}
   for portfolio in portfolios:
    fill_rows[portfolio["portfolio_id"]]=db.execute(
     "SELECT instrument_id,side,quantity,cash_delta FROM aqil_paper_fills WHERE portfolio_id=? ORDER BY created_at,fill_id",
     (portfolio["portfolio_id"],)).fetchall()
  positions=[]
  with localcontext() as ctx:
   ctx.prec=60
   for p in portfolios:
    cash=Decimal(p["initial_cash"]);holdings={}
    for instrument,side,quantity,cash_delta in fill_rows[p["portfolio_id"]]:
     holdings[instrument]=holdings.get(instrument,Decimal(0))+(Decimal(quantity) if side=="BUY" else -Decimal(quantity))
     cash+=Decimal(cash_delta)
    positions.append({"portfolio_id":p["portfolio_id"],"cash":_fmt(cash),"currency":p["base_currency"],
     "positions":[{"instrument_id":k,"quantity":_fmt(v)} for k,v in sorted(holdings.items()) if v!=0]})
  return {"compartment":"WI_INSTITUTIONAL_RESEARCH","read_only":True,"portfolios":portfolios,
   "positions":positions,"orders":orders,"paper_only":True,"live_execution":"DISABLED",
   "wallets":"DISABLED","custody":"DISABLED","fx_conversion":"NOT_PERFORMED"}
