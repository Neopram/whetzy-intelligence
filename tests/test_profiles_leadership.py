import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.ledger import EventLedger
from wi.profiles import ProfileStore
from wi.leadership import assess_candidate, WEIGHTS
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, SessionAuthority


class ProfileLeadershipTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "wi.db"
        self.ledger = EventLedger(self.database)
        self.owner_sessions = OwnerSessionAuthority(
            b"o" * 32, self.database, owner_id="FGT"
        )
        principals = [
            AgentPrincipal("auditor", "audit-v1", ("core",), ("review",)),
            AgentPrincipal("road-runner", "model-a", ("core",), ("engineering",)),
        ]
        self.runtime_sessions = SessionAuthority(
            b"r" * 32, principals, database=self.database
        )
        self.store = ProfileStore(
            self.database, self.ledger,
            owner_sessions=self.owner_sessions,
            runtime_sessions=self.runtime_sessions,
        )
        self.owner_token = self.owner_sessions.issue()
        self.auditor_token = self.runtime_sessions.issue("auditor")

    def tearDown(self):
        self.temp.cleanup()

    def test_profile_starts_unknown_and_versions_authenticated_observations(self):
        profile = self.store.create(
            agent_id="road-runner", display_name="Road Runner",
            department="core", role="engineering", runtime_version="model-a",
        )
        self.assertEqual(profile.observed_dimensions["calibration"]["status"], "UNKNOWN")
        updated = self.store.add_observation_authenticated(
            agent_id=profile.agent_id, dimension="calibration", value=.8,
            sample_size=12, confidence=.7, evaluator_token=self.auditor_token,
            evidence_ref="artifact:sha256:" + "a" * 64,
        )
        self.assertEqual(updated.profile_version, 2)
        self.assertEqual(updated.observed_dimensions["calibration"]["value"], .8)
        self.assertEqual(updated.observed_dimensions["calibration"]["evaluator"], "auditor")
        self.assertEqual(len(updated.observed_dimensions["calibration"]["source_event_ids"]), 1)

    def test_self_evaluation_is_denied(self):
        self.store.create(
            agent_id="road-runner", display_name="Road Runner",
            department="core", role="engineering", runtime_version="model-a",
        )
        self_token = self.runtime_sessions.issue("road-runner")
        with self.assertRaises(PermissionError):
            self.store.add_observation_authenticated(
                agent_id="road-runner", dimension="calibration", value=.8,
                sample_size=12, confidence=.7, evaluator_token=self_token,
                evidence_ref="artifact:sha256:" + "a" * 64,
            )

    def test_runtime_version_assignment_requires_authenticated_fgt_and_creates_lineage(self):
        profile = self.store.create(
            agent_id="agent-runtime", display_name="Agent Runtime",
            department="core", role="engineer", runtime_version="runtime-v0",
        )
        with self.assertRaises(PermissionError):
            self.store.assign_runtime_version_authenticated(
                agent_id=profile.agent_id, expected_runtime_version="runtime-v0",
                new_runtime_version="runtime-v1", owner_token="forged",
                approval_ref="approval-1",
            )
        updated = self.store.assign_runtime_version_authenticated(
            agent_id=profile.agent_id, expected_runtime_version="runtime-v0",
            new_runtime_version="runtime-v1", owner_token=self.owner_token,
            approval_ref="fgt-approval-1",
        )
        self.assertEqual(updated.profile_version, 2)
        self.assertEqual(updated.runtime_version, "runtime-v1")
        with sqlite3.connect(self.database) as db:
            row = db.execute(
                "SELECT parent_profile_version,change_kind,approval_ref FROM agent_profiles WHERE agent_id=? AND profile_version=2",
                (profile.agent_id,),
            ).fetchone()
        self.assertEqual(row, (1, "RUNTIME_VERSION_ASSIGNMENT", "fgt-approval-1"))

    def test_legacy_caller_supplied_identity_mutations_are_disabled(self):
        profile = self.store.create(
            agent_id="legacy-test", display_name="Legacy Test",
            department="core", role="engineer", runtime_version="runtime-v1",
        )
        with self.assertRaises(PermissionError):
            self.store.assign_runtime_version(
                agent_id=profile.agent_id, expected_runtime_version="runtime-v1",
                new_runtime_version="runtime-v2", actor_id="FGT",
                owner_id="FGT", approval_ref="forged",
            )
        with self.assertRaises(PermissionError):
            self.store.add_observation(
                agent_id=profile.agent_id, runtime_version="runtime-v1",
                dimension="calibration", value=.8, sample_size=10,
                confidence=.9, evaluator="auditor", evidence_ref="fake",
            )

    def test_profile_metadata_cannot_grant_authority(self):
        profile = self.store.create(
            agent_id="metadata-test", display_name="Metadata Test",
            department="core", role="engineer", runtime_version="runtime-v1",
        )
        with self.assertRaises(ValueError):
            self.store.set_metadata_authenticated(
                agent_id=profile.agent_id,
                metadata={"permissions": ["admin"]},
                owner_token=self.owner_token,
            )

    def test_profile_versions_are_immutable(self):
        profile = self.store.create(
            agent_id="immutable-test", display_name="Immutable Test",
            department="core", role="engineer", runtime_version="runtime-v1",
        )
        with self.assertRaises(sqlite3.IntegrityError):
            with sqlite3.connect(self.database) as db:
                db.execute(
                    "UPDATE agent_profiles SET role='admin' WHERE agent_id=? AND profile_version=1",
                    (profile.agent_id,),
                )
        with self.assertRaises(sqlite3.IntegrityError):
            with sqlite3.connect(self.database) as db:
                db.execute(
                    "DELETE FROM agent_profiles WHERE agent_id=? AND profile_version=1",
                    (profile.agent_id,),
                )

    def test_leadership_requires_sample_and_all_metrics(self):
        metrics = {key: .8 for key in WEIGHTS}
        low = assess_candidate("candidate", metrics, sample_size=4, confidence=.9)
        self.assertFalse(low.eligible)
        self.assertIn("insufficient_sample", low.reasons)
        good = assess_candidate("candidate", metrics, sample_size=50, confidence=.9)
        self.assertTrue(good.eligible)
        self.assertAlmostEqual(good.score, .8)

    def test_confidence_out_of_range_is_rejected(self):
        metrics = {key: .9 for key in WEIGHTS}
        result = assess_candidate("candidate", metrics, sample_size=100, confidence=1.5)
        self.assertFalse(result.eligible)
        self.assertIn("invalid_confidence", result.reasons)

    def test_hard_disqualifier_blocks(self):
        metrics = {key: .9 for key in WEIGHTS}
        result = assess_candidate(
            "candidate", metrics, sample_size=100, confidence=.99,
            disqualifiers={"metric_manipulation"},
        )
        self.assertFalse(result.eligible)
        self.assertIsNone(result.score)


if __name__ == "__main__":
    unittest.main()
