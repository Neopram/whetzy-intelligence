import sqlite3
import tempfile
import unittest
from pathlib import Path

from wi.asset_registry import AssetRegistry, AssetRegistryError
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, SessionAuthority


class AssetRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.database = Path(self.temp.name) / "wi.sqlite3"
        self.owner_sessions = OwnerSessionAuthority(b"o" * 32, self.database, owner_id="owner")
        self.owner_token = self.owner_sessions.issue()
        monitor = AgentPrincipal(
            "system:health-monitor", "health-monitor-v1",
            ("enterprise-operations",), ("service-management",),
            True, "C1", ("OPERATIONS",),
        )
        self.runtime_sessions = SessionAuthority(
            b"r" * 32, [monitor], database=self.database,
        )
        self.monitor_token = self.runtime_sessions.issue("system:health-monitor")
        self.registry = AssetRegistry(
            self.database, owner_id="owner", owner_sessions=self.owner_sessions,
            runtime_sessions=self.runtime_sessions)

    def register(self, asset_id="tool:duckdb"):
        return self.registry.register(
            actor_id="owner", owner_session=self.owner_token, asset_id=asset_id, asset_type="TOOL",
            name="DuckDB", owner_id="data-science", purpose="Local analytical queries",
            license="MIT (verify version before adoption)", cost_model="EUR 0 initial; local compute only",
            quota={"daily_queries": 100}, data_class="INTERNAL",
            permissions={"network": False, "filesystem": "workspace-only"},
            dependencies=["python-runtime"], sla={"availability_target": "best-effort"},
            risk_level="R1", evidence_refs=["source:official-license-page"],
            rollback_plan="Disable the tool adapter and restore prior lockfile",
        )

    def approve_and_connect(self, asset_id="tool:duckdb"):
        self.register(asset_id)
        self.registry.transition(
            actor_id="owner", owner_session=self.owner_token, asset_id=asset_id, to_state="UNDER_REVIEW",
            evidence_refs=["review:initial"],
        )
        self.registry.transition(
            actor_id="owner", owner_session=self.owner_token, asset_id=asset_id, to_state="APPROVED",
            evidence_refs=["review:approved"], approval_ref="owner-approval:001",
        )
        self.registry.transition(
            actor_id="owner", owner_session=self.owner_token, asset_id=asset_id, to_state="CONNECTED",
            evidence_refs=["integration:test:001"], approval_ref="owner-approval:002",
        )

    def test_revoked_owner_session_cannot_register_or_transition(self):
        token = self.owner_sessions.issue()
        self.owner_sessions.revoke(token)
        with self.assertRaises(PermissionError):
            self.registry.register(
                actor_id="owner", owner_session=token, asset_id="revoked:asset",
                asset_type="TOOL", name="Revoked", owner_id="owner", purpose="test",
                license="unknown", cost_model="zero", quota={}, data_class="INTERNAL",
                permissions={}, dependencies=[], sla={}, risk_level="R0",
                evidence_refs=[], rollback_plan="disable",
            )
        self.register()
        with self.assertRaises(PermissionError):
            self.registry.transition(
                actor_id="owner", owner_session=token, asset_id="tool:duckdb",
                to_state="UNDER_REVIEW", evidence_refs=["review:revoked"],
            )

    def test_registry_without_owner_authority_is_read_only(self):
        registry = AssetRegistry(Path(self.temp.name) / "read-only.sqlite3", owner_id="owner")
        with self.assertRaises(PermissionError):
            registry.register(
                actor_id="owner", owner_session="anything", asset_id="no-auth",
                asset_type="TOOL", name="No auth", owner_id="owner", purpose="test",
                license="unknown", cost_model="zero", quota={}, data_class="INTERNAL",
                permissions={}, dependencies=[], sla={}, risk_level="R0",
                evidence_refs=[], rollback_plan="disable",
            )

    def test_assets_start_proposed_and_are_hash_verified(self):
        asset = self.register()
        self.assertEqual(asset["lifecycle_state"], "PROPOSED")
        self.assertEqual(asset["version"], 1)
        self.assertTrue(self.registry.verify()["ok"])
        self.assertEqual(len(self.registry.events("tool:duckdb")), 1)

    def test_only_owner_can_register_or_change_lifecycle(self):
        with self.assertRaises(PermissionError):
            self.registry.register(
                actor_id="agent:researcher", owner_session=self.owner_token, asset_id="bad", asset_type="TOOL",
                name="Bad", owner_id="research", purpose="test", license="unknown",
                cost_model="unknown", quota={}, data_class="PUBLIC", permissions={},
                dependencies=[], sla={}, risk_level="R0", evidence_refs=[],
                rollback_plan="disable",
            )
        self.register()
        with self.assertRaises(PermissionError):
            self.registry.transition(
                actor_id="agent:researcher", owner_session=self.owner_token, asset_id="tool:duckdb",
                to_state="UNDER_REVIEW", evidence_refs=["evidence:1"],
            )

    def test_approval_and_connection_require_evidence_and_owner_reference(self):
        self.register()
        self.registry.transition(
            actor_id="owner", owner_session=self.owner_token, asset_id="tool:duckdb", to_state="UNDER_REVIEW",
            evidence_refs=["review:1"],
        )
        with self.assertRaises(AssetRegistryError):
            self.registry.transition(
                actor_id="owner", owner_session=self.owner_token, asset_id="tool:duckdb", to_state="APPROVED",
                evidence_refs=["review:2"],
            )
        with self.assertRaises(AssetRegistryError):
            self.registry.transition(
                actor_id="owner", owner_session=self.owner_token, asset_id="tool:duckdb", to_state="APPROVED",
                evidence_refs=[], approval_ref="owner-approval:1",
            )

    def test_health_monitor_without_authenticated_principal_is_denied(self):
        self.approve_and_connect()
        with self.assertRaises(PermissionError):
            self.registry.record_health_check(
                actor_id="system:health-monitor", asset_id="tool:duckdb",
                success=False, evidence_ref="health:failed:1", detail_code="CONNECTION_TIMEOUT",
            )

    def test_owner_can_record_health_check_with_live_session(self):
        self.approve_and_connect()
        result = self.registry.record_health_check(
            actor_id="owner", owner_session=self.owner_token, asset_id="tool:duckdb",
            success=False, evidence_ref="health:failed:owner", detail_code="CONNECTION_TIMEOUT",
        )
        self.assertEqual(result["lifecycle_state"], "DEGRADED")

    def test_health_monitor_with_excess_privileges_is_denied(self):
        from wi.runtime import AgentPrincipal, SessionAuthority
        broad = AgentPrincipal(
            "system:health-monitor", "health-monitor-v1",
            ("enterprise-operations",), ("service-management", "application-security"),
            True, "C2", ("OPERATIONS", "GLOBAL-SECURITY"),
        )
        authority = SessionAuthority(b"z" * 32, [broad], database=self.database)
        token = authority.issue("system:health-monitor")
        registry = AssetRegistry(
            self.database, owner_id="owner", owner_sessions=self.owner_sessions,
            runtime_sessions=authority,
        )
        self.approve_and_connect()
        with self.assertRaises(PermissionError):
            registry.record_health_check(
                actor_id="system:health-monitor", monitor_session=token,
                asset_id="tool:duckdb", success=False,
                evidence_ref="health:overprivileged", detail_code="CONNECTION_TIMEOUT",
            )

    def test_health_monitor_cannot_connect_or_approve_assets(self):
        self.register()
        with self.assertRaises(AssetRegistryError):
            self.registry.record_health_check(
                actor_id="system:health-monitor", monitor_session=self.monitor_token,
                asset_id="tool:duckdb", success=True, evidence_ref="health:1", detail_code="OK",
            )

    def test_signed_health_monitor_can_only_update_connected_asset_health(self):
        self.approve_and_connect()
        result = self.registry.record_health_check(
            actor_id="system:health-monitor", monitor_session=self.monitor_token,
            asset_id="tool:duckdb", success=False,
            evidence_ref="health:monitor:1", detail_code="CONNECTION_TIMEOUT",
        )
        self.assertEqual(result["lifecycle_state"], "DEGRADED")

    def test_revoked_health_monitor_session_is_denied(self):
        self.approve_and_connect()
        token = self.runtime_sessions.issue("system:health-monitor")
        self.runtime_sessions.revoke_session(token)
        with self.assertRaises(PermissionError):
            self.registry.record_health_check(
                actor_id="system:health-monitor", monitor_session=token,
                asset_id="tool:duckdb", success=False,
                evidence_ref="health:monitor:revoked", detail_code="CONNECTION_TIMEOUT",
            )

    def test_wrong_runtime_principal_cannot_impersonate_health_monitor(self):
        from wi.runtime import AgentPrincipal, SessionAuthority
        other = AgentPrincipal(
            "ordinary-agent", "ordinary-v1", ("enterprise-operations",),
            ("service-management",), True, "C1", ("OPERATIONS",),
        )
        authority = SessionAuthority(b"x" * 32, [other], database=self.database)
        token = authority.issue("ordinary-agent")
        registry = AssetRegistry(
            self.database, owner_id="owner", owner_sessions=self.owner_sessions,
            runtime_sessions=authority,
        )
        self.approve_and_connect()
        with self.assertRaises(PermissionError):
            registry.record_health_check(
                actor_id="system:health-monitor", monitor_session=token,
                asset_id="tool:duckdb", success=False,
                evidence_ref="health:forged", detail_code="CONNECTION_TIMEOUT",
            )

    def test_retired_asset_is_terminal_and_records_cannot_be_deleted(self):
        self.register()
        self.registry.transition(
            actor_id="owner", owner_session=self.owner_token, asset_id="tool:duckdb", to_state="UNDER_REVIEW",
            evidence_refs=["review:1"],
        )
        self.registry.transition(
            actor_id="owner", owner_session=self.owner_token, asset_id="tool:duckdb", to_state="APPROVED",
            evidence_refs=["review:2"], approval_ref="owner-approval:1",
        )
        self.registry.transition(
            actor_id="owner", owner_session=self.owner_token, asset_id="tool:duckdb", to_state="DISABLED",
            evidence_refs=["incident:1"],
        )
        self.registry.transition(
            actor_id="owner", owner_session=self.owner_token, asset_id="tool:duckdb", to_state="RETIRED",
            evidence_refs=["decommission:1"],
        )
        with self.assertRaises(AssetRegistryError):
            self.registry.transition(
                actor_id="owner", owner_session=self.owner_token, asset_id="tool:duckdb", to_state="APPROVED",
                evidence_refs=["reopen:1"], approval_ref="owner-approval:2",
            )
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM institutional_assets WHERE asset_id='tool:duckdb'")

    def test_asset_event_log_is_append_only(self):
        self.register()
        with sqlite3.connect(self.database) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE institutional_asset_events SET event_type='TAMPERED'")
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("DELETE FROM institutional_asset_events")

    def test_invalid_asset_metadata_is_rejected(self):
        with self.assertRaises(AssetRegistryError):
            self.registry.register(
                actor_id="owner", owner_session=self.owner_token, asset_id="bad", asset_type="UNKNOWN",
                name="Bad", owner_id="owner", purpose="test", license="unknown",
                cost_model="unknown", quota={}, data_class="PUBLIC", permissions={},
                dependencies=[], sla={}, risk_level="R0", evidence_refs=[],
                rollback_plan="disable",
            )

    def test_listing_filters_by_type_and_lifecycle(self):
        self.register()
        self.registry.register(
            actor_id="owner", owner_session=self.owner_token, asset_id="dataset:market", asset_type="DATASET",
            name="Market sample", owner_id="aqil", purpose="Offline test data",
            license="Synthetic", cost_model="EUR 0", quota={}, data_class="PUBLIC",
            permissions={"external": False}, dependencies=[], sla={},
            risk_level="R0", evidence_refs=["dataset:sha256"], rollback_plan="delete local fixture",
        )
        self.assertEqual(len(self.registry.list_assets(asset_type="TOOL")), 1)
        self.assertEqual(len(self.registry.list_assets(lifecycle_state="PROPOSED")), 2)


if __name__ == "__main__":
    unittest.main()
