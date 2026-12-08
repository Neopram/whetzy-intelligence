"""Regression contracts for authenticated immutable agent profiles."""
from __future__ import annotations
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority
from wi.profiles import ProfileStore
from wi.runtime import AgentPrincipal,SessionAuthority

class ProfileStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.db=Path(self.temp.name)/"wi.sqlite3"
        self.ledger=EventLedger(self.db)
        self.owner_sessions=OwnerSessionAuthority(b"profile-store-owner-secret-32bytes",self.db,owner_id="FGT",ttl_seconds=300)
        self.owner_token=self.owner_sessions.issue()
        self.principals=[
            AgentPrincipal("road-runner","runtime-1",("CORE",),("research",),True),
            AgentPrincipal("bugs-bunny","runtime-1",("CORE",),("review",),True)]
        self.runtime_sessions=SessionAuthority(b"profile-store-runtime-secret-32bytes",self.principals,self.db,ttl_seconds=300)
        self.store=ProfileStore(self.db,self.ledger,owner_sessions=self.owner_sessions,runtime_sessions=self.runtime_sessions)
        self.store.create(agent_id="road-runner",display_name="Road Runner",department="CORE",
            role="Research agent",runtime_version="runtime-1",metadata={"team":"research"})
    def tearDown(self):self.temp.cleanup()
    def _revoke_after_preflight(self, authority, token, revoke):
        original=authority.verify
        revoked=False
        def verify(value,*,_connection=None):
            nonlocal revoked
            identity=original(value,_connection=_connection)
            if value==token and _connection is None and not revoked:
                revoked=True
                revoke(value)
            return identity
        return verify
    def test_unassigned_runtime_version_is_a_dormant_profile_state(self):
        profile=self.store.create(agent_id="candidate",display_name="Candidate",department="CORE",
            role="Unassigned candidate",runtime_version="unassigned")
        self.assertEqual(profile.runtime_version,"unassigned")
        self.assertEqual(profile.profile_version,1)

    def test_profile_versions_are_immutable_and_lineage_is_preserved(self):
        updated=self.store.assign_runtime_version_authenticated(agent_id="road-runner",
            expected_runtime_version="runtime-1",new_runtime_version="runtime-2",
            owner_token=self.owner_token,approval_ref="governance:resolution:1")
        self.assertEqual(updated.profile_version,2)
        with sqlite3.connect(self.db) as db:
            row=db.execute("SELECT parent_profile_version,change_kind,approval_ref FROM agent_profiles WHERE agent_id='road-runner' AND profile_version=2").fetchone()
            self.assertEqual(row,(1,"RUNTIME_VERSION_ASSIGNMENT","governance:resolution:1"))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE agent_profiles SET role='changed' WHERE agent_id='road-runner'")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM agent_profiles WHERE agent_id='road-runner'")
    def test_only_independent_authenticated_agent_can_add_observation(self):
        token=self.runtime_sessions.issue("bugs-bunny")
        observed=self.store.add_observation_authenticated(agent_id="road-runner",
            dimension="epistemic_humility",value=0.8,sample_size=4,confidence=0.75,
            evaluator_token=token,evidence_ref="assessment:independent:1")
        self.assertEqual(observed.profile_version,2)
        self.assertEqual(observed.observed_dimensions["epistemic_humility"]["evaluator"],"bugs-bunny")
        self.assertTrue(observed.observed_dimensions["epistemic_humility"]["source_event_ids"])
    def test_self_assessment_and_legacy_identity_strings_are_denied(self):
        token=self.runtime_sessions.issue("road-runner")
        with self.assertRaises(PermissionError):
            self.store.add_observation_authenticated(agent_id="road-runner",dimension="calibration",
                value=0.9,sample_size=5,confidence=0.9,evaluator_token=token,evidence_ref="self")
        with self.assertRaises(PermissionError):
            self.store.assign_runtime_version(agent_id="road-runner",expected_runtime_version="runtime-1",
                new_runtime_version="runtime-2",actor_id="FGT",owner_id="FGT",approval_ref="fake")
        with self.assertRaises(PermissionError):
            self.store.set_metadata(agent_id="road-runner",metadata={"team":"new"},actor_id="FGT")
    def test_profile_metadata_cannot_grant_permissions_or_clearance(self):
        with self.assertRaises(ValueError):
            self.store.set_metadata_authenticated(agent_id="road-runner",
                metadata={"permissions":["admin"]},owner_token=self.owner_token)
        updated=self.store.set_metadata_authenticated(agent_id="road-runner",
            metadata={"team":"research","mentor":"bugs-bunny"},owner_token=self.owner_token)
        self.assertEqual(updated.metadata_version,2)
    def test_revoked_owner_and_runtime_sessions_are_rejected(self):
        self.owner_sessions.revoke(self.owner_token)
        with self.assertRaises(PermissionError):
            self.store.assign_runtime_version_authenticated(agent_id="road-runner",
                expected_runtime_version="runtime-1",new_runtime_version="runtime-2",
                owner_token=self.owner_token,approval_ref="resolution:2")
        token=self.runtime_sessions.issue("bugs-bunny")
        self.runtime_sessions.revoke_session(token)
        with self.assertRaises(Exception):
            self.store.add_observation_authenticated(agent_id="road-runner",dimension="curiosity",
                value=0.5,sample_size=3,confidence=0.5,evaluator_token=token,evidence_ref="revoked")
    def test_owner_revocation_after_preflight_cannot_commit_profile_mutations(self):
        metadata_token=self.owner_sessions.issue()
        with patch.object(self.owner_sessions,"verify",
                side_effect=self._revoke_after_preflight(self.owner_sessions,metadata_token,self.owner_sessions.revoke)):
            with self.assertRaises(PermissionError):
                self.store.set_metadata_authenticated(agent_id="road-runner",
                    metadata={"team":"revoked-change"},owner_token=metadata_token)
        self.assertEqual(self.store.get("road-runner").metadata,{"team":"research"})

        assignment_token=self.owner_sessions.issue()
        with patch.object(self.owner_sessions,"verify",
                side_effect=self._revoke_after_preflight(self.owner_sessions,assignment_token,self.owner_sessions.revoke)):
            with self.assertRaises(PermissionError):
                self.store.assign_runtime_version_authenticated(agent_id="road-runner",
                    expected_runtime_version="runtime-1",new_runtime_version="runtime-2",
                    owner_token=assignment_token,approval_ref="resolution:revoked")
        self.assertEqual(self.store.get("road-runner").runtime_version,"runtime-1")

    def test_evaluator_revocation_after_preflight_cannot_commit_profile_observation(self):
        token=self.runtime_sessions.issue("bugs-bunny")
        with patch.object(self.runtime_sessions,"verify",
                side_effect=self._revoke_after_preflight(self.runtime_sessions,token,self.runtime_sessions.revoke_session)):
            with self.assertRaises(PermissionError):
                self.store.add_observation_authenticated(agent_id="road-runner",
                    dimension="curiosity",value=0.8,sample_size=4,confidence=0.75,
                    evaluator_token=token,evidence_ref="assessment:revoked")
        profile=self.store.get("road-runner")
        self.assertEqual(profile.profile_version,1)
        self.assertEqual(profile.observed_dimensions["curiosity"]["status"],"UNKNOWN")

    def test_metadata_versions_are_append_only(self):
        with sqlite3.connect(self.db) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE agent_profile_metadata SET metadata_json='{}' WHERE agent_id='road-runner'")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM agent_profile_metadata WHERE agent_id='road-runner'")

if __name__=="__main__":unittest.main()
