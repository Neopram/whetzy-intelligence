import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from wi.ledger import EventLedger
from wi.missions import MissionStore
from wi.scheduler import TaskScheduler
from wi.schedule_registry import ScheduleRegistry, SchedulePoller
from wi.owner_auth import OwnerAuthenticationError, OwnerSessionAuthority


class ScheduleRegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "wi.sqlite3"
        self.ledger = EventLedger(self.db)
        self.registry = ScheduleRegistry(self.db, self.ledger)

    def tearDown(self):
        self.tmp.cleanup()

    def test_daily_occurrence_is_timezone_aware_and_deduplicated(self):
        self.registry.register_daily(schedule_id="daily", owner_id="FGT",
            department="operations", local_time="09:30",
            timezone_name="Europe/Athens", misfire_policy="SKIP")
        now = datetime(2026, 11, 24, 9, 0, tzinfo=timezone.utc)
        first = self.registry.materialize_due(now=now)
        second = self.registry.materialize_due(now=now)
        self.assertEqual(len(first), 1)
        self.assertEqual(second, [])
        self.assertEqual(first[0]["scheduled_local"], "2026-11-24T09:30")
        # Wall-clock time remains the configured Athens local time; UTC conversion
        # applies the zone offset separately (winter time is UTC+02:00).
        self.assertEqual(first[0]["scheduled_utc"], "2026-11-24T07:30:00Z")

    def test_skip_policy_does_not_replay_missed_days(self):
        self.registry.register_daily(schedule_id="skip", owner_id="FGT",
            department="operations", local_time="09:00",
            timezone_name="UTC", misfire_policy="SKIP")
        now = datetime(2026, 11, 24, 12, 0, tzinfo=timezone.utc)
        self.assertEqual(len(self.registry.materialize_due(now=now)), 1)

    def test_catch_up_once_coalesces_backlog(self):
        self.registry.register_daily(schedule_id="catchup", owner_id="FGT",
            department="operations", local_time="09:00",
            timezone_name="UTC", misfire_policy="CATCH_UP_ONCE")
        now = datetime(2026, 11, 24, 12, 0, tzinfo=timezone.utc)
        rows = self.registry.materialize_due(now=now, max_lookback_days=5)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["scheduled_local"], "2026-11-24T09:00")

    def test_nonexistent_dst_wall_time_is_not_materialized(self):
        self.registry.register_daily(schedule_id="dst", owner_id="FGT",
            department="operations", local_time="03:30",
            timezone_name="Europe/Athens", misfire_policy="SKIP")
        now = datetime(2026, 3, 29, 5, 0, tzinfo=timezone.utc)
        self.assertEqual(self.registry.materialize_due(now=now), [])

    def test_dispatch_requires_queued_mission_and_is_idempotent(self):
        missions = MissionStore(self.db, self.ledger, owner_id="FGT")
        missions.create(mission_id="mission-1", title="Approved scheduled work",
            department="operations", acceptance=["independent review"],
            created_by="FGT", owner_approval_required=False)
        missions.transition("mission-1", "PLANNED", actor_id="FGT")
        missions.transition("mission-1", "QUEUED", actor_id="FGT")
        scheduler = TaskScheduler(self.db, self.ledger, missions, owner_id="FGT")
        registry = ScheduleRegistry(self.db, self.ledger, missions=missions, scheduler=scheduler)
        registry.register_daily(schedule_id="dispatch", owner_id="FGT",
            department="operations", local_time="09:00", timezone_name="UTC")
        occurrence = registry.materialize_due(
            now=datetime(2026, 11, 24, 10, 0, tzinfo=timezone.utc))[0]
        kwargs = dict(owner_id="FGT", occurrence_id=occurrence["occurrence_id"],
            mission_id="mission-1", title="Scheduled task", assigned_agent_id="agent-a",
            required_skill="operations", payload={"objective":"perform approved work","compartment":"OPERATIONS","risk_level":"R1","data_class":"PUBLIC"})
        first = registry.dispatch_occurrence(**kwargs)
        second = registry.dispatch_occurrence(**kwargs)
        self.assertEqual(first["task_id"], second["task_id"])
        self.assertEqual(second["mission_id"], "mission-1")
        self.assertEqual(second["status"], "QUEUED")

    def test_dispatch_rejects_unqueued_mission(self):
        missions = MissionStore(self.db, self.ledger, owner_id="FGT")
        missions.create(mission_id="mission-draft", title="Draft",
            department="operations", acceptance=["review"],
            created_by="FGT", owner_approval_required=False)
        scheduler = TaskScheduler(self.db, self.ledger, missions, owner_id="FGT")
        registry = ScheduleRegistry(self.db, self.ledger, missions=missions, scheduler=scheduler)
        registry.register_daily(schedule_id="dispatch-draft", owner_id="FGT",
            department="operations", local_time="09:00", timezone_name="UTC")
        occurrence = registry.materialize_due(
            now=datetime(2026, 11, 24, 10, 0, tzinfo=timezone.utc))[0]
        with self.assertRaises(PermissionError):
            registry.dispatch_occurrence(owner_id="FGT", occurrence_id=occurrence["occurrence_id"],
                mission_id="mission-draft", title="No", assigned_agent_id="agent-a",
                required_skill="operations", payload={})


    def test_schedule_poller_enforces_durable_minimum_interval(self):
        self.registry.register_daily(schedule_id="poll",owner_id="FGT",
            department="operations",local_time="09:00",timezone_name="UTC")
        poller=SchedulePoller(self.registry,min_interval_seconds=15,max_lookback_days=10)
        now=datetime(2026,11,25,10,0,tzinfo=timezone.utc)
        first=poller.poll_once(now=now)
        self.assertEqual(first["status"],"POLLED")
        self.assertEqual(len(first["materialized"]),1)
        second=poller.poll_once(now=now.replace(second=5))
        self.assertEqual(second["status"],"THROTTLED")
        self.assertGreaterEqual(second["retry_after_seconds"],10)
        third=poller.poll_once(now=now.replace(second=16))
        self.assertEqual(third["status"],"POLLED")
        self.assertEqual(third["materialized"],[])
        self.assertEqual(poller.status()["last_status"],"POLLED")

    def test_schedule_poller_recovers_idempotently_after_materialization_before_poll_commit(self):
        self.registry.register_daily(schedule_id="poll-crash",owner_id="FGT",
            department="operations",local_time="09:00",timezone_name="UTC")
        now=datetime(2026,11,25,10,0,tzinfo=timezone.utc)
        original=self.registry.materialize_due(now=now)
        poller=SchedulePoller(self.registry)
        recovered=poller.poll_once(now=now)
        self.assertEqual(len(original),1)
        self.assertEqual(recovered["materialized"],[])
        self.assertEqual(recovered["poller"]["last_materialized_count"],0)

    def test_schedule_poller_rejects_invalid_cadence_and_naive_clock(self):
        with self.assertRaises(ValueError):
            SchedulePoller(self.registry,min_interval_seconds=1)
        poller=SchedulePoller(self.registry)
        with self.assertRaises(ValueError):
            poller.poll_once(now=datetime(2026,11,25,10,0))


    def test_schedule_poller_has_explicit_single_use_cooperative_lifecycle(self):
        poller=SchedulePoller(self.registry,min_interval_seconds=5)
        self.assertEqual(poller.status()["supervisor"],"PREPARED")
        started=poller.start()
        self.assertIn(started["supervisor"],{"RUNNING","STOPPED"})
        poller.stop()
        self.assertTrue(poller.wait_stopped(timeout_seconds=2))
        self.assertEqual(poller.status()["supervisor"],"STOPPED")
        with self.assertRaises(RuntimeError):
            poller.start()

    def test_rejects_naive_now_and_invalid_timezone(self):
        with self.assertRaises(ValueError):
            self.registry.register_daily(schedule_id="bad", owner_id="FGT",
                department="operations", local_time="09:00",
                timezone_name="Mars/Olympus", misfire_policy="SKIP")
        with self.assertRaises(ValueError):
            self.registry.materialize_due(now=datetime(2026, 11, 24, 12, 0))


    def test_schedule_poller_persists_success_and_throttle_metrics(self):
        self.registry.register_daily(schedule_id="metrics", owner_id="FGT",
            department="operations", local_time="09:00", timezone_name="UTC")
        poller = SchedulePoller(self.registry, min_interval_seconds=15)
        now = datetime(2026, 11, 25, 10, 0, tzinfo=timezone.utc)
        poller.poll_once(now=now)
        poller.poll_once(now=now.replace(second=5))
        metrics = poller.status()["metrics"]
        self.assertEqual(metrics["poll_count"], 1)
        self.assertEqual(metrics["throttled_count"], 1)
        self.assertEqual(metrics["failure_count"], 0)
        self.assertEqual(metrics["total_materialized_count"], 1)
        self.assertGreaterEqual(metrics["last_duration_ms"], 0)
        self.assertGreaterEqual(metrics["max_duration_ms"], metrics["last_duration_ms"])

    def test_schedule_poller_persists_failure_and_audit_event(self):
        poller = SchedulePoller(self.registry)
        def fail_materialization(**kwargs):
            raise RuntimeError("simulated registry failure")
        self.registry.materialize_due = fail_materialization
        with self.assertRaises(RuntimeError):
            poller.poll_once(now=datetime(2026, 11, 25, 10, 0, tzinfo=timezone.utc))
        status = poller.status()
        self.assertEqual(status["metrics"]["failure_count"], 1)
        self.assertEqual(status["persisted_last_error_code"], "RuntimeError")
        self.assertEqual(status["last_status"], "FAILED")
        events = self.ledger.list_events(limit=10)
        self.assertTrue(any(item.event_type == "schedule.poll.failed" for item in events))

    def test_extended_schedule_recovery_horizon_requires_canonical_owner_approval(self):
        with self.assertRaises(PermissionError):
            self.registry.set_recovery_policy(owner_id="agent-a",
                max_lookback_days=1200,reason_code="outage_review",
                approval_ref="owner-approval:recovery-1")
        with self.assertRaises(ValueError):
            self.registry.set_recovery_policy(owner_id="FGT",
                max_lookback_days=1200,reason_code="outage_review",approval_ref="")
        with self.assertRaises(ValueError):
            self.registry.set_recovery_policy(owner_id="FGT",
                max_lookback_days=4000,reason_code="outage_review",
                approval_ref="owner-approval:recovery-1")
        safe=self.registry.get_recovery_policy()
        self.assertEqual(safe["max_lookback_days"],366)
        self.assertFalse(safe["owner_approved"])
        configured=self.registry.set_recovery_policy(owner_id="FGT",
            max_lookback_days=1200,reason_code="outage_review",
            approval_ref="owner-approval:recovery-1")
        self.assertEqual(configured["max_lookback_days"],1200)
        self.assertTrue(configured["owner_approved"])
        self.assertEqual(configured["approval_ref"],"owner-approval:recovery-1")
        events=self.ledger.list_events(limit=20)
        self.assertTrue(any(event.event_type=="schedule.recovery_policy_set"
            and event.aggregate_id=="default" for event in events))

    def test_schedule_poller_uses_owner_approved_recovery_horizon_dynamically(self):
        poller=SchedulePoller(self.registry,max_lookback_days=20)
        self.assertEqual(poller.status()["max_lookback_days"],20)
        self.registry.set_recovery_policy(owner_id="FGT",
            max_lookback_days=900,reason_code="verified_outage",
            approval_ref="owner-approval:recovery-2")
        captured={}
        def capture_materialization(*,now,max_lookback_days):
            captured["max_lookback_days"]=max_lookback_days
            return []
        self.registry.materialize_due=capture_materialization
        result=poller.poll_once(now=datetime(2026,11,25,10,0,tzinfo=timezone.utc))
        self.assertEqual(captured["max_lookback_days"],900)
        self.assertEqual(result["poller"]["max_lookback_days"],900)
        self.assertTrue(result["poller"]["recovery_policy"]["owner_approved"])

    def test_poller_status_includes_read_only_schedule_health_inventory(self):
            self.registry.register_daily(schedule_id="poller-health", owner_id="FGT",
                department="operations", local_time="09:00", timezone_name="UTC",
                misfire_policy="SKIP")
            poller=SchedulePoller(self.registry, min_interval_seconds=5)
            status=poller.status()
            self.assertTrue(status["metrics_are_read_only"])
            self.assertEqual(status["schedule_metrics"]["schedule_count"], 1)
            self.assertFalse(status["schedule_metrics"]["automatic_dispatch"])

    def test_schedule_metrics_are_per_schedule_and_read_only(self):
        self.registry.register_daily(schedule_id="metrics", owner_id="FGT",
            department="operations", local_time="09:00", timezone_name="UTC",
            misfire_policy="CATCH_UP_ONCE")
        now=datetime(2026, 11, 24, 12, 0, tzinfo=timezone.utc)
        self.registry.materialize_due(now=now, max_lookback_days=1)
        metrics=self.registry.metrics(now=now)
        row=next(x for x in metrics["schedules"] if x["schedule_id"]=="metrics")
        self.assertEqual(row["total_occurrences"], 1)
        self.assertEqual(row["materialized"], 1)
        self.assertEqual(row["dispatched"], 0)
        self.assertEqual(row["overdue_materialized_count"], 1)
        self.assertTrue(metrics["read_only"])
        self.assertFalse(metrics["automatic_dispatch"])

    def test_authenticated_schedule_registration_binds_owner_to_write_transaction(self):
        from wi.owner_auth import OwnerAuthenticationError,OwnerSessionAuthority
        auth=OwnerSessionAuthority(b"schedule-owner-auth-secret-at-least-32-bytes",
            self.db,owner_id="FGT",ttl_seconds=300)
        token=auth.issue()
        original=auth.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        auth.verify=verify_in_transaction
        result=self.registry.register_daily_authenticated(owner_sessions=auth,
            owner_session=token,schedule_id="authenticated",department="operations",
            local_time="09:00",timezone_name="UTC",misfire_policy="SKIP")
        self.assertEqual(result["owner_id"],"FGT")
        self.assertEqual(observed,[True])
        revoked=auth.issue()
        auth.revoke(revoked)
        with self.assertRaises(OwnerAuthenticationError):
            self.registry.register_daily_authenticated(owner_sessions=auth,
                owner_session=revoked,schedule_id="revoked",department="operations",
                local_time="09:00",timezone_name="UTC")
        with self.registry._connect() as db:
            self.assertIsNone(db.execute(
                "SELECT 1 FROM scheduled_jobs WHERE schedule_id='revoked'").fetchone())

    def test_authenticated_schedule_dispatch_rechecks_owner_before_enqueue(self):
        from wi.owner_auth import OwnerSessionAuthority
        missions=MissionStore(self.db,self.ledger,owner_id="FGT")
        missions.create(mission_id="mission-auth",title="Approved",
            department="operations",acceptance=["review"],created_by="FGT",
            owner_approval_required=False)
        missions.transition("mission-auth","PLANNED",actor_id="FGT")
        missions.transition("mission-auth","QUEUED",actor_id="FGT")
        scheduler=TaskScheduler(self.db,self.ledger,missions,owner_id="FGT")
        registry=ScheduleRegistry(self.db,self.ledger,missions=missions,
            scheduler=scheduler,owner_id="FGT")
        registry.register_daily(schedule_id="auth-dispatch",owner_id="FGT",
            department="operations",local_time="09:00",timezone_name="UTC")
        occurrence=registry.materialize_due(
            now=datetime(2026,11,24,10,0,tzinfo=timezone.utc))[0]
        auth=OwnerSessionAuthority(b"schedule-owner-auth-secret-at-least-32-bytes",
            self.db,owner_id="FGT",ttl_seconds=300)
        token=auth.issue()
        original=auth.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        auth.verify=verify_in_transaction
        result=registry.dispatch_occurrence_authenticated(owner_sessions=auth,
            owner_session=token,occurrence_id=occurrence["occurrence_id"],
            mission_id="mission-auth",title="Scheduled",assigned_agent_id="agent-a",
            required_skill="operations",payload={"objective":"approved work",
            "compartment":"OPERATIONS","risk_level":"R1","data_class":"PUBLIC"})
        self.assertEqual(result["status"],"QUEUED")
        self.assertEqual(observed,[True,True])




    def test_owner_one_shot_poll_revalidates_session_inside_poll_claim_transaction(self):
        sessions=OwnerSessionAuthority(b"schedule-poller-owner-auth-secret-32bytes",
            self.db,owner_id="FGT",ttl_seconds=300)
        token=sessions.issue()
        poller=SchedulePoller(self.registry,min_interval_seconds=5)
        original=sessions.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        sessions.verify=verify_in_transaction
        result=poller.poll_once_authenticated(owner_sessions=sessions,owner_session=token,
            now=datetime(2026,11,25,10,0,tzinfo=timezone.utc))
        self.assertEqual(result["status"],"POLLED")
        self.assertEqual(observed,[True])
        revoked=sessions.issue()
        original(revoked)
        sessions.revoke(revoked)
        before=poller.status()["metrics"]["poll_count"]
        with self.assertRaises(OwnerAuthenticationError):
            poller.poll_once_authenticated(owner_sessions=sessions,owner_session=revoked,
                now=datetime(2026,11,25,10,1,tzinfo=timezone.utc))
        self.assertEqual(poller.status()["metrics"]["poll_count"],before)

    def test_authenticated_schedule_metrics_verify_owner_inside_read_transaction(self):
        from wi.owner_auth import OwnerAuthenticationError,OwnerSessionAuthority
        auth=OwnerSessionAuthority(b"schedule-metrics-owner-auth-secret-32bytes",
            self.db,owner_id="FGT",ttl_seconds=300)
        token=auth.issue()
        original=auth.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        auth.verify=verify_in_transaction
        result=self.registry.metrics_authenticated(owner_sessions=auth,owner_session=token,
            now=datetime(2026,11,29,12,0,tzinfo=timezone.utc))
        self.assertTrue(result["read_only"])
        self.assertEqual(observed,[True])
        revoked=auth.issue()
        auth.revoke(revoked)
        with self.assertRaises(OwnerAuthenticationError):
            self.registry.metrics_authenticated(owner_sessions=auth,owner_session=revoked)

if __name__ == "__main__":
    unittest.main()
