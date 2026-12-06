"""Regression contracts for the default-deny external notification boundary."""
from __future__ import annotations
import sqlite3
import tempfile
import unittest
from pathlib import Path
from wi.external_notifications import ExternalNotificationPolicy
from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority

class ExternalNotificationPolicyTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.database=self.root/"wi.sqlite3";self.ledger=EventLedger(self.database)
        self.sessions=OwnerSessionAuthority(b"external-notify-test-secret-32bytes",self.database,
            owner_id="FGT",ttl_seconds=300)
        self.token=self.sessions.issue()
        self.config=self.root/"external_notifications.json"
        import json
        from json import loads
        source=Path(__file__).resolve().parents[1]/"config"/"external_notifications.json"
        self.config.write_text(source.read_text(encoding="utf-8"),encoding="utf-8")
        self.policy=ExternalNotificationPolicy(self.database,owner_sessions=self.sessions,
            ledger=self.ledger,config_path=self.config,owner_id="FGT")
    def tearDown(self):self.temp.cleanup()
    def test_all_external_channels_are_disabled_and_unallowlisted(self):
        snapshot=self.policy.snapshot(owner_token=self.token)
        self.assertFalse(snapshot["external_delivery_enabled"])
        self.assertFalse(snapshot["send_adapter_present"])
        self.assertTrue(snapshot["destination_allowlists_empty"])
        self.assertTrue(all(not x["enabled"] and x["destination_allowlist"]==[]
            for x in snapshot["channels"].values()))
    def test_attempt_is_denied_without_retaining_message_or_destination(self):
        result=self.policy.evaluate_attempt(owner_token=self.token,channel="EMAIL",
            destination="private@example.invalid",content="Confidential message",
            classification="CONFIDENTIAL")
        self.assertEqual(result["decision"],"DENY")
        self.assertFalse(result["external_effect_performed"])
        self.assertFalse(result["content_retained"])
        self.assertFalse(result["destination_retained"])
        with sqlite3.connect(self.database) as db:
            raw=str(db.execute("SELECT * FROM external_notification_attempts").fetchall())
        self.assertNotIn("private@example.invalid",raw)
        self.assertNotIn("Confidential message",raw)
    def test_invalid_owner_session_is_rejected(self):
        with self.assertRaises(PermissionError):
            self.policy.snapshot(owner_token="invalid")
    def test_owner_verification_is_fenced_by_policy_transaction(self):
        original=self.sessions.verify
        observed=[]
        def verify(token,*,_connection=None):
            observed.append((_connection is not None,
                bool(_connection and _connection.in_transaction)))
            return original(token,_connection=_connection)
        self.sessions.verify=verify
        try:
            self.policy.evaluate_attempt(owner_token=self.token,channel="PUSH",
                destination="device-opaque-id",content="notice",classification="INTERNAL")
            self.policy.snapshot(owner_token=self.token)
        finally:
            self.sessions.verify=original
        self.assertEqual(observed,[(True,True),(True,True)])

    def test_policy_rejects_ledger_on_another_database(self):
        other=self.root/"other.sqlite3"
        other_ledger=EventLedger(other)
        with self.assertRaises(ValueError):
            ExternalNotificationPolicy(self.database,owner_sessions=self.sessions,
                ledger=other_ledger,config_path=self.config,owner_id="FGT")

    def test_no_send_method_exists(self):
        self.assertFalse(hasattr(self.policy,"send"))
    def test_attempts_are_append_only_and_ledger_linked(self):
        self.policy.evaluate_attempt(owner_token=self.token,channel="SMS",
            destination="+30000000000",content="hello",classification="PUBLIC")
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM external_notification_attempts")
        self.assertTrue(self.ledger.verify_chain()[0])

if __name__=="__main__":unittest.main()
