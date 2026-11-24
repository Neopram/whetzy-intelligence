import tempfile
import unittest
from pathlib import Path
from wi.ledger import EventLedger
from wi.profiles import ProfileStore
from wi.leadership import assess_candidate, WEIGHTS

class ProfileLeadershipTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); base=Path(self.temp.name)
        self.ledger=EventLedger(base/"events.db"); self.store=ProfileStore(base/"profiles.db",self.ledger)
    def tearDown(self): self.temp.cleanup()
    def test_profile_starts_unknown_and_versions_observations(self):
        p=self.store.create(agent_id="road-runner",display_name="Road Runner",department="whetzy",role="engineering",runtime_version="model-a")
        self.assertEqual(p.observed_dimensions["calibration"]["status"],"UNKNOWN")
        q=self.store.add_observation(agent_id=p.agent_id,runtime_version="model-b",dimension="calibration",value=.8,sample_size=12,confidence=.7,evaluator="auditor",evidence_ref="artifact:sha256:abc")
        self.assertEqual(q.profile_version,2); self.assertEqual(q.runtime_version,"model-b")
        self.assertEqual(q.observed_dimensions["calibration"]["value"],.8)
        self.assertEqual(len(q.observed_dimensions["calibration"]["source_event_ids"]),1)
    def test_runtime_version_assignment_requires_owner_and_creates_new_profile_version(self):
        p=self.store.create(agent_id="agent-runtime",display_name="Agent Runtime",department="core",role="engineer",runtime_version="unassigned")
        with self.assertRaises(PermissionError):
            self.store.assign_runtime_version(agent_id=p.agent_id,expected_runtime_version="unassigned",
                new_runtime_version="runtime-v1",actor_id="agent-runtime",owner_id="owner",approval_ref="approval-1")
        updated=self.store.assign_runtime_version(agent_id=p.agent_id,expected_runtime_version="unassigned",
            new_runtime_version="runtime-v1",actor_id="owner",owner_id="owner",approval_ref="approval-1")
        self.assertEqual(updated.profile_version,2)
        self.assertEqual(updated.runtime_version,"runtime-v1")
    def test_leadership_requires_sample_and_all_metrics(self):
        metrics={k:.8 for k in WEIGHTS}
        low=assess_candidate("candidate",metrics,sample_size=4,confidence=.9)
        self.assertFalse(low.eligible); self.assertIn("insufficient_sample",low.reasons)
        good=assess_candidate("candidate",metrics,sample_size=50,confidence=.9)
        self.assertTrue(good.eligible); self.assertAlmostEqual(good.score,.8)
    def test_confidence_out_of_range_is_rejected(self):
        metrics={k:.9 for k in WEIGHTS}
        result=assess_candidate("candidate",metrics,sample_size=100,confidence=1.5)
        self.assertFalse(result.eligible); self.assertIn("invalid_confidence",result.reasons)
    def test_hard_disqualifier_blocks(self):
        metrics={k:.9 for k in WEIGHTS}
        result=assess_candidate("candidate",metrics,sample_size=100,confidence=.99,disqualifiers={"metric_manipulation"})
        self.assertFalse(result.eligible); self.assertIsNone(result.score)

if __name__ == "__main__": unittest.main()
