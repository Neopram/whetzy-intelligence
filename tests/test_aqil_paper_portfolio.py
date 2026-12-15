from __future__ import annotations
from decimal import Decimal
import sqlite3,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from wi.institutional_market_data import InstitutionalMarketDataCatalog
from wi.aqil_paper_portfolio import AQILPaperPortfolio,AQILPaperPortfolioError

class Owner:
 def __init__(self,database):
  self.database=str(Path(database).resolve());self.revoked=False
 def verify(self,t,*,_connection=None):
  if t!="owner" or self.revoked:raise PermissionError()
  if _connection is None or not _connection.in_transaction:raise RuntimeError("transaction-bound verification required")
  return SimpleNamespace(owner_id="FGT")

class AQILPaperPortfolioTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.db=str(Path(self.temp.name)/"aqil.sqlite3")
  self.owner=Owner(self.db);self.market=InstitutionalMarketDataCatalog(self.db,owner_sessions=self.owner)
  self.instrument=self.market.register_instrument(owner_session="owner",asset_class="EQUITY",
   symbol="ABC",venue="XTEST",currency="EUR",identifier_type="SYMBOL",identifier_value="ABC")["instrument_id"]
  self.paper=AQILPaperPortfolio(self.db,owner_sessions=self.owner)
  self.portfolio=self.paper.create_portfolio(owner_session="owner",name="Paper Test",
   base_currency="EUR",initial_cash="1000")["portfolio_id"]
  self.snapshot=self.paper.record_market_snapshot(owner_session="owner",instrument_id=self.instrument,
   price="100",currency="EUR",as_of="2026-11-24T10:00:00Z",source_data_sha256="a"*64)["market_snapshot_id"]
 def tearDown(self):self.temp.cleanup()
 def _order(self,side,qty,key):
  return self.paper.simulate_order(owner_session="owner",portfolio_id=self.portfolio,
   instrument_id=self.instrument,side=side,quantity=qty,market_snapshot_id=self.snapshot,
   idempotency_key=key,fee_bps=10,spread_bps=20,slippage_bps=10,latency_ms=250)
 def test_decimal_fills_partial_sell_and_cash_replay(self):
  buy=self._order("BUY","5","buy-1")
  self.assertEqual(buy["status"],"FILLED")
  self.assertEqual(buy["fill_price"],"100.200")
  replay=self._order("BUY","5","buy-1")
  self.assertTrue(replay["idempotent_replay"])
  sell=self._order("SELL","10","sell-1")
  self.assertEqual(sell["status"],"PARTIALLY_FILLED")
  self.assertEqual(sell["filled_quantity"],"5")
  snap=self.paper.snapshot(owner_session="owner")
  self.assertEqual(Decimal(snap["positions"][0]["cash"]),Decimal("997.000"))
  self.assertEqual(snap["positions"][0]["positions"],[])
  self.assertEqual(snap["live_execution"],"DISABLED")
 def test_insufficient_cash_rejects_without_fill(self):
  small=self.paper.create_portfolio(owner_session="owner",name="Small",
   base_currency="EUR",initial_cash="1")["portfolio_id"]
  result=self.paper.simulate_order(owner_session="owner",portfolio_id=small,instrument_id=self.instrument,
   side="BUY",quantity="1",market_snapshot_id=self.snapshot,idempotency_key="too-big",
   fee_bps=10,spread_bps=0,slippage_bps=0,latency_ms=0)
  self.assertEqual(result["status"],"PARTIALLY_FILLED")
  self.assertGreater(Decimal(result["filled_quantity"]),Decimal("0"))
  self.assertLess(Decimal(result["filled_quantity"]),Decimal("1"))
  snapshot=self.paper.snapshot(owner_session="owner")
  self.assertGreaterEqual(Decimal(snapshot["positions"][0]["cash"]),Decimal("0"))
 def test_wrong_currency_is_rejected(self):
  usd=self.market.register_instrument(owner_session="owner",asset_class="EQUITY",symbol="USDTEST",
   venue="XTEST",currency="USD",identifier_type="SYMBOL",identifier_value="USDTEST")["instrument_id"]
  snapshot=self.paper.record_market_snapshot(owner_session="owner",instrument_id=usd,price="10",
   currency="USD",as_of="2026-11-24T10:00:00Z",source_data_sha256="b"*64)["market_snapshot_id"]
  with self.assertRaises(AQILPaperPortfolioError):
   self.paper.simulate_order(owner_session="owner",portfolio_id=self.portfolio,instrument_id=usd,
    side="BUY",quantity="1",market_snapshot_id=snapshot,idempotency_key="wrong-currency",
    fee_bps=0,spread_bps=0,slippage_bps=0,latency_ms=0)
 def test_idempotency_key_conflict_and_owner_auth(self):
  self._order("BUY","1","same")
  with self.assertRaises(AQILPaperPortfolioError):self._order("BUY","2","same")
  with self.assertRaises(PermissionError):self.paper.snapshot(owner_session="agent")
 def test_revoked_owner_cannot_mutate_or_read_portfolio(self):
  self.owner.revoked=True
  with self.assertRaises(PermissionError):
   self.paper.create_portfolio(owner_session="owner",name="Denied",base_currency="EUR",initial_cash="1")
  with self.assertRaises(PermissionError):
   self.paper.record_market_snapshot(owner_session="owner",instrument_id=self.instrument,price="10",
    currency="EUR",as_of="2026-11-24T10:00:00Z",source_data_sha256="c"*64)
  with self.assertRaises(PermissionError):
   self.paper.simulate_order(owner_session="owner",portfolio_id=self.portfolio,instrument_id=self.instrument,
    side="BUY",quantity="1",market_snapshot_id=self.snapshot,idempotency_key="revoked",
    fee_bps=0,spread_bps=0,slippage_bps=0,latency_ms=0)
  with self.assertRaises(PermissionError):
   self.paper.snapshot(owner_session="owner")

 def test_owner_authority_must_share_canonical_database(self):
  other=str(Path(self.temp.name)/"other.sqlite3")
  mismatched=Owner(other)
  service=AQILPaperPortfolio(self.db,owner_sessions=mismatched)
  with self.assertRaises(RuntimeError):
   service.create_portfolio(owner_session="owner",name="Missing authority schema",
    base_currency="EUR",initial_cash="1")

 def test_paper_records_are_immutable(self):
  self._order("BUY","1","immutable")
  with sqlite3.connect(self.db) as db:
   with self.assertRaises(sqlite3.IntegrityError):
    db.execute("DELETE FROM aqil_paper_fills")

if __name__=="__main__":unittest.main()
