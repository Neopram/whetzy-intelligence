"""Deferred source-order regression for AXIOM-157 / W01-F067."""
from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "src" / "wi" / "runtime.py"


def _execute_one_source() -> str:
    source = RUNTIME.read_text(encoding="utf-8")
    start = source.index("    def execute_one(")
    end = source.index("    def _close_mailbox_reply(", start)
    return source[start:end]


def test_final_session_verification_follows_context_manifest_and_precedes_provider_call() -> None:
    body = _execute_one_source()
    manifest = body.index("context_manifest=self._make_context_manifest")
    provider_kwargs = body.index('provider_kwargs={"model_id":choice.model_id}', manifest)
    final_verify = body.index("self.sessions.verify(session_token)", provider_kwargs)
    invoke_flag = body.index("provider_invoked = True", final_verify)
    invoke = body.index("result=adapter.generate(**provider_kwargs)", invoke_flag)

    assert manifest < provider_kwargs < final_verify < invoke_flag < invoke
    assert "final live-session" in body[body.index("self.gateway.select"):final_verify]


def test_final_boundary_failure_releases_quota_and_both_resource_reservations() -> None:
    body = _execute_one_source()
    manifest = body.index("context_manifest=self._make_context_manifest")
    final_verify = body.index("self.sessions.verify(session_token)", manifest)
    invoke = body.index("result=adapter.generate(**provider_kwargs)", final_verify)
    preflight = body[manifest:invoke]

    assert "except Exception:" in preflight
    assert "UPDATE provider_daily_usage SET requests=MAX(requests-1,0)" in preflight
    assert "reason_code=\"revoked_or_cancelled_before_provider\"" in preflight
    assert "release_auxiliary" in preflight


def test_provider_invocation_uncertainty_handling_remains_after_dispatch_boundary() -> None:
    body = _execute_one_source()
    invoke = body.index("result=adapter.generate(**provider_kwargs)")
    post_call = body[invoke:]
    assert "self.sessions.verify(session_token)" in post_call
    assert "provider_outcome_unknown" in body
    assert "provider_result_uncommitted" in body
