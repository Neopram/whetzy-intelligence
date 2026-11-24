"""End-to-end contract tests for the local orchestration pipeline (no network/providers)."""
import tempfile
import unittest
from pathlib import Path
from wi.model_orchestration import (
    InferenceTask, InferenceUsageLedger, ModelCandidate, ModelRouter,
    ProviderCallError, QuotaManager, QuotaPolicy, UniversalModelOrchestrator,
)

class ScriptedProvider:
    def __init__(self, outcomes): self.outcomes=list(outcomes); self.calls=0
    def generate(self, **request):
        self.calls += 1
        outcome=self.outcomes.pop(0)
        if isinstance(outcome, Exception): raise outcome
        return outcome

class OrchestrationEndToEndTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); root=Path(self.tmp.name)
        self.usage=InferenceUsageLedger(root/"usage.sqlite")
        self.quotas=QuotaManager(root/"quota.sqlite",QuotaPolicy(
            global_requests=4,department_requests={"growth":4},agent_requests={"growth-analyst":4},
            project_requests={"launch":4},provider_requests={"primary":2,"backup":2},
            emergency_reserve_requests=1))
        self.task=InferenceTask(agent_id="growth-analyst",department_id="growth",project_id="launch",
            task_id="mission-001",task_category="research",urgency="U1",importance="I1",
            data_class="PUBLIC",required_capabilities=frozenset({"research"}),
            required_context=4096,min_quality=.7,max_cost_micros=0)
        self.candidates=[
            ModelCandidate("primary","primary-model",frozenset({"research"}),frozenset({"PUBLIC"}),
                8192,.95,.9,.8,enabled=True,available=True,terms_verified=True,quota_verified=True,
                quota_remaining=2,benchmark_version="wi-bench-1"),
            ModelCandidate("backup","backup-model",frozenset({"research"}),frozenset({"PUBLIC"}),
                8192,.85,.9,.8,enabled=True,available=True,terms_verified=True,quota_verified=True,
                quota_remaining=2,benchmark_version="wi-bench-1")]
    def tearDown(self): self.tmp.cleanup()

    def test_complete_request_fallback_accounting_and_quota_path(self):
        primary=ScriptedProvider([ProviderCallError("RATE_LIMIT")])
        backup=ScriptedProvider([{"text":"market evidence summary","usage":{"input_tokens":90,"output_tokens":35}}])
        service=UniversalModelOrchestrator(router=ModelRouter(),candidates=self.candidates,
            adapters={"primary":primary,"backup":backup},quota_manager=self.quotas,
            usage_ledger=self.usage,max_attempts=2)
        result=service.execute(task=self.task,prompt="Research public market demand")
        self.assertEqual(result.status,"SUCCEEDED")
        self.assertEqual(result.provider_id,"backup")
        self.assertEqual(result.text,"market evidence summary")
        self.assertEqual(result.attempts,2)
        self.assertEqual(primary.calls,1); self.assertEqual(backup.calls,1)
        usage=self.usage.aggregate("department_id")[0]
        self.assertEqual(usage["requests"],1)
        self.assertEqual(usage["input_tokens"],90)
        self.assertEqual(usage["output_tokens"],35)
        import sqlite3
        with sqlite3.connect(self.quotas.database) as db:
            consumed = db.execute("SELECT COUNT(*) FROM quota_reservations WHERE scope='global' AND status='CONSUMED'").fetchone()[0]
        self.assertEqual(consumed, 2)

    def test_provider_chain_exhaustion_persists_deferred_result(self):
        primary=ScriptedProvider([ProviderCallError("UNAVAILABLE")])
        service=UniversalModelOrchestrator(router=ModelRouter(),candidates=[self.candidates[0]],
            adapters={"primary":primary},quota_manager=self.quotas,usage_ledger=self.usage)
        result=service.execute(task=self.task,prompt="Research")
        self.assertEqual(result.status,"DEFERRED")
        self.assertIsNone(result.text)
        self.assertEqual(self.usage.aggregate("status")[0]["group"],"DEFERRED")

if __name__=="__main__": unittest.main()
