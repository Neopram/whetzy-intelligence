import tempfile
import unittest
from pathlib import Path

from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, ArtifactStore, SessionAuthority
from wi.skill_candidates import SkillCandidateDenied, SkillCandidateRegistry


class SkillCandidateRegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.database = Path(self.tmp.name) / "wi.db"
        self.ledger = EventLedger(self.database)
        self.owner_sessions = OwnerSessionAuthority(b"o" * 32, self.database, owner_id="FGT")
        principals = [
            AgentPrincipal("agent-a", "runtime-a", ("engineering",),
                ("python","profile-author","prompt-engineering","workflow-design")),
            AgentPrincipal("reviewer", "runtime-review", ("engineering",), ("review",)),
        ]
        self.sessions = SessionAuthority(b"r" * 32, principals, database=self.database)
        self.author_token = self.sessions.issue("agent-a")
        self.reviewer_token = self.sessions.issue("reviewer")
        self.owner_token = self.owner_sessions.issue()
        self.artifacts = ArtifactStore(Path(self.tmp.name) / "artifacts")
        self.registry = SkillCandidateRegistry(self.database, artifact_store=self.artifacts,
            runtime_sessions=self.sessions, owner_sessions=self.owner_sessions, ledger=self.ledger)

    def tearDown(self):
        self.tmp.cleanup()

    def test_agent_can_submit_immutable_candidate_for_assigned_skill(self):
        result = self.registry.propose(agent_token=self.author_token, candidate_id="python-v2",
            skill_id="python", content={"procedure":["step one","step two"]},
            rationale="Improve error handling", risk_class="R1",
            evidence_refs=["mission:42","artifact:sha256:" + "a" * 64])
        self.assertEqual(result["state"], "PROPOSED")
        self.assertFalse(result["promotion_performed"])
        detail = self.registry.get(owner_token=self.owner_token, candidate_id="python-v2")
        self.assertEqual(detail["content"]["procedure"], ["step one","step two"])
        self.assertFalse(detail["activation_allowed"])

    def test_agent_cannot_propose_unassigned_skill_or_sensitive_content(self):
        with self.assertRaises(SkillCandidateDenied):
            self.registry.propose(agent_token=self.author_token, candidate_id="new-skill",
                skill_id="finance-admin", content={"procedure":["x"]}, rationale="x",
                risk_class="R1", evidence_refs=["evidence:1"])
        with self.assertRaises(ValueError):
            self.registry.propose(agent_token=self.author_token, candidate_id="secret-skill",
                skill_id="python", content={"api_key":"secret"}, rationale="x",
                risk_class="R1", evidence_refs=["evidence:1"])

    def test_independent_evaluation_report_is_not_treated_as_verified_or_approved(self):
        self.registry.propose(agent_token=self.author_token, candidate_id="python-v2",
            skill_id="python", content={"procedure":["step"]}, rationale="Improve",
            risk_class="R1", evidence_refs=["mission:42"])
        result = self.registry.report_evaluation(reviewer_token=self.reviewer_token,
            candidate_id="python-v2", evaluation_ref="eval:1", test_suite_id="suite:1",
            result_digest="b" * 64, security_review_ref="security:1")
        self.assertEqual(result["verification_state"], "UNVERIFIED")
        self.assertFalse(result["owner_approval_allowed"])
        self.assertEqual(self.registry.summary(owner_token=self.owner_token)["promoted"], 0)

    def test_profile_prompt_and_workflow_proposals_are_separate_non_authority_candidate_families(self):
        proposals=[("PROFILE","agent-a"),("PROMPT","jarvis.prompt.system"),("WORKFLOW","mission-review")]
        for kind,target in proposals:
            result=self.registry.propose(agent_token=self.author_token,
                candidate_id="candidate-"+kind.lower(),candidate_kind=kind,target_id=target,
                content={"description":"bounded descriptive change"},
                rationale="Evidence-backed evolution proposal",risk_class="R2",
                evidence_refs=["evidence:"+kind.lower()])
            self.assertEqual(result["candidate_kind"],kind)
            self.assertFalse(result["capabilities_changed"])
            detail=self.registry.get(owner_token=self.owner_token,candidate_id="candidate-"+kind.lower())
            self.assertEqual(detail["candidate_kind"],kind)
            self.assertEqual(detail["target_id"],target)

    def test_profile_proposal_cannot_target_another_agent_or_change_authority(self):
        with self.assertRaises(SkillCandidateDenied):
            self.registry.propose(agent_token=self.author_token,candidate_id="foreign-profile",
                candidate_kind="PROFILE",target_id="agent-b",content={"description":"change"},
                rationale="x",risk_class="R1",evidence_refs=["evidence:1"])
        with self.assertRaises(ValueError):
            self.registry.propose(agent_token=self.author_token,candidate_id="authority-profile",
                candidate_kind="PROFILE",target_id="agent-a",content={"permissions":["admin"]},
                rationale="x",risk_class="R1",evidence_refs=["evidence:2"])

    def test_author_cannot_review_own_candidate(self):
        self.registry.propose(agent_token=self.author_token, candidate_id="python-v2",
            skill_id="python", content={"procedure":["step"]}, rationale="Improve",
            risk_class="R1", evidence_refs=["mission:42"])
        with self.assertRaises(SkillCandidateDenied):
            self.registry.report_evaluation(reviewer_token=self.author_token,
                candidate_id="python-v2", evaluation_ref="eval:1", test_suite_id="suite:1",
                result_digest="b" * 64, security_review_ref="security:1")


if __name__ == "__main__":
    unittest.main()
