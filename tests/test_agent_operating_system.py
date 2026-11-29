from __future__ import annotations

import unittest

from wi.agent_operating_system import (
    build_context_manifest,
    build_team_proposal,
    select_context_references,
    verify_context_manifest,
)

GENERATION = "a" * 64
NOW = "2026-11-29T12:00:00Z"


def candidate(agent_id: str, group: str, confidence: float = 0.9, samples: int = 5) -> dict:
    return {
        "agent_id": agent_id,
        "runtime_available": True,
        "department_ids": ["core"],
        "compartments": ["CORE"],
        "data_classes": ["PUBLIC"],
        "risk_levels": ["R0", "R1", "R2", "R3", "R4"],
        "policy_eligible_task_ids": ["task-1"],
        "review_eligible_task_ids": ["task-1"],
        "capacity_units": 10,
        "current_load_units": 0,
        "independence_group": group,
        "skill_evidence": [{
            "skill_id": "research",
            "verification_status": "VERIFIED",
            "evidence_ref": f"evidence:{agent_id}",
            "rubric_version": "rubric-1",
            "benchmark_version": "benchmark-1",
            "sample_size": samples,
            "confidence_lower_bound": confidence,
            "configuration_generation": GENERATION,
            "valid_until": "2027-01-01T00:00:00Z",
        }],
    }


def task(risk: str = "R1", review: bool = True) -> dict:
    return {
        "task_id": "task-1",
        "department": "core",
        "compartment": "CORE",
        "risk_level": risk,
        "data_class": "PUBLIC",
        "required_skills": ["research"],
        "review_skill": "research",
        "review_required": review,
        "estimated_effort_units": 2,
    }


