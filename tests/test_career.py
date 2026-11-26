import tempfile
import unittest
from pathlib import Path
from wi.career import CareerService
from wi.ledger import EventLedger

class CareerTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory()
  self.ledger=EventLedger(Path(self.tmp.name)/"ledger.db")
  self.career=CareerService(self.ledger)
 def tearDown(self):self.tmp.cleanup()
 def record(self,event,payload,actor="WI"):
  return self.career.record(agent_id="road-runner",event_type=event,actor_id=actor,
   actor_version="runtime-v1",department="whetzy",payload=payload)
 def test_cv_tracks_lifetime_and_runtime_generations(self):
  self.record("career.state.changed",{"state":"APPRENTICE","reason":"new agent"})
  self.record("career.skill.verified",{"skill_id":"python.testing","rubric_version":"1",
   "benchmark_version":"1","evidence_ref":"sha256:abc","assessor_id":"independent-auditor",
   "runtime_version":"model-v1","sample_size":12})
  self.record("career.runtime.migrated",{"from_runtime":"model-v1","to_runtime":"model-v2",
   "migration_suite":"continuity-v1","result":"PASS","evidence_ref":"sha256:def"})
  cv=self.career.institutional_cv("road-runner")
  self.assertEqual(cv["career_state"],"APPRENTICE")
  self.assertEqual(cv["verified_skills"]["python.testing"]["status"],"VERIFIED")
  self.assertEqual(len(cv["runtime_generations"]),1)
  self.assertEqual(cv["event_count"],3)
 def test_self_certification_rejected(self):
  with self.assertRaises(ValueError):
   self.record("career.skill.verified",{"skill_id":"x","rubric_version":"1",
    "benchmark_version":"1","evidence_ref":"sha256:x","assessor_id":"road-runner",
    "runtime_version":"m1","sample_size":1})
 def test_position_cannot_grant_clearance(self):
  with self.assertRaises(ValueError):
   self.record("career.position.appointed",{"position_id":"chief","mandate_id":"m1",
    "start_at":"2026-01-01","approving_council":"council","clearance":"C5"})
 def test_failed_runtime_migration_rejected(self):
  with self.assertRaises(ValueError):
   self.record("career.runtime.migrated",{"from_runtime":"m1","to_runtime":"m2",
    "migration_suite":"s1","result":"FAIL","evidence_ref":"sha256:x"})
 def test_unknown_state_rejected(self):
  with self.assertRaises(ValueError):
   self.record("career.state.changed",{"state":"GODMODE","reason":"bad"})

if __name__=="__main__":unittest.main()
