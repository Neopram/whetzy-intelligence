"""Deterministic ledger-basis cash-flow scenarios from approved due-date evidence.

Forecasts are not actual cash, bank statements, revenue recognition or investment advice.
Scenario factors must be supplied by FGT and are never silently defaulted.
"""
from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import Any
from contextlib import closing


class CashFlowForecastError(ValueError): pass


class CashFlowForecastService:
    MAX_MINOR=(1<<63)-1
    def __init__(self,database: str|Path,*,owner_sessions:Any,accounting:Any,treasury_registry:Any,owner_id="FGT"):
        if owner_sessions is None or accounting is None or treasury_registry is None or owner_id!="FGT":
            raise ValueError("FGT Owner, accounting and treasury authorities are required")
        canonical_database=str(Path(database).resolve())
        for label,authority in (("OwnerSessionAuthority",owner_sessions),
                                ("accounting ledger",accounting),
                                ("TreasuryCompartmentRegistry",treasury_registry)):
            authority_database=getattr(authority,"database",None)
            if authority_database is None or Path(authority_database).resolve()!=Path(canonical_database).resolve():
                raise ValueError(f"CashFlowForecastService and {label} must share one canonical SQLite database")
        self.database=canonical_database;self.owner_sessions=owner_sessions;self.accounting=accounting
        self.treasury=treasury_registry;self.owner_id=owner_id
    def _owner(self,token,*,_connection:sqlite3.Connection):
        if not isinstance(_connection,sqlite3.Connection) or not _connection.in_transaction:
            raise PermissionError("Cash-flow Owner authorization requires the consuming read transaction")
        ident=self.owner_sessions.verify(token,_connection=_connection)
        if getattr(ident,"owner_id",None)!=self.owner_id: raise PermissionError("FGT Owner authorization required")
    @staticmethod
    def _bps(value,label):
        if isinstance(value,bool) or not isinstance(value,int) or not 0<=value<=20000:
            raise CashFlowForecastError(f"{label} must be integer basis points between 0 and 20000")
        return value

    @classmethod
    def _checked_minor_units(cls,value,label,*,allow_negative=False):
        lower=-cls.MAX_MINOR if allow_negative else 0
        if isinstance(value,bool) or not isinstance(value,int) or not lower<=value<=cls.MAX_MINOR:
            raise CashFlowForecastError(f"{label} exceeds the supported integer minor-unit range")
        return value

    @classmethod
    def _checked_minor_sum(cls,values,label,*,allow_negative=False):
        total=0
        for value in values:
            total+=cls._checked_minor_units(value,label,allow_negative=allow_negative)
            cls._checked_minor_units(total,label,allow_negative=True)
        return total
    def forecast(self,*,owner_session,currency,horizon_days,baseline_evidence_ref,
                 inflow_best_bps,inflow_base_bps,inflow_worst_bps,
                 outflow_best_bps,outflow_base_bps,outflow_worst_bps):
        if not isinstance(currency,str) or len(currency)!=3 or not currency.isascii() or not currency.isalpha():
            raise CashFlowForecastError("Currency must be a three-letter code")
        curr=currency.upper()
        if isinstance(horizon_days,bool) or not isinstance(horizon_days,int) or not 1<=horizon_days<=365:
            raise CashFlowForecastError("Forecast horizon must be 1..365 days")
        evidence=baseline_evidence_ref.strip() if isinstance(baseline_evidence_ref,str) else ""
        if not evidence or len(evidence)>256: raise CashFlowForecastError("Baseline evidence reference is required")
        ib=self._bps(inflow_best_bps,"Best inflow factor");im=self._bps(inflow_base_bps,"Base inflow factor");iw=self._bps(inflow_worst_bps,"Worst inflow factor")
        ob=self._bps(outflow_best_bps,"Best outflow factor");om=self._bps(outflow_base_bps,"Base outflow factor");ow=self._bps(outflow_worst_bps,"Worst outflow factor")
        if not ib>=im>=iw or ib>10000: raise CashFlowForecastError("Inflow factors must satisfy 10000 >= best >= base >= worst >= 0")
        if not 10000<=ob<=om<=ow<=20000: raise CashFlowForecastError("Outflow factors must satisfy 10000 <= best <= base <= worst <= 20000")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            db.row_factory=sqlite3.Row
            self._owner(owner_session,_connection=db)
            compartments=self.treasury.list_compartments(
                owner_session=owner_session,limit=200,_connection=db)
            cash_codes=[]
            for item in compartments:
                if item["status"]=="APPROVED_READ_ONLY_CLASSIFICATION" and item["compartment"] in {"OWNER_RESERVE","OPERATIONAL","RESEARCH"} and item["currency"]==curr:
                    cash_codes.extend(item["account_codes"])
            balances=self.accounting.trial_balance(currency=curr,_connection=db)
            balance_by_code={x["account_code"]:x for x in balances}
            opening_balances=[]
            for code in set(cash_codes):
                account=balance_by_code.get(code)
                if account is None or account["account_type"]!="ASSET" or not account["active"]:
                    raise CashFlowForecastError(
                        "Approved treasury classification references a missing, inactive or non-ASSET account")
                opening_balances.append(account["normal_balance_minor"])
            ledger_opening=self._checked_minor_sum(
                opening_balances,"Opening ledger balance",allow_negative=True)
            docs=db.execute("""SELECT document_id,document_type,counterparty_ref_hash,
                source_stated_gross_minor,due_date,source_document_sha256
                FROM accounting_documents
                WHERE entity_key='WI_OPERATING' AND currency=?
                  AND status='APPROVED_FOR_INTERNAL_BOOKKEEPING_NOT_POSTED'
                  AND document_type IN ('SUPPLIER_INVOICE','CUSTOMER_INVOICE_EVIDENCE')
                  AND due_date IS NOT NULL
                ORDER BY due_date,document_id""",(curr,)).fetchall()
            payments={}
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='accounting_document_payment_evidence'").fetchone():
                payments={row[0]:row[1] for row in db.execute("""SELECT d.document_id,COALESCE(SUM(p.amount_minor),0)
                    FROM accounting_documents d LEFT JOIN accounting_document_payment_evidence p ON p.document_id=d.document_id
                    WHERE d.currency=? GROUP BY d.document_id""",(curr,)).fetchall()}
        from datetime import date,timedelta,datetime,timezone
        today=datetime.now(timezone.utc).date();end=today+timedelta(days=horizon_days)
        inflows=[];outflows=[];payment_evidence_amounts=[];counterparty_totals={}
        overdue_count=0;overdue_amounts=[]
        for doc in docs:
            due=date.fromisoformat(doc["due_date"])
            if due>end: continue
            amount=self._checked_minor_units(doc["source_stated_gross_minor"],"Source document amount")
            if amount<=0: continue
            if due<today:
                overdue_count+=1;overdue_amounts.append(amount)
            direction="INFLOW" if doc["document_type"]=="CUSTOMER_INVOICE_EVIDENCE" else "OUTFLOW"
            target=inflows if direction=="INFLOW" else outflows
            target.append({"due_date":doc["due_date"],"amount_minor":amount,"document_id":doc["document_id"]})
            payment_evidence_amounts.append(payments.get(doc["document_id"],0))
            counterparty_totals[doc["counterparty_ref_hash"]]=counterparty_totals.get(doc["counterparty_ref_hash"],0)+amount
        total_in=self._checked_minor_sum((x["amount_minor"] for x in inflows),"Scheduled inflows")
        total_out=self._checked_minor_sum((x["amount_minor"] for x in outflows),"Scheduled outflows")
        overdue_minor=self._checked_minor_sum(overdue_amounts,"Overdue source amounts")
        payment_evidence_total=self._checked_minor_sum(
            payment_evidence_amounts,"Unverified payment evidence")
        def calc(in_bps,out_bps):
            projected_in=self._checked_minor_units((total_in*in_bps)//10000,"Projected inflows")
            projected_out=self._checked_minor_units((total_out*out_bps)//10000,"Projected outflows")
            net_movement=self._checked_minor_units(
                projected_in-projected_out,"Projected net movement",allow_negative=True)
            ending=(self._checked_minor_units(
                ledger_opening+net_movement,"Projected ending ledger balance",allow_negative=True)
                if cash_codes else None)
            return {"inflows_minor":projected_in,"outflows_minor":projected_out,
                "net_movement_minor":net_movement,"ending_ledger_balance_minor":ending}
        scenarios={"best":calc(ib,ob),"base":calc(im,om),"worst":calc(iw,ow)}
        concentration=max(counterparty_totals.values(),default=0)
        concentration_bps=(concentration*10000//(total_in+total_out)) if total_in+total_out else 0
        daily_outflow=(scenarios["worst"]["outflows_minor"]//horizon_days) if total_out else 0
        runway=(ledger_opening//daily_outflow) if cash_codes and daily_outflow>0 and ledger_opening>=0 else None
        return {"forecast_type":"DETERMINISTIC_LEDGER_BASIS_SCENARIOS",
            "entity_compartment":"WI_OPERATING_ONLY","currency":curr,"horizon_days":horizon_days,
            "as_of_date":today.isoformat(),"through_date":end.isoformat(),
            "baseline_evidence_ref":evidence,"opening_ledger_balance_minor":ledger_opening if cash_codes else None,
            "opening_balance_state":"BOOK_LEDGER_CLASSIFICATION_ONLY" if cash_codes else "NO_APPROVED_CASH_CLASSIFICATION",
            "scheduled_customer_invoice_evidence_minor":total_in,"scheduled_supplier_invoice_evidence_minor":total_out,
            "source_document_count":len(inflows)+len(outflows),"overdue_document_count":overdue_count,
            "overdue_source_stated_minor":overdue_minor,"unverified_payment_evidence_minor":payment_evidence_total,
            "scenarios":scenarios,"counterparty_concentration_top_share_bps":concentration_bps,
            "projected_runway_days":runway,
            "runway_state":"LEDGER_BASIS_ESTIMATE_NOT_ACTUAL" if runway is not None else "NOT_COMPUTED",
            "assumptions":{"inflow_best_bps":ib,"inflow_base_bps":im,"inflow_worst_bps":iw,
                "outflow_best_bps":ob,"outflow_base_bps":om,"outflow_worst_bps":ow},
            "actual_cash":"NOT_VERIFIED","bank_authenticity":"NOT_VERIFIED",
            "revenue_recognition":"NOT_ASSESSED","tax_vat":"UNASSESSED",
            "statutory_accounting":"NOT_CERTIFIED","profit":"NOT_COMPUTED",
            "payments":"DISABLED","transfers":"DISABLED","trading":"DISABLED",
            "limitations":["Due-date documents are evidence, not confirmed collections or obligations",
                "Payment evidence is not deducted because it is not bank verified",
                "Ledger balances are not actual bank cash","Scenario factors are Founder-supplied assumptions",
                "No revenue recognition, tax, profit, solvency or investment conclusion is made"]}
