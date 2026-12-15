from __future__ import annotations

import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from wi.artifact_vault import EncryptedArtifactVault
from wi.founder_wealth_boundary import FounderWealthBoundary
from wi.founder_portfolio_snapshots import FounderPortfolioSnapshotRegistry
from wi.founder_portfolio_reconciliation import FounderPortfolioReconciliationRegistry
from wi.founder_portfolio_risk import FounderPortfolioRiskAnalytics
from wi.ledger import EventLedger
from wi.mission_control import Handler
from wi.owner_auth import OwnerSessionAuthority


class HttpTestCipher:
    """Test-only reversible adapter; never suitable for production encryption."""
    def encrypt(self, value: bytes) -> bytes:
        return b"w10-http-test:" + value[::-1]

    def decrypt(self, value: bytes) -> bytes:
        prefix = b"w10-http-test:"
        if not value.startswith(prefix):
            raise ValueError("invalid test ciphertext")
        return value[len(prefix):][::-1]


class W10FounderWealthHttpTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.operational_db = self.root / "wi.sqlite3"
        self.ledger = EventLedger(self.operational_db)
        self.owner_sessions = OwnerSessionAuthority(
            b"w10-founder-owner-session-secret-32bytes", self.operational_db,
            owner_id="FGT", ttl_seconds=300)
        self.owner_token = self.owner_sessions.issue()
        self.other_owner_sessions = OwnerSessionAuthority(
            b"w10-other-owner-session-secret-32bytes", self.operational_db,
            owner_id="NOT_FGT", ttl_seconds=300)
        self.other_owner_token = self.other_owner_sessions.issue()
        self.agent_token = "test-agent-token"

        self.personal_db = self.root / "founder_personal" / "founder_personal.sqlite3"
        self.personal_ledger = EventLedger(self.personal_db)
        self.vault = EncryptedArtifactVault(
            self.personal_db, self.personal_db.parent / "artifacts",
            self.personal_ledger, owner_id="FGT",
            encryption_provider=HttpTestCipher(),
            storage_scope_id="founder-personal-test")
        self.snapshots = FounderPortfolioSnapshotRegistry(
            self.personal_db, operational_database=self.operational_db,
            owner_sessions=self.owner_sessions, artifact_vault=self.vault)
        self.reconciliations = FounderPortfolioReconciliationRegistry(
            str(self.personal_db), owner_sessions=self.owner_sessions,
            snapshot_registry=self.snapshots, artifact_vault=self.vault)
        self.risk = FounderPortfolioRiskAnalytics(
            owner_sessions=self.owner_sessions,
            reconciliation_registry=self.reconciliations)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.server.ledger = self.ledger
        self.server.runtime_host = {
            "founder_wealth_boundary": FounderWealthBoundary(
                owner_sessions=self.owner_sessions),
            "founder_portfolio_snapshots": self.snapshots,
            "founder_portfolio_reconciliation": self.reconciliations,
            "founder_portfolio_risk": self.risk,
        }

        def verify_principal(token):
            if token == self.owner_token:
                identity = self.owner_sessions.verify(token)
                return {"actor_id": identity.owner_id, "role": "OWNER"}
            if token == self.other_owner_token:
                identity = self.other_owner_sessions.verify(token)
                return {"actor_id": identity.owner_id, "role": "OWNER"}
            if token == self.agent_token:
                return {"actor_id": "agent-1", "role": "AGENT"}
            raise PermissionError("invalid token")

        self.server.verify_principal = verify_principal
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.temp.cleanup()

    def request(self, path, *, token=None, method="GET", payload=None):
        headers = {}
        data = None
        if token is not None:
            headers["Authorization"] = "Bearer " + token
        if method.upper() not in {"GET","HEAD","OPTIONS"}:
            headers["Origin"] = self.base
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = Request(self.base + path, data=data, method=method, headers=headers)
        return urlopen(request, timeout=3)

    def test_boundary_is_fgt_only_and_agents_are_denied(self):
        with self.request("/api/owner/wealth/boundary", token=self.owner_token) as response:
            result = json.loads(response.read())
        self.assertEqual(set(result["compartments"]), {
            "FOUNDER_PERSONAL", "WI_INSTITUTIONAL_RESEARCH"})
        self.assertEqual(result["compartments"]["FOUNDER_PERSONAL"]["agent_access"], "DENIED")
        self.assertEqual(result["compartments"]["WI_INSTITUTIONAL_RESEARCH"]["agent_access"], "DENIED_BY_DEFAULT")
        for token in (self.other_owner_token, self.agent_token):
            with self.assertRaises(HTTPError) as denied:
                self.request("/api/owner/wealth/boundary", token=token)
            self.assertEqual(denied.exception.code, 403)
            with self.assertRaises(HTTPError) as denied_inventory:
                self.request("/api/owner/wealth/snapshots", token=token)
            self.assertEqual(denied_inventory.exception.code, 403)

    def test_snapshot_and_reconciliation_http_round_trip_stays_in_personal_store(self):
        source = {"accounts": [{"label": "private-alias", "value": "125.00"}]}
        with self.request("/api/owner/wealth/snapshots", token=self.owner_token,
                          method="POST", payload={
                              "source_payload": source,
                              "source_as_of": "2026-11-25T10:00:00Z",
                              "currency": "EUR",
                              "account_pseudonym": "fixture-alias",
                          }) as response:
            snapshot = json.loads(response.read())
        self.assertEqual(snapshot["agent_access"], "DENIED")
        self.assertEqual(snapshot["encryption_state"], "ENCRYPTED")
        with self.request("/api/owner/wealth/snapshots", token=self.owner_token) as response:
            inventory = json.loads(response.read())
        self.assertFalse(inventory["raw_source_included"])
        self.assertEqual(len(inventory["snapshots"]), 1)

        record = {"record_id": "unknown-1", "record_type": "POSITION",
                  "provenance_state": "UNKNOWN",
                  "unknown_reason": "No source evidence supplied"}
        with self.request("/api/owner/wealth/reconciliations", token=self.owner_token,
                          method="POST", payload={
                              "snapshot_id": snapshot["snapshot_id"], "records": [record]}) as response:
            reconciliation = json.loads(response.read())
        self.assertEqual(reconciliation["status"], "OWNER_PREPARED_NOT_INDEPENDENTLY_RECONCILED")
        self.assertEqual(reconciliation["unknown_or_disputed_count"], 1)

        with self.request("/api/owner/wealth/risk", token=self.owner_token,
                          method="POST", payload={
                              "reconciliation_id": reconciliation["reconciliation_id"],
                              "scenarios": []}) as response:
            risk = json.loads(response.read())
        self.assertEqual(risk["fx_conversion"], "NOT_PERFORMED")
        self.assertEqual(risk["ownership"], "NOT_VERIFIED")
        self.assertEqual(risk["transactions"], "DISABLED")

        self.assertNotEqual(str(self.personal_db.resolve()), str(self.operational_db.resolve()))
        self.assertTrue(self.vault.protection_ready)

    def test_agent_and_non_fgt_owner_cannot_write_personal_snapshots(self):
        payload = {"source_payload": {"x": "y"},
                   "source_as_of": "2026-11-25T10:00:00Z",
                   "currency": "EUR", "account_pseudonym": "alias"}
        for token in (self.other_owner_token, self.agent_token):
            with self.assertRaises(HTTPError) as denied:
                self.request("/api/owner/wealth/snapshots", token=token,
                             method="POST", payload=payload)
            self.assertEqual(denied.exception.code, 403)

    def test_missing_owner_token_is_rejected(self):
        with self.assertRaises(HTTPError) as denied:
            self.request("/api/owner/wealth/boundary")
        self.assertEqual(denied.exception.code, 401)


if __name__ == "__main__":
    unittest.main()
