"""Session-bound public boundary for commercial experiment and evidence records.

CommercialEvidenceLedger remains a persistence primitive. This façade derives all
actor identities from trusted Owner/runtime sessions and never accepts actor_id.
"""
from __future__ import annotations

from typing import Any

from .commercial_evidence import CommercialEvidenceLedger
from .experiment_governance import ExperimentGovernanceService


class CommercialServiceDenied(PermissionError):
    """A commercial operation failed its authenticated authority boundary."""


class CommercialEvidenceService:
    """Authenticated façade; FGT-only decisions stay non-delegable."""

    RESEARCH_DEPARTMENTS = frozenset({"research-ventures", "research", "venture-foundry"})
    RESEARCH_SKILLS = frozenset({
        "source-evaluation", "evidence-synthesis", "market-research",
        "commercial-research", "buyer-research",
    })

    def __init__(self, ledger: CommercialEvidenceLedger, *,
                 owner_sessions: Any, runtime_sessions: Any, owner_id: str = "FGT"):
        if not isinstance(ledger, CommercialEvidenceLedger):
            raise ValueError("Canonical CommercialEvidenceLedger is required")
        if owner_id != "FGT" or ledger.owner_id != owner_id:
            raise ValueError("Commercial evidence authority must be bound to FGT")
        if owner_sessions is None or not callable(getattr(owner_sessions, "verify", None)):
            raise ValueError("Trusted OwnerSessionAuthority is required")
        if runtime_sessions is None or not callable(getattr(runtime_sessions, "verify", None)):
            raise ValueError("Trusted runtime SessionAuthority is required")
        self.ledger = ledger
        self.owner_sessions = owner_sessions
        self.runtime_sessions = runtime_sessions
        self.owner_id = owner_id
        self.experiment_governance = ExperimentGovernanceService(
            ledger, owner_sessions=owner_sessions, runtime_sessions=runtime_sessions, owner_id=owner_id,
        )

    def _owner(self, token: str):
        try:
            identity = self.owner_sessions.verify(token)
        except Exception as exc:
            raise CommercialServiceDenied("Authenticated FGT Owner session required") from exc
        if getattr(identity, "owner_id", None) != self.owner_id:
            raise CommercialServiceDenied("Only constitutional Owner FGT may perform this action")
        return identity

    def _agent(self, token: str):
        try:
            _, principal = self.runtime_sessions.verify(token)
        except Exception as exc:
            raise CommercialServiceDenied("Valid runtime agent session required") from exc
        if not (set(principal.departments) & self.RESEARCH_DEPARTMENTS):
            raise CommercialServiceDenied("Agent is outside the authorized commercial research departments")
        if not (set(principal.skills) & self.RESEARCH_SKILLS):
            raise CommercialServiceDenied("Agent lacks an approved commercial research competency")
        return principal

    def _actor(self, *, owner_token: str | None, agent_token: str | None):
        if bool(owner_token) == bool(agent_token):
            raise CommercialServiceDenied("Supply exactly one authenticated Owner or agent session")
        if owner_token:
            owner = self._owner(owner_token)
            return owner.owner_id
        agent = self._agent(agent_token)
        return agent.agent_id

    def create_experiment(self, *, owner_token: str, experiment_id: str,
                          venture_id: str, title: str, hypothesis: str,
                          target_buyer: str, metric: str, cohort: str,
                          stop_rule: str, currency: str = "EUR"):
        owner = self._owner(owner_token)
        return self.ledger.create_experiment(
            actor_id=owner.owner_id, experiment_id=experiment_id, venture_id=venture_id,
            title=title, hypothesis=hypothesis, target_buyer=target_buyer,
            metric=metric, cohort=cohort, stop_rule=stop_rule, currency=currency,
        )

    def define_experiment_plan(self, *, owner_token: str, experiment_id: str,
                               sample_plan: dict[str, Any], stop_rule: dict[str, Any],
                               budget_ceiling_minor: int = 0):
        return self.experiment_governance.define_plan(
            owner_token=owner_token, experiment_id=experiment_id,
            sample_plan=sample_plan, stop_rule=stop_rule,
            budget_ceiling_minor=budget_ceiling_minor,
        )

    def approve_experiment(self, *, owner_token: str, experiment_id: str, approval_ref: str):
        owner = self._owner(owner_token)
        self.experiment_governance.require_plan(experiment_id)
        return self.ledger.approve_experiment(
            actor_id=owner.owner_id, experiment_id=experiment_id, approval_ref=approval_ref,
        )

    def activate_experiment(self, *, owner_token: str, experiment_id: str):
        owner = self._owner(owner_token)
        self.experiment_governance.require_plan(experiment_id)
        return self.ledger.activate_experiment(actor_id=owner.owner_id, experiment_id=experiment_id)

    def stop_experiment(self, *, owner_token: str, experiment_id: str, reason_ref: str):
        owner = self._owner(owner_token)
        return self.ledger.stop_experiment(
            actor_id=owner.owner_id, experiment_id=experiment_id, reason_ref=reason_ref,
        )

    def record_experiment_measurement(self, *, experiment_id: str, sample_size: int,
                                      metric_key: str, metric_value: int, evidence_refs: list[str],
                                      agent_token: str | None = None,
                                      owner_token: str | None = None,
                                      observed_at: str | None = None):
        return self.experiment_governance.record_measurement(
            experiment_id=experiment_id, sample_size=sample_size, metric_key=metric_key,
            metric_value=metric_value, evidence_refs=evidence_refs,
            agent_token=agent_token, owner_token=owner_token, observed_at=observed_at,
        )

    def evaluate_experiment(self, *, owner_token: str, experiment_id: str):
        return self.experiment_governance.evaluate(owner_token=owner_token, experiment_id=experiment_id)

    def record_experiment_outcome(self, *, owner_token: str, experiment_id: str,
                                  evaluation_id: str, decision: str, decision_ref: str):
        return self.experiment_governance.record_outcome(
            owner_token=owner_token, experiment_id=experiment_id, evaluation_id=evaluation_id,
            decision=decision, decision_ref=decision_ref,
        )

    def register_buyer(self, *, experiment_id: str, buyer_ref: str, consent_ref: str,
                       agent_token: str | None = None, owner_token: str | None = None,
                       currency: str | None = None):
        actor_id = self._actor(owner_token=owner_token, agent_token=agent_token)
        return self.ledger.register_buyer(
            actor_id=actor_id, experiment_id=experiment_id, buyer_ref=buyer_ref,
            consent_ref=consent_ref, currency=currency,
        )

    def transition_buyer(self, *, buyer_ref: str, target: str, evidence_ref: str,
                         agent_token: str | None = None, owner_token: str | None = None):
        actor_id = self._actor(owner_token=owner_token, agent_token=agent_token)
        return self.ledger.transition_buyer(
            actor_id=actor_id, buyer_ref=buyer_ref, target=target, evidence_ref=evidence_ref,
        )

    def record_evidence(self, *, experiment_id: str, evidence_type: str,
                        source_ref: str, source_sha256: str,
                        agent_token: str | None = None, owner_token: str | None = None,
                        buyer_ref: str | None = None, consent_ref: str | None = None,
                        amount_minor: int | None = None, currency: str | None = None):
        actor_id = self._actor(owner_token=owner_token, agent_token=agent_token)
        return self.ledger.record_evidence(
            actor_id=actor_id, experiment_id=experiment_id, evidence_type=evidence_type,
            source_ref=source_ref, source_sha256=source_sha256, buyer_ref=buyer_ref,
            consent_ref=consent_ref, amount_minor=amount_minor, currency=currency,
        )

    def review_evidence(self, *, agent_token: str, evidence_id: str,
                        review_state: str, confidence: float, rationale_ref: str):
        reviewer = self._agent(agent_token)
        if not ({"review", "audit"} & set(reviewer.skills)):
            raise CommercialServiceDenied("Independent evidence review competency is required")
        return self.ledger.record_evidence_review(
            evidence_id=evidence_id, reviewer_id=reviewer.agent_id,
            reviewer_runtime_version=reviewer.runtime_version,
            review_state=review_state, confidence=confidence, rationale_ref=rationale_ref,
        )

    def metrics(self, *, experiment_id: str,
                agent_token: str | None = None, owner_token: str | None = None):
        self._actor(owner_token=owner_token, agent_token=agent_token)
        return self.ledger.metrics(experiment_id)