class AgentOperatingSystemTests(unittest.TestCase):
    def test_team_proposal_uses_verified_evidence_and_independent_reviewer(self):
        result = build_team_proposal(
            mission_id="mission-1",
            tasks=[task()],
            candidates=[
                candidate("agent-a", "family-a", confidence=0.95),
                candidate("agent-b", "family-b", confidence=0.92),
            ],
            configuration_generation=GENERATION,
            now=NOW,
        )
        self.assertEqual(result["status"], "PROPOSED_TEAM")
        self.assertEqual(set(result["assignments"]), {"task-1"})
        author = result["assignments"]["task-1"]["agent_id"]
        reviewer = result["independent_review_assignments"]["task-1"]["agent_id"]
        self.assertNotEqual(author, reviewer)
        self.assertNotEqual(
            result["independent_review_assignments"]["task-1"]["independence_group"],
            next(c["independence_group"] for c in [
                candidate("agent-a", "family-a"), candidate("agent-b", "family-b")
            ] if c["agent_id"] == author),
        )
        self.assertEqual(result["authorization_effect"], "NONE")
        self.assertNotEqual(result["status"], "AUTHORIZED_TEAM")

    def test_no_candidate_without_verified_skill_evidence(self):
        person = candidate("agent-a", "family-a")
        person["skill_evidence"][0]["verification_status"] = "PENDING"
        result = build_team_proposal(
            mission_id="mission-1", tasks=[task(review=False)], candidates=[person],
            configuration_generation=GENERATION, now=NOW,
        )
        self.assertEqual(result["status"], "NO_ELIGIBLE_AGENT")

    def test_evidence_from_another_generation_requires_transfer_evidence(self):
        person = candidate("agent-a", "family-a")
        person["skill_evidence"][0]["configuration_generation"] = "b" * 64
        result = build_team_proposal(
            mission_id="mission-1", tasks=[task(review=False)], candidates=[person],
            configuration_generation=GENERATION, now=NOW,
        )
        self.assertEqual(result["status"], "NO_ELIGIBLE_AGENT")
        person["skill_evidence"][0]["transfer_to_generation"] = GENERATION
        person["skill_evidence"][0]["transfer_evidence_ref"] = "transfer:1"
        result = build_team_proposal(
            mission_id="mission-1", tasks=[task(review=False)], candidates=[person],
            configuration_generation=GENERATION, now=NOW,
        )
        self.assertEqual(result["status"], "PROPOSED_TEAM")
        evidence = result["assignments"]["task-1"]["evidence"][0]
        self.assertEqual(evidence["generation_match"], "TRANSFER_VALIDATED")

    def test_high_risk_task_requires_larger_evidence_sample(self):
        person = candidate("agent-a", "family-a", samples=5)
        result = build_team_proposal(
            mission_id="mission-1", tasks=[task(risk="R3", review=False)], candidates=[person],
            configuration_generation=GENERATION, now=NOW,
        )
        self.assertEqual(result["status"], "NO_ELIGIBLE_AGENT")

    def test_required_independent_review_blocks_partial_team(self):
        person = candidate("agent-a", "family-a")
        result = build_team_proposal(
            mission_id="mission-1", tasks=[task(review=True)], candidates=[person],
            configuration_generation=GENERATION, now=NOW,
        )
        self.assertEqual(result["status"], "PARTIAL_COVERAGE")
        self.assertEqual(result["unresolved_review_task_ids"], ["task-1"])

    def test_missing_author_independence_group_blocks_review(self):
        author = candidate("agent-a", "family-a", confidence=0.95)
        reviewer = candidate("agent-b", "family-b", confidence=0.92)
        author.pop("independence_group")
        result = build_team_proposal(
            mission_id="mission-1", tasks=[task(review=True)], candidates=[author, reviewer],
            configuration_generation=GENERATION, now=NOW,
        )
        self.assertEqual(result["status"], "PARTIAL_COVERAGE")
        self.assertEqual(result["unresolved_review_task_ids"], ["task-1"])

    def test_declared_author_group_must_match_selected_author(self):
        author = candidate("agent-a", "family-a", confidence=0.95)
        reviewer = candidate("agent-b", "family-b", confidence=0.92)
        modified = task(review=True)
        modified["author_independence_group"] = "forged-group"
        result = build_team_proposal(
            mission_id="mission-1", tasks=[modified], candidates=[author, reviewer],
            configuration_generation=GENERATION, now=NOW,
        )
        self.assertEqual(result["status"], "PARTIAL_COVERAGE")
        self.assertEqual(result["unresolved_review_task_ids"], ["task-1"])

    def test_aggregate_team_capacity_is_enforced_across_multiple_tasks(self):
        person = candidate("agent-a", "family-a")
        person["capacity_units"] = 2
        person["policy_eligible_task_ids"] = ["task-1", "task-2"]
        first = task(review=False)
        second = task(review=False)
        second["task_id"] = "task-2"
        result = build_team_proposal(
            mission_id="mission-1", tasks=[first, second], candidates=[person],
            configuration_generation=GENERATION, now=NOW,
        )
        self.assertEqual(result["status"], "PARTIAL_COVERAGE")
        self.assertEqual(len(result["assignments"]), 1)
        self.assertEqual(result["uncovered_task_ids"], ["task-2"])

    def test_expired_evidence_is_not_eligible(self):
        person = candidate("agent-a", "family-a")
        person["skill_evidence"][0]["valid_until"] = "2026-11-28T00:00:00Z"
        result = build_team_proposal(
            mission_id="mission-1", tasks=[task(review=False)], candidates=[person],
            configuration_generation=GENERATION, now=NOW,
        )
        self.assertEqual(result["status"], "NO_ELIGIBLE_AGENT")

    def test_context_selector_enforces_acl_freshness_and_token_budget(self):
        result = select_context_references(
            candidates=[
                {"ref": "knowledge:1", "allowed": True, "fresh": True,
                 "data_class": "PUBLIC", "relevance_score": 0.9, "estimated_tokens": 400,
                 "sha256": "a" * 64, "kind": "KNOWLEDGE", "version": "v1",
                 "trust_status": "UNTRUSTED_EVIDENCE"},
                {"ref": "knowledge:2", "allowed": False, "fresh": True,
                 "data_class": "PUBLIC", "relevance_score": 1.0, "estimated_tokens": 100,
                 "sha256": "b" * 64, "kind": "KNOWLEDGE", "version": "v1",
                 "trust_status": "UNTRUSTED_EVIDENCE"},
                {"ref": "knowledge:3", "allowed": True, "fresh": False,
                 "data_class": "PUBLIC", "relevance_score": 0.8, "estimated_tokens": 100,
                 "sha256": "c" * 64, "kind": "KNOWLEDGE", "version": "v1",
                 "trust_status": "UNTRUSTED_EVIDENCE"},
                {"ref": "knowledge:4", "allowed": True, "fresh": True,
                 "data_class": "CONFIDENTIAL", "relevance_score": 0.7, "estimated_tokens": 100,
                 "sha256": "d" * 64, "kind": "KNOWLEDGE", "version": "v1",
                 "trust_status": "UNTRUSTED_EVIDENCE"},
                {"ref": "knowledge:5", "allowed": True, "fresh": True,
                 "data_class": "PUBLIC", "relevance_score": 0.6, "estimated_tokens": 700,
                 "sha256": "e" * 64, "kind": "RESEARCH", "version": "v1",
                 "trust_status": "VERIFIED_SOURCE"},
            ],
            max_data_class="PUBLIC",
            token_budget=500,
        )
        self.assertEqual([item["ref"] for item in result["selected_references"]], ["knowledge:1"])
        reasons = {item["ref"]: item["reason"] for item in result["excluded_references"]}
        self.assertEqual(reasons["knowledge:2"], "ACL_OR_POLICY_DENIED")
        self.assertEqual(reasons["knowledge:3"], "STALE_OR_EXPIRED")
        self.assertEqual(reasons["knowledge:4"], "DATA_CLASS_EXCEEDS_CEILING")
        self.assertEqual(reasons["knowledge:5"], "TOKEN_BUDGET")
        self.assertEqual(result["authorization_effect"], "NONE")

    def test_context_manifest_is_deterministic_and_detects_tampering(self):
        args = {
            "mission_id": "mission-1",
            "task_id": "task-1",
            "agent_id": "agent-a",
            "identity_version": "profile-v1",
            "configuration_generation": GENERATION,
            "composer_version": "composer-v1",
            "model_configuration": {"provider": "local", "model": "small-model"},
            "references": [{
                "ref": "knowledge:1", "sha256": "b" * 64, "source_sha256": "e" * 64,
                "acl_policy_hash": "f" * 64, "kind": "KNOWLEDGE",
                "version": "v1", "trust_status": "UNTRUSTED_EVIDENCE", "data_class": "PUBLIC",
            }],
            "tools": [{
                "name": "read-only-search", "schema_hash": "c" * 64,
                "description_hash": "d" * 64,
            }],
            "policy_constraints": ["public-data-only", "no-external-write"],
            "data_classification": "PUBLIC",
            "max_data_class": "PUBLIC",
            "token_budget": 4096,
            "estimated_tokens": 1024,
            "created_at": NOW,
        }
        first = build_context_manifest(**args)
        second = build_context_manifest(**args)
        self.assertEqual(first["manifest_hash"], second["manifest_hash"])
        self.assertTrue(verify_context_manifest(first))
        self.assertEqual(first["references"][0]["source_sha256"],"e"*64)
        self.assertEqual(first["references"][0]["acl_policy_hash"],"f"*64)
        tampered = dict(first)
        tampered["agent_id"] = "agent-b"
        self.assertFalse(verify_context_manifest(tampered))

    def test_context_manifest_rejects_secret_and_data_class_escalation(self):
        with self.assertRaises(ValueError):
            build_context_manifest(
                mission_id="m", task_id="t", agent_id="a", identity_version="v1",
                configuration_generation=GENERATION, composer_version="c1",
                model_configuration={"api_key": "must-not-be-here"}, references=[], tools=[],
                policy_constraints=[], data_classification="PUBLIC", max_data_class="PUBLIC",
                token_budget=10, estimated_tokens=1, created_at=NOW,
            )
        with self.assertRaises(ValueError):
            build_context_manifest(
                mission_id="m", task_id="t", agent_id="a", identity_version="v1",
                configuration_generation=GENERATION, composer_version="c1",
                model_configuration={"provider_api_key": "must-not-be-here"},
                references=[], tools=[], policy_constraints=[],
                data_classification="PUBLIC", max_data_class="PUBLIC",
                token_budget=10, estimated_tokens=1, created_at=NOW,
            )
        with self.assertRaises(ValueError):
            build_context_manifest(
                mission_id="m", task_id="t", agent_id="a", identity_version="v1",
                configuration_generation=GENERATION, composer_version="c1",
                model_configuration={}, references=[], tools=[], policy_constraints=[],
                data_classification="CONFIDENTIAL", max_data_class="PUBLIC",
                token_budget=10, estimated_tokens=1, created_at=NOW,
            )


if __name__ == "__main__":
    unittest.main()
