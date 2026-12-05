import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, SessionAuthority, RuntimeDenied
from wi.runtime_key_rotation import RuntimeKeyRotationCoordinator, RuntimeKeyRotationUnavailable


class FakeSecretManager:
    def __init__(self):
        self.active = "v1"
        self.staged = None
        self.stage_calls = 0
    def stage_rotation(self):
        self.stage_calls += 1
        self.staged = ("v2", b"z" * 32)
        return self.staged
    def activate_version(self, version):
        self.active = version
    def rollback_activation(self, version):
        self.active = "v1"


class FakeProcessManager:
    def __init__(self):
        self.calls = []
    def request_restart(self, *, reason_code, timeout_seconds):
        self.calls.append((reason_code, timeout_seconds))
        return {"accepted": True, "manager": "test-adapter"}


class FlakyProcessManager:
    def __init__(self):
        self.calls = 0
    def request_restart(self, *, reason_code, timeout_seconds):
        self.calls += 1
        return {"accepted": self.calls > 1, "manager": "flaky-test"}


class RuntimeKeyRotationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.owner_sessions = OwnerSessionAuthority(b"o" * 32, self.db,
            owner_id="owner", ttl_seconds=300)
        self.runtime_sessions = SessionAuthority(b"x" * 32,
            [AgentPrincipal("agent-a","v1",("research",),("research",))],
            database=self.db)
        self.old_token = self.runtime_sessions.issue("agent-a")

    def tearDown(self):
        self.tmp.cleanup()

    def test_key_rotation_rejects_split_authority_databases(self):
        other_db = Path(self.tmp.name) / "owner-auth.sqlite3"
        other_owner = OwnerSessionAuthority(b"q" * 32, other_db,
            owner_id="owner", ttl_seconds=300)
        with self.assertRaisesRegex(ValueError, "must share one SQLite database"):
            RuntimeKeyRotationCoordinator(self.db,self.ledger,
                owner_sessions=other_owner,runtime_sessions=self.runtime_sessions,
                owner_id="owner",secret_manager=FakeSecretManager(),
                process_manager=FakeProcessManager())

    def test_missing_adapters_fail_closed(self):
        coordinator = RuntimeKeyRotationCoordinator(self.db,self.ledger,
            owner_sessions=self.owner_sessions,runtime_sessions=self.runtime_sessions,
            owner_id="owner")
        with self.assertRaises(RuntimeKeyRotationUnavailable):
            coordinator.rotate(owner_session=self.owner_sessions.issue(),
                operation_id="rotation-01")

    def test_owner_rotation_revokes_old_sessions_and_requests_restart(self):
        secret_manager = FakeSecretManager()
        process_manager = FakeProcessManager()
        coordinator = RuntimeKeyRotationCoordinator(self.db,self.ledger,
            owner_sessions=self.owner_sessions,runtime_sessions=self.runtime_sessions,
            owner_id="owner",secret_manager=secret_manager,process_manager=process_manager)
        result = coordinator.rotate(owner_session=self.owner_sessions.issue(),
            operation_id="rotation-02",timeout_seconds=60)
        self.assertEqual(result["status"],"RESTART_REQUESTED")
        self.assertEqual(secret_manager.active,"v2")
        self.assertEqual(process_manager.calls,[("runtime_signing_key_rotated",60)])
        with self.assertRaises(RuntimeDenied):
            self.runtime_sessions.verify(self.old_token)
        # Rotation invalidates the old host object; a restarted authority must
        # load the newly activated key before issuing fresh sessions.
        with self.assertRaises(RuntimeDenied):
            self.runtime_sessions.issue("agent-a")
        current = SessionAuthority(b"z" * 32,
            [AgentPrincipal("agent-a","v1",("research",),("research",))],
            database=self.db)
        fresh = current.issue("agent-a")
        self.assertEqual(current.verify(fresh)[1].agent_id, "agent-a")
        with sqlite3.connect(self.db) as db:
            events=db.execute("SELECT payload_json FROM ledger_events WHERE event_type LIKE 'runtime.key_rotation.%'").fetchall()
        self.assertTrue(events)
        self.assertTrue(all("z" * 32 not in row[0] for row in events))
        payloads=[json.loads(row[0]) for row in events]
        self.assertTrue(all(payload.get("secret_material_logged") is not True for payload in payloads))

    def test_pending_restart_can_be_retried_without_rotating_key_again(self):
        secret_manager = FakeSecretManager()
        process_manager = FlakyProcessManager()
        coordinator = RuntimeKeyRotationCoordinator(self.db,self.ledger,
            owner_sessions=self.owner_sessions,runtime_sessions=self.runtime_sessions,
            owner_id="owner",secret_manager=secret_manager,process_manager=process_manager)
        first = coordinator.rotate(owner_session=self.owner_sessions.issue(),
            operation_id="rotation-retry",timeout_seconds=30)
        self.assertEqual(first["status"],"RESTART_PENDING")
        second = coordinator.retry_pending_restart(owner_session=self.owner_sessions.issue(),
            operation_id="rotation-retry",timeout_seconds=30)
        self.assertEqual(second["status"],"RESTART_REQUESTED")
        third = coordinator.retry_pending_restart(owner_session=self.owner_sessions.issue(),
            operation_id="rotation-retry",timeout_seconds=30)
        self.assertEqual(third["status"],"RESTART_REQUESTED")
        self.assertEqual(process_manager.calls,2)
        self.assertEqual(secret_manager.active,"v2")

    def test_duplicate_operation_id_is_rejected_before_second_secret_stage(self):
        secret_manager = FakeSecretManager()
        coordinator = RuntimeKeyRotationCoordinator(self.db,self.ledger,
            owner_sessions=self.owner_sessions,runtime_sessions=self.runtime_sessions,
            owner_id="owner",secret_manager=secret_manager,
            process_manager=FakeProcessManager())
        coordinator.rotate(owner_session=self.owner_sessions.issue(),
            operation_id="rotation-once")
        with self.assertRaisesRegex(ValueError, "single-use"):
            coordinator.rotate(owner_session=self.owner_sessions.issue(),
                operation_id="rotation-once")
        self.assertEqual(secret_manager.stage_calls, 1)
        with sqlite3.connect(self.db) as db:
            row = db.execute(
                "SELECT status,secret_version FROM runtime_key_rotation_operations WHERE operation_id=?",
                ("rotation-once",),
            ).fetchone()
        self.assertEqual(row, ("RESTART_REQUESTED", "v2"))

    def test_secret_stage_failure_is_durably_recorded(self):
        class FailingSecretManager(FakeSecretManager):
            def stage_rotation(self):
                self.stage_calls += 1
                raise TimeoutError("secret manager unavailable")
        coordinator = RuntimeKeyRotationCoordinator(self.db,self.ledger,
            owner_sessions=self.owner_sessions,runtime_sessions=self.runtime_sessions,
            owner_id="owner",secret_manager=FailingSecretManager(),
            process_manager=FakeProcessManager())
        with self.assertRaises(TimeoutError):
            coordinator.rotate(owner_session=self.owner_sessions.issue(),
                operation_id="rotation-stage-failure")
        with sqlite3.connect(self.db) as db:
            row = db.execute(
                "SELECT status,secret_version FROM runtime_key_rotation_operations WHERE operation_id=?",
                ("rotation-stage-failure",),
            ).fetchone()
        self.assertEqual(row, ("STAGE_OUTCOME_UNCERTAIN", "PENDING"))
        event = self.ledger.list_events(aggregate_id="rotation-stage-failure")
        self.assertIn("runtime.key_rotation.stage_outcome_uncertain", [item.event_type for item in event])
        reconciled = coordinator.reconcile_interrupted_stage(
            owner_session=self.owner_sessions.issue(),operation_id="rotation-stage-failure",
            observed_outcome="UNKNOWN",evidence_refs=["secret-manager:stage-timeout"])
        self.assertEqual(reconciled["status"],"STAGE_OUTCOME_UNCERTAIN")

    def test_activation_failure_is_persisted_without_claiming_rotation(self):
        class FailingActivationSecretManager(FakeSecretManager):
            def activate_version(self, version):
                raise TimeoutError("secret activation failed")
        coordinator = RuntimeKeyRotationCoordinator(self.db,self.ledger,
            owner_sessions=self.owner_sessions,runtime_sessions=self.runtime_sessions,
            owner_id="owner",secret_manager=FailingActivationSecretManager(),
            process_manager=FakeProcessManager())
        with self.assertRaises(TimeoutError):
            coordinator.rotate(owner_session=self.owner_sessions.issue(),
                operation_id="rotation-activation-failure")
        with sqlite3.connect(self.db) as db:
            status = db.execute(
                "SELECT status FROM runtime_key_rotation_operations WHERE operation_id=?",
                ("rotation-activation-failure",),
            ).fetchone()[0]
        self.assertEqual(status, "ACTIVATION_OUTCOME_UNCERTAIN")
        self.assertEqual(self.runtime_sessions.verify(self.old_token)[1].agent_id, "agent-a")
        reconciled = coordinator.reconcile_interrupted_activation(
            owner_session=self.owner_sessions.issue(),operation_id="rotation-activation-failure",
            observed_outcome="UNKNOWN",evidence_refs=["secret-manager:activation-timeout"])
        self.assertEqual(reconciled["status"],"ACTIVATION_OUTCOME_UNCERTAIN")

    def test_failed_rollback_requires_owner_intervention(self):
        from unittest.mock import patch
        class RollbackFailingSecretManager(FakeSecretManager):
            def rollback_activation(self, version):
                raise RuntimeError("secret manager rollback unavailable")
        coordinator = RuntimeKeyRotationCoordinator(self.db,self.ledger,
            owner_sessions=self.owner_sessions,runtime_sessions=self.runtime_sessions,
            owner_id="owner",secret_manager=RollbackFailingSecretManager(),
            process_manager=FakeProcessManager())
        with patch.object(self.runtime_sessions, "rotate_secret",
                          side_effect=RuntimeError("runtime key persistence failed")):
            with self.assertRaises(RuntimeError):
                coordinator.rotate(owner_session=self.owner_sessions.issue(),
                    operation_id="rotation-rollback-failure")
        with sqlite3.connect(self.db) as db:
            status = db.execute(
                "SELECT status FROM runtime_key_rotation_operations WHERE operation_id=?",
                ("rotation-rollback-failure",),
            ).fetchone()[0]
        self.assertEqual(status, "OWNER_INTERVENTION_REQUIRED")
        self.assertIn("runtime.key_rotation.rollback_failed", [
            event.event_type for event in self.ledger.list_events(
                aggregate_id="rotation-rollback-failure")
        ])

    def test_interrupted_restart_unknown_outcome_is_held_without_automatic_replay(self):
        coordinator = RuntimeKeyRotationCoordinator(self.db,self.ledger,
            owner_sessions=self.owner_sessions,runtime_sessions=self.runtime_sessions,
            owner_id="owner",secret_manager=FakeSecretManager(),
            process_manager=FakeProcessManager())
        coordinator.rotate(owner_session=self.owner_sessions.issue(),
            operation_id="rotation-interrupted")
        with sqlite3.connect(self.db) as db:
            db.execute("""UPDATE runtime_key_rotation_operations
                SET status='RESTARTING',restart_result_json=NULL
                WHERE operation_id='rotation-interrupted'""")
        evidence = ["process-manager:status-unavailable"]
        result = coordinator.reconcile_interrupted_restart(
            owner_session=self.owner_sessions.issue(),operation_id="rotation-interrupted",
            observed_outcome="UNKNOWN",evidence_refs=evidence)
        self.assertEqual(result["status"],"RESTART_OUTCOME_UNCERTAIN")
        self.assertFalse(result["automatic_retry"])
        replay = coordinator.reconcile_interrupted_restart(
            owner_session=self.owner_sessions.issue(),operation_id="rotation-interrupted",
            observed_outcome="UNKNOWN",evidence_refs=evidence)
        self.assertTrue(replay["idempotent_replay"])
        with self.assertRaises(ValueError):
            coordinator.retry_pending_restart(owner_session=self.owner_sessions.issue(),
                operation_id="rotation-interrupted")
        self.assertIn("runtime.key_rotation.restart_reconciled", [
            event.event_type for event in self.ledger.list_events(
                aggregate_id="rotation-interrupted")
        ])


    def test_interrupted_stage_unknown_outcome_is_not_replayed(self):
        coordinator = RuntimeKeyRotationCoordinator(self.db,self.ledger,
            owner_sessions=self.owner_sessions,runtime_sessions=self.runtime_sessions,
            owner_id="owner",secret_manager=FakeSecretManager(),
            process_manager=FakeProcessManager())
        with sqlite3.connect(self.db) as db:
            db.execute("""INSERT INTO runtime_key_rotation_operations
                (operation_id,secret_version,status,created_at,completed_at,
                 revoked_session_count,restart_result_json)
                VALUES('rotation-stage-interrupted','PENDING','STAGING','2026-11-29T00:00:00Z',NULL,NULL,NULL)""")
        evidence=["secret-manager:lookup-timeout"]
        result=coordinator.reconcile_interrupted_stage(owner_session=self.owner_sessions.issue(),
            operation_id="rotation-stage-interrupted",observed_outcome="UNKNOWN",
            evidence_refs=evidence)
        self.assertEqual(result["status"],"STAGE_OUTCOME_UNCERTAIN")
        replay=coordinator.reconcile_interrupted_stage(owner_session=self.owner_sessions.issue(),
            operation_id="rotation-stage-interrupted",observed_outcome="UNKNOWN",
            evidence_refs=evidence)
        self.assertTrue(replay["idempotent_replay"])
        with self.assertRaises(ValueError):
            coordinator.rotate(owner_session=self.owner_sessions.issue(),
                operation_id="rotation-stage-interrupted")
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_found_staged_secret_requires_manual_recovery_and_never_activates(self):
        secret_manager=FakeSecretManager()
        coordinator=RuntimeKeyRotationCoordinator(self.db,self.ledger,
            owner_sessions=self.owner_sessions,runtime_sessions=self.runtime_sessions,
            owner_id="owner",secret_manager=secret_manager,
            process_manager=FakeProcessManager())
        with sqlite3.connect(self.db) as db:
            db.execute("""INSERT INTO runtime_key_rotation_operations
                (operation_id,secret_version,status,created_at,completed_at,
                 revoked_session_count,restart_result_json)
                VALUES('rotation-stage-found','PENDING','STAGING','2026-11-29T00:00:00Z',NULL,NULL,NULL)""")
        result=coordinator.reconcile_interrupted_stage(owner_session=self.owner_sessions.issue(),
            operation_id="rotation-stage-found",observed_outcome="FOUND",
            secret_version="v-staged-orphan",evidence_refs=["secret-manager:version:v-staged-orphan"])
        self.assertEqual(result["status"],"STAGED_SECRET_RECOVERY_REQUIRED")
        self.assertEqual(secret_manager.active,"v1")
        self.assertEqual(secret_manager.stage_calls,0)
        with sqlite3.connect(self.db) as db:
            row=db.execute("SELECT secret_version,status FROM runtime_key_rotation_operations "
                "WHERE operation_id='rotation-stage-found'").fetchone()
        self.assertEqual(row,("v-staged-orphan","STAGED_SECRET_RECOVERY_REQUIRED"))

    def test_stage_reconciliation_requires_owner_and_evidence(self):
        coordinator=RuntimeKeyRotationCoordinator(self.db,self.ledger,
            owner_sessions=self.owner_sessions,runtime_sessions=self.runtime_sessions,
            owner_id="canonical",secret_manager=FakeSecretManager(),
            process_manager=FakeProcessManager())
        with sqlite3.connect(self.db) as db:
            db.execute("""INSERT INTO runtime_key_rotation_operations
                (operation_id,secret_version,status,created_at,completed_at,
                 revoked_session_count,restart_result_json)
                VALUES('rotation-stage-owner','PENDING','STAGING','2026-11-29T00:00:00Z',NULL,NULL,NULL)""")
        with self.assertRaises(PermissionError):
            coordinator.reconcile_interrupted_stage(owner_session=self.owner_sessions.issue(),
                operation_id="rotation-stage-owner",observed_outcome="NOT_FOUND",
                evidence_refs=["secret-manager:lookup"])
        with self.assertRaises(ValueError):
            coordinator.reconcile_interrupted_stage(owner_session=self.owner_sessions.issue(),
                operation_id="rotation-stage-owner",observed_outcome="NOT_FOUND",
                evidence_refs=[])


    def test_interrupted_activation_unknown_outcome_is_held_without_replay(self):
        coordinator=RuntimeKeyRotationCoordinator(self.db,self.ledger,
            owner_sessions=self.owner_sessions,runtime_sessions=self.runtime_sessions,
            owner_id="owner",secret_manager=FakeSecretManager(),
            process_manager=FakeProcessManager())
        with sqlite3.connect(self.db) as db:
            db.execute("""INSERT INTO runtime_key_rotation_operations
                (operation_id,secret_version,status,created_at,completed_at,
                 revoked_session_count,restart_result_json)
                VALUES('rotation-activation-interrupted','v2','ACTIVATING',
                '2026-11-29T00:00:00Z',NULL,NULL,NULL)""")
        evidence=["secret-manager:activation-status-unknown"]
        result=coordinator.reconcile_interrupted_activation(
            owner_session=self.owner_sessions.issue(),operation_id="rotation-activation-interrupted",
            observed_outcome="UNKNOWN",evidence_refs=evidence)
        self.assertEqual(result["status"],"ACTIVATION_OUTCOME_UNCERTAIN")
        replay=coordinator.reconcile_interrupted_activation(
            owner_session=self.owner_sessions.issue(),operation_id="rotation-activation-interrupted",
            observed_outcome="UNKNOWN",evidence_refs=evidence)
        self.assertTrue(replay["idempotent_replay"])
        with self.assertRaises(ValueError):
            coordinator.retry_pending_restart(owner_session=self.owner_sessions.issue(),
                operation_id="rotation-activation-interrupted")

    def test_confirmed_activation_requires_recovery_not_automatic_key_sync(self):
        coordinator=RuntimeKeyRotationCoordinator(self.db,self.ledger,
            owner_sessions=self.owner_sessions,runtime_sessions=self.runtime_sessions,
            owner_id="owner",secret_manager=FakeSecretManager(),
            process_manager=FakeProcessManager())
        with sqlite3.connect(self.db) as db:
            db.execute("""INSERT INTO runtime_key_rotation_operations
                (operation_id,secret_version,status,created_at,completed_at,
                 revoked_session_count,restart_result_json)
                VALUES('rotation-activation-found','v2','ACTIVATING',
                '2026-11-29T00:00:00Z',NULL,NULL,NULL)""")
        result=coordinator.reconcile_interrupted_activation(
            owner_session=self.owner_sessions.issue(),operation_id="rotation-activation-found",
            observed_outcome="ACTIVATED",evidence_refs=["secret-manager:active:v2"])
        self.assertEqual(result["status"],"ACTIVATION_CONFIRMED_ACTIVE_REQUIRES_RECOVERY")
        self.assertEqual(self.runtime_sessions.verify(self.old_token)[1].agent_id,"agent-a")
        with self.assertRaises(ValueError):
            coordinator.retry_pending_restart(owner_session=self.owner_sessions.issue(),
                operation_id="rotation-activation-found")

    def test_activation_reconciliation_rejects_noncanonical_owner(self):
        coordinator=RuntimeKeyRotationCoordinator(self.db,self.ledger,
            owner_sessions=self.owner_sessions,runtime_sessions=self.runtime_sessions,
            owner_id="canonical",secret_manager=FakeSecretManager(),
            process_manager=FakeProcessManager())
        with sqlite3.connect(self.db) as db:
            db.execute("""INSERT INTO runtime_key_rotation_operations
                (operation_id,secret_version,status,created_at,completed_at,
                 revoked_session_count,restart_result_json)
                VALUES('rotation-activation-owner','v2','ACTIVATING',
                '2026-11-29T00:00:00Z',NULL,NULL,NULL)""")
        with self.assertRaises(PermissionError):
            coordinator.reconcile_interrupted_activation(
                owner_session=self.owner_sessions.issue(),operation_id="rotation-activation-owner",
                observed_outcome="NOT_ACTIVATED",evidence_refs=["secret-manager:status"])


    def test_restart_transport_error_is_uncertain_and_cannot_be_retried(self):
        class LostResponseProcessManager:
            def request_restart(self, *, reason_code, timeout_seconds):
                raise TimeoutError("request may have reached process manager")
        coordinator=RuntimeKeyRotationCoordinator(self.db,self.ledger,
            owner_sessions=self.owner_sessions,runtime_sessions=self.runtime_sessions,
            owner_id="owner",secret_manager=FakeSecretManager(),
            process_manager=LostResponseProcessManager())
        result=coordinator.rotate(owner_session=self.owner_sessions.issue(),
            operation_id="rotation-restart-lost-response")
        self.assertEqual(result["status"],"RESTART_OUTCOME_UNCERTAIN")
        with self.assertRaises(ValueError):
            coordinator.retry_pending_restart(owner_session=self.owner_sessions.issue(),
                operation_id="rotation-restart-lost-response")
        reconciled=coordinator.reconcile_interrupted_restart(
            owner_session=self.owner_sessions.issue(),operation_id="rotation-restart-lost-response",
            observed_outcome="UNKNOWN",evidence_refs=["process-manager:request-timeout"])
        self.assertEqual(reconciled["status"],"RESTART_OUTCOME_UNCERTAIN")
        self.assertFalse(reconciled["automatic_retry"])
        with sqlite3.connect(self.db) as db:
            persisted=json.loads(db.execute(
                "SELECT restart_result_json FROM runtime_key_rotation_operations WHERE operation_id=?",
                ("rotation-restart-lost-response",),
            ).fetchone()[0])
        self.assertIsNone(persisted["accepted"])

    def test_retry_transport_error_becomes_uncertain_not_pending(self):
        class FirstDeclinesThenLosesResponse:
            def __init__(self): self.calls=0
            def request_restart(self, *, reason_code, timeout_seconds):
                self.calls+=1
                if self.calls==1: return {"accepted":False,"manager":"test"}
                raise TimeoutError("restart may have been accepted")
        manager=FirstDeclinesThenLosesResponse()
        coordinator=RuntimeKeyRotationCoordinator(self.db,self.ledger,
            owner_sessions=self.owner_sessions,runtime_sessions=self.runtime_sessions,
            owner_id="owner",secret_manager=FakeSecretManager(),process_manager=manager)
        first=coordinator.rotate(owner_session=self.owner_sessions.issue(),
            operation_id="rotation-retry-uncertain")
        self.assertEqual(first["status"],"RESTART_PENDING")
        second=coordinator.retry_pending_restart(owner_session=self.owner_sessions.issue(),
            operation_id="rotation-retry-uncertain")
        self.assertEqual(second["status"],"RESTART_OUTCOME_UNCERTAIN")
        with self.assertRaises(ValueError):
            coordinator.retry_pending_restart(owner_session=self.owner_sessions.issue(),
                operation_id="rotation-retry-uncertain")
        reconciled=coordinator.reconcile_interrupted_restart(
            owner_session=self.owner_sessions.issue(),operation_id="rotation-retry-uncertain",
            observed_outcome="UNKNOWN",evidence_refs=["process-manager:retry-timeout"])
        self.assertEqual(reconciled["status"],"RESTART_OUTCOME_UNCERTAIN")

    def test_wrong_owner_cannot_rotate(self):
        coordinator = RuntimeKeyRotationCoordinator(self.db,self.ledger,
            owner_sessions=self.owner_sessions,runtime_sessions=self.runtime_sessions,
            owner_id="canonical",secret_manager=FakeSecretManager(),
            process_manager=FakeProcessManager())
        with self.assertRaises(PermissionError):
            coordinator.rotate(owner_session=self.owner_sessions.issue(),
                operation_id="rotation-03")


if __name__ == "__main__":
    unittest.main()
