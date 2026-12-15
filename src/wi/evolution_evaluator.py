"""Fail-closed deterministic evolution evaluation boundary.

No candidate code is executed unless a trusted OS/WASM sandbox adapter is injected
and supplies a verifiable isolation attestation. The default host has no adapter.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

from .ledger import EventLedger, canonical_json, utc_now


class EvaluationDenied(PermissionError):
    pass


class EvaluationSandboxUnavailable(RuntimeError):
    pass


class EvolutionEvaluator:
    ALLOWED_ISOLATION_PROVIDERS={"windows_appcontainer","linux_namespaces_seccomp","wasmtime"}
    DEFAULT_LIMITS={"network_access":False,"filesystem_scope":"temporary_scratch",
        "process_limit":1,"memory_limit_mb":512,"cpu_seconds":10,"wall_seconds":30}
    SUITES={"skill-procedure-v1":{"deterministic":True,"required_checks":[
        "schema","evidence_refs","risk_class","no_authority_mutation","lineage"]}}

    def __init__(self,database:str|Path,*,candidate_registry:Any,
                 owner_sessions:Any,ledger:EventLedger,sandbox_adapter:Any=None):
        self.database=str(database)
        self.candidate_registry=candidate_registry
        self.owner_sessions=owner_sessions
        self.ledger=ledger
        self.sandbox_adapter=sandbox_adapter
        if Path(self.database).resolve()!=Path(ledger.database).resolve():
            raise ValueError("Evolution evaluator and EventLedger must share one database")
        if owner_sessions is None or not callable(getattr(owner_sessions,"verify",None)):
            raise ValueError("Trusted OwnerSessionAuthority is required")
        if Path(owner_sessions.database).resolve() != Path(self.database).resolve():
            raise ValueError("OwnerSessionAuthority and EvolutionEvaluator must share one canonical database")
        if getattr(owner_sessions,"owner_id",None) != "FGT":
            raise ValueError("Evolution evaluator requires the canonical FGT Owner authority")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS evolution_evaluations(
                evaluation_id TEXT PRIMARY KEY,candidate_id TEXT NOT NULL,suite_id TEXT NOT NULL,
                state TEXT NOT NULL,result_digest TEXT NOT NULL,attestation_digest TEXT,
                isolation_provider TEXT,tests_run INTEGER NOT NULL,tests_failed INTEGER NOT NULL,
                created_at TEXT NOT NULL)""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS evolution_evaluations_no_update
                BEFORE UPDATE ON evolution_evaluations
                BEGIN SELECT RAISE(ABORT,'evolution evaluations are append-only'); END""")
            db.execute("""CREATE TRIGGER IF NOT EXISTS evolution_evaluations_no_delete
                BEFORE DELETE ON evolution_evaluations
                BEGIN SELECT RAISE(ABORT,'evolution evaluations are append-only'); END""")

    def _owner(self,token:str,*,_connection:sqlite3.Connection|None=None):
        try:identity=self.owner_sessions.verify(token,_connection=_connection)
        except Exception as exc:raise EvaluationDenied("Authenticated FGT Owner session required") from exc
        if identity.owner_id!="FGT":raise EvaluationDenied("Only FGT may request candidate evaluation")
        return identity

    def _attestation_valid(self,attestation:Any)->bool:
        if not isinstance(attestation,dict):return False
        return (attestation.get("network_access") is False
            and attestation.get("filesystem_scope")=="temporary_scratch"
            and isinstance(attestation.get("process_limit"),int)
            and not isinstance(attestation.get("process_limit"),bool)
            and attestation.get("process_limit")==1
            and isinstance(attestation.get("memory_limit_mb"),int)
            and not isinstance(attestation.get("memory_limit_mb"),bool)
            and 1<=attestation["memory_limit_mb"]<=self.DEFAULT_LIMITS["memory_limit_mb"]
            and isinstance(attestation.get("cpu_seconds"),int)
            and not isinstance(attestation.get("cpu_seconds"),bool)
            and 1<=attestation["cpu_seconds"]<=self.DEFAULT_LIMITS["cpu_seconds"]
            and isinstance(attestation.get("wall_seconds"),int)
            and not isinstance(attestation.get("wall_seconds"),bool)
            and 1<=attestation["wall_seconds"]<=self.DEFAULT_LIMITS["wall_seconds"]
            and attestation.get("isolation_provider") in self.ALLOWED_ISOLATION_PROVIDERS
            and attestation.get("deterministic") is True)

    def _preflight(self)->tuple[bool,Any]:
        adapter=self.sandbox_adapter
        if adapter is None:return False,None
        preflight=getattr(adapter,"preflight",None)
        verifier=getattr(adapter,"verify_attestation",None)
        runner=getattr(adapter,"run_candidate",None)
        if not callable(preflight) or not callable(verifier) or not callable(runner):
            return False,None
        try:
            attestation=preflight(limits=dict(self.DEFAULT_LIMITS))
            return self._attestation_valid(attestation) and bool(verifier(attestation)),attestation
        except Exception:
            return False,None

    @staticmethod
    def _public_attestation(attestation:dict[str,Any])->dict[str,Any]:
        """Project only the documented, non-secret sandbox attestation contract."""
        public_fields=("network_access","filesystem_scope","process_limit","memory_limit_mb",
            "cpu_seconds","wall_seconds","isolation_provider","deterministic")
        return {key:attestation[key] for key in public_fields if key in attestation}

    def status(self)->dict[str,Any]:
        ready,attestation=self._preflight()
        return {"adapter_configured":self.sandbox_adapter is not None,
            "execution_enabled":ready,"default_state":"READY" if ready else "UNAVAILABLE",
            "preflight_attestation":self._public_attestation(attestation) if ready else None,
            "limits":dict(self.DEFAULT_LIMITS),
            "allowed_isolation_providers":sorted(self.ALLOWED_ISOLATION_PROVIDERS),
            "promotion_enabled":False,"runtime_activation_enabled":False}

    def evaluate(self,*,owner_token:str,evaluation_id:str,candidate_id:str,
                 suite_id:str="skill-procedure-v1")->dict[str,Any]:
        owner=self._owner(owner_token)
        if not isinstance(evaluation_id,str) or not evaluation_id.strip() or len(evaluation_id)>256:
            raise ValueError("evaluation_id is required and bounded")
        suite=self.SUITES.get(suite_id)
        if suite is None:raise ValueError("Unknown deterministic evaluation suite")
        preflight_ok,preflight_attestation=self._preflight()
        if not preflight_ok:
            raise EvaluationSandboxUnavailable("Sandbox preflight attestation is missing or invalid; candidate execution refused")
        candidate=self.candidate_registry.get(owner_token=owner_token,candidate_id=candidate_id)
        raw=self.sandbox_adapter.run_candidate(candidate_id=candidate_id,
            content=candidate["content"],suite_id=suite_id,
            suite_manifest=dict(suite),limits=dict(self.DEFAULT_LIMITS),
            preflight_attestation=preflight_attestation)
        if not isinstance(raw,dict):raise EvaluationDenied("Sandbox adapter returned an invalid result")
        attestation=raw.get("attestation")
        verifier=getattr(self.sandbox_adapter,"verify_attestation",None)
        try:verified=bool(verifier(attestation))
        except Exception:verified=False
        valid_shape=self._attestation_valid(attestation)
        verified=verified and valid_shape and preflight_ok
        tests_run=raw.get("tests_run",0);tests_failed=raw.get("tests_failed",0)
        if any(isinstance(v,bool) or not isinstance(v,int) or v<0 for v in (tests_run,tests_failed)):
            raise EvaluationDenied("Sandbox test counts are invalid")
        if tests_run<1 or tests_failed>tests_run:
            raise EvaluationDenied("Sandbox returned impossible test counts")
        state=("VERIFIED_PASS" if verified and valid_shape and raw.get("passed") is True and tests_failed==0
            else "VERIFIED_FAIL" if verified and valid_shape and (raw.get("passed") is False or tests_failed>0)
            else "UNVERIFIED")
        public_attestation=(self._public_attestation(attestation) if valid_shape
            else {"state":"INVALID_OR_MISSING"})
        safe_result={"candidate_id":candidate_id,"suite_id":suite_id,"state":state,
            "passed":raw.get("passed") is True,"tests_run":tests_run,"tests_failed":tests_failed,
            "attestation":public_attestation}
        result_digest=hashlib.sha256(canonical_json(safe_result).encode("utf-8")).hexdigest()
        attestation_digest=(hashlib.sha256(canonical_json(public_attestation).encode("utf-8")).hexdigest()
            if valid_shape else None)
        isolation_provider=attestation.get("isolation_provider") if valid_shape else None
        now=utc_now()
        with closing(sqlite3.connect(self.database,timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner=self._owner(owner_token,_connection=db)
            db.execute("""INSERT INTO evolution_evaluations
                (evaluation_id,candidate_id,suite_id,state,result_digest,attestation_digest,
                 isolation_provider,tests_run,tests_failed,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (evaluation_id,candidate_id,suite_id,state,result_digest,attestation_digest,
                 isolation_provider,tests_run,tests_failed,now))
            self.ledger.append_in_transaction(db,actor_id=owner.owner_id,
                actor_version="owner-session",domain="academy",
                event_type="evolution.candidate.evaluated",aggregate_id=candidate_id,
                correlation_id=evaluation_id,payload={"suite_id":suite_id,"state":state,
                    "result_digest":result_digest,"attestation_digest":attestation_digest,
                    "isolation_provider":isolation_provider,"tests_run":tests_run,
                    "tests_failed":tests_failed,"promotion_performed":False})
        return {"evaluation_id":evaluation_id,"candidate_id":candidate_id,"suite_id":suite_id,
            "state":state,"verified":state in {"VERIFIED_PASS","VERIFIED_FAIL"},
            "result_digest":result_digest,"attestation_digest":attestation_digest,
            "tests_run":tests_run,"tests_failed":tests_failed,
            "promotion_allowed":False,"runtime_activation_performed":False}

    def list(self,*,owner_token:str,limit:int=100)->list[dict[str,Any]]:
        if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=200:
            raise ValueError("limit must be between 1 and 200")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN")
            self._owner(owner_token,_connection=db)
            rows=db.execute("""SELECT evaluation_id,candidate_id,suite_id,state,result_digest,
                attestation_digest,isolation_provider,tests_run,tests_failed,created_at
                FROM evolution_evaluations ORDER BY created_at DESC LIMIT ?""",(limit,)).fetchall()
        keys=("evaluation_id","candidate_id","suite_id","state","result_digest","attestation_digest",
            "isolation_provider","tests_run","tests_failed","created_at")
        return [dict(zip(keys,row)) for row in rows]
