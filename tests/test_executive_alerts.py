"""Regression contracts for the durable executive alert queue."""
from __future__ import annotations
import sqlite3
import tempfile
import unittest
from datetime import datetime,timezone,timedelta
from pathlib import Path
from wi.executive_alerts import ExecutiveAlertQueue
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority

class ExecutiveAlertQueueTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.database=Path(self.temp.name)/"wi.sqlite3"
        self.ledger=EventLedger(self.database)
        self.sessions=OwnerSessionAuthority(b"executive-alerts-test-secret-32bytes",self.database,
            owner_id="FGT",ttl_seconds=300)
        self.token=self.sessions.issue()
        self.queue=ExecutiveAlertQueue(self.database,owner_sessions=self.sessions,
            ledger=self.ledger,owner_id="FGT")
        self.now=datetime.now(timezone.utc)
    def tearDown(self):self.temp.cleanup()
    def publish(self,**overrides):
        args=dict(source_id="runtime-supervisor",source_ref="runtime:host-1",
            alert_type="WORKER_FAILURE",severity="HIGH",title="Worker failure",
            summary="A verified worker failure requires review.",
            evidence_refs=["ledger:event:42"],evidence_observed_at=(self.now-timedelta(seconds=2)).isoformat(),
            evidence_expires_at=(self.now+timedelta(minutes=5)).isoformat(),
            expires_at=(self.now+timedelta(days=1)).isoformat(),
            escalation_due_at=(self.now+timedelta(minutes=10)).isoformat())
        args.update(overrides);return self.queue.publish(**args)
    def test_publish_deduplicates_same_source_evidence(self):
        first=self.publish();second=self.publish()
        self.assertEqual(first["alert_id"],second["alert_id"])
        self.assertFalse(first["deduplicated"]);self.assertTrue(second["deduplicated"])
        self.assertEqual(self.queue.summary(owner_token=self.token)["total"],1)
    def test_inbox_exposes_freshness_and_internal_only_delivery(self):
        self.publish();rows=self.queue.list(owner_token=self.token)
        self.assertEqual(rows[0]["evidence_status"],"VERIFIED")
        self.assertEqual(rows[0]["external_delivery"],"DISABLED")
    def test_ack_assign_resolve_lifecycle_is_audited(self):
        alert=self.publish()
        self.assertEqual(self.queue.acknowledge(owner_token=self.token,alert_id=alert["alert_id"])["status"],"ACKNOWLEDGED")
        self.assertEqual(self.queue.assign(owner_token=self.token,alert_id=alert["alert_id"],assigned_to="JARVIS")["assigned_to"],"JARVIS")
        self.assertEqual(self.queue.resolve(owner_token=self.token,alert_id=alert["alert_id"],resolution_ref="decision:42")["status"],"RESOLVED")
        with sqlite3.connect(self.database) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM executive_alert_history WHERE alert_id=?",(alert["alert_id"],)).fetchone()[0],4)
    def test_escalation_and_expiry_are_owner_invoked_and_internal(self):
        alert=self.publish()
        future=self.now+timedelta(minutes=20)
        result=self.queue.evaluate_lifecycle(owner_token=self.token,now=future)
        self.assertEqual(result["escalated"],1)
        self.assertEqual(result["external_delivery"],"DISABLED")
        self.assertFalse(result["background_polling"])
        later=self.now+timedelta(days=2)
        expired=self.queue.evaluate_lifecycle(owner_token=self.token,now=later)
        self.assertEqual(expired["expired"],1)
    def test_stale_evidence_and_expired_alert_are_rejected(self):
        with self.assertRaises(ValueError):
            self.publish(evidence_expires_at=(self.now-timedelta(seconds=1)).isoformat())
        with self.assertRaises(ValueError):
            self.publish(expires_at=(self.now-timedelta(seconds=1)).isoformat())
    def test_history_is_append_only_and_owner_authentication_is_required(self):
        alert=self.publish()
        with self.assertRaises(PermissionError):
            self.queue.list(owner_token="invalid")
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE executive_alert_history SET event_type='ALTERED' WHERE alert_id=?",(alert["alert_id"],))
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM executive_alert_history WHERE alert_id=?",(alert["alert_id"],))
        self.assertTrue(self.ledger.verify_chain()[0])


    def test_owner_session_is_verified_inside_alert_reads_and_mutations(self):
        from wi.owner_auth import OwnerAuthenticationError
        alert=self.publish()
        original=self.sessions.verify
        observed=[]
        def verify_in_transaction(value,*,_connection=None):
            observed.append(_connection is not None and _connection.in_transaction)
            return original(value,_connection=_connection)
        self.sessions.verify=verify_in_transaction
        self.queue.list(owner_token=self.token)
        self.queue.summary(owner_token=self.token)
        self.queue.acknowledge(owner_token=self.token,alert_id=alert["alert_id"])
        self.queue.assign(owner_token=self.token,alert_id=alert["alert_id"],assigned_to="JARVIS")
        self.queue.resolve(owner_token=self.token,alert_id=alert["alert_id"],resolution_ref="decision:tx-bound")
        self.queue.evaluate_lifecycle(owner_token=self.token,now=self.now+timedelta(minutes=1))
        self.assertEqual(observed,[True]*6)
        revoked=self.sessions.issue()
        original(revoked)
        self.sessions.revoke(revoked)
        with self.assertRaises(OwnerAuthenticationError):
            self.queue.summary(owner_token=revoked)

if __name__=="__main__":unittest.main()
