"""Evidence-based revenue summaries; no tax opinion, accounting posting or cash movement."""
from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import Any
class RevenueAssuranceError(ValueError): pass
class RevenueAssurance:
 def __init__(self,database:str|Path): self.database=str(database)
 def order_summary(self,*,order_id:str,cost_items:list[dict[str,Any]]|None=None)->dict[str,Any]:
  with sqlite3.connect(self.database) as db:
   row=db.execute("""SELECT o.currency,o.amount_minor,o.status,s.gross_minor,s.fee_minor,s.net_minor,s.evidence_ref
      FROM commercial_orders o LEFT JOIN commercial_settlements s ON s.order_id=o.order_id
      WHERE o.order_id=?""",(order_id,)).fetchone()
  if not row: raise RevenueAssuranceError("Unknown order")
  costs=cost_items or []; total=0; refs=[]
  for item in costs:
   if not isinstance(item,dict) or not isinstance(item.get("amount_minor"),int) or isinstance(item.get("amount_minor"),bool) or item["amount_minor"]<0:
    raise RevenueAssuranceError("Cost amounts must be non-negative integer minor units")
   if item.get("currency")!=row[0] or not isinstance(item.get("evidence_ref"),str) or not item["evidence_ref"].strip():
    raise RevenueAssuranceError("Every cost needs matching currency and evidence")
   total+=item["amount_minor"];refs.append(item["evidence_ref"])
  settled=row[5] is not None
  return {"order_id":order_id,"currency":row[0],"order_amount_minor":row[1],
    "order_status":row[2],"captured_or_settled_gross_minor":row[3],
    "provider_fee_minor":row[4],"reconciled_net_minor":row[5],
    "settlement_evidence_ref":row[6],"settlement_recorded":settled,\n    "reconciliation_status":("RECORDED_EVIDENCE_REFERENCE_NOT_INDEPENDENTLY_VERIFIED" if settled else "NO_SETTLEMENT_RECORD"),
    "documented_cost_minor":total,"provisional_contribution_before_tax_minor":(row[5]-total if settled else None),
    "cost_evidence_refs":refs,
    "limitations":["No bank statement reconciliation","No VAT/tax determination","No accounting journal posting","No cash-distribution calculation"]}
