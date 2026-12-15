"""Repository-wide regression guard for deterministic SQLite connection closure."""
import ast
from pathlib import Path
import unittest


class SQLiteConnectionLifecycleTests(unittest.TestCase):
    def test_selected_runtime_modules_do_not_use_connection_context_as_close(self):
        root = Path(__file__).resolve().parents[1] / "src" / "wi"
        modules = (
            "runtime.py",
            "runtime_host.py",
            "runtime_operations.py",
            "runtime_administration.py",
            "runtime_key_rotation.py",
            "financial_recovery.py",
            "owner_channel.py",
            "mission_control.py",
            "operations.py",
            "resource_budgets.py",
            "worker_supervisor.py",
            "institutional.py",
            "executive_authority.py",
            "review_authorities.py",
            "agent_memory.py",
            "coordination.py",
            "executive_alerts.py",
            "institutional_market_data.py",
            "read_only_pilot.py",
            "tax_obligations.py",
            "public_web_research.py",
            "executive_telemetry.py",
            "marketplace_deliverable_assurance.py",
            "whetzy_gateway.py",
            "policy.py",
            "profiles.py",
            "training.py",
            "agent_economy_policies.py",
            "accounting_controls.py",
            "accounting_period_close.py",
            "cash_flow_forecast.py",
            "commercial_workspace.py",
            "reconciliation.py",
            "treasury_compartments.py",
            "revenue_assurance.py",
            "financial_operations_workspace.py",
            "token_participation.py",
            "whetzy_stewardship.py",
            "reflections.py",
            "accounting_policy_registry.py",
            "aqil_risk_governance.py",
            "business_studio.py",
            "executive_briefing.py",
            "governance.py",
            "jarvis_mission_contracts.py",
            "learning_memory.py",
            "mission_plan_dispatcher.py",
            "model_orchestration.py",
            "model_probes.py",
            "pulse.py",
            "release_readiness.py",
            "research_intelligence.py",
            "signals.py",
            "skill_candidates.py",
            "token_contract_specs.py",
            "token_readiness_reviews.py",
            "scheduler.py",
            "mailbox.py",
        )
        violations = []
        for name in modules:
            path = root / name
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if not isinstance(node, (ast.With, ast.AsyncWith)):
                    continue
                for item in node.items:
                    expression = item.context_expr
                    if (isinstance(expression, ast.Call)
                            and isinstance(expression.func, ast.Attribute)
                            and isinstance(expression.func.value, ast.Name)
                            and expression.func.value.id == "sqlite3"
                            and expression.func.attr == "connect"):
                        violations.append(f"{name}:{node.lineno}")
        self.assertEqual(violations, [],
            "SQLite connection context managers must explicitly close connections")
