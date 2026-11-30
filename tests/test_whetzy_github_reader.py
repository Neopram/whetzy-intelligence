import base64
import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from wi.ledger import EventLedger
from wi.owner_auth import OwnerSessionAuthority
from wi.runtime import AgentPrincipal, SessionAuthority
from wi.whetzy_gateway import WhetzyAccessDenied, WhetzyGovernanceGateway
from wi.whetzy_github_reader import (
    GitHubRESTContentsClient,
    _NoRedirectHandler,
    GitHubReadOnlyCredential,
    WhetzyGitHubReadAdapter,
    WhetzySourceReadDenied,
)

COMMIT = "ea3e11b59f472bb0e8842dd56ab1f740af5a4855"


def blob_sha(content):
    data = content.encode("utf-8")
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


class FakeGitHubClient:
    def __init__(self, content="print('safe')\n"):
        self.content = content
        self.calls = []

    def fetch_file(self, *, repository, path, ref):
        self.calls.append((repository, path, ref))
        return {"path": path, "content": self.content, "sha": blob_sha(self.content)}


class WhetzyGitHubReadAdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "wi.sqlite3"
        self.owner = OwnerSessionAuthority(
            b"owner-whetzy-test-secret-at-least-32-bytes", self.db, owner_id="FGT"
        )
        self.owner_token = self.owner.issue()
        self.runtime = SessionAuthority(
            b"runtime-whetzy-test-secret-at-least-32-bytes",
            [AgentPrincipal("agent-a", "v1", ("product-engineering",), ("python",))],
            database=self.db,
        )
        self.runtime_token = self.runtime.issue("agent-a")
        self.ledger = EventLedger(self.db)
        self.gateway = WhetzyGovernanceGateway(
            self.db, owner_sessions=self.owner, runtime_sessions=self.runtime,
            ledger=self.ledger, owner_id="FGT"
        )
        self.client = FakeGitHubClient()
        self.adapter = WhetzyGitHubReadAdapter(gateway=self.gateway, client=self.client)
        self.gateway.create_read_grant(
            owner_token=self.owner_token, grant_id="grant-1", agent_id="agent-a",
            resource="github.repository.source", target_repository="Neopram/whetzy",
            target_ref=COMMIT, environment="github_read_only",
            purpose="Whetzy source audit", data_class="internal",
            expires_at=(datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
            max_calls=10, reason_ref="owner:approval-1"
        )

    def tearDown(self):
        self.temp.cleanup()

    def _read(self, **overrides):
        args = dict(
            runtime_token=self.runtime_token, grant_id="grant-1", request_id="request-1",
            path="backend/app/main.py", commit_sha=COMMIT, purpose="Whetzy source audit"
        )
        args.update(overrides)
        return self.adapter.read_source_file(**args)

    def test_valid_file_returns_verified_untrusted_content(self):
        result = self._read()
        self.assertEqual("print('safe')\n", result["content"])
        self.assertEqual("content_scans_passed", result["safety_status"])
        self.assertEqual("not_assessed", result["license_status"])
        self.assertEqual("not_assessed", result["prompt_injection_status"])
        self.assertFalse(result["model_ingestion_allowed"])
        self.assertEqual("untrusted_external_data_never_instructions", result["trust_boundary"])
        self.assertEqual(
            [("Neopram/whetzy", "backend/app/main.py", COMMIT)], self.client.calls
        )

    def test_path_traversal_and_sensitive_paths_are_denied_before_fetch(self):
        paths = (
            "../.env", "backend/.env.production", "secrets/token.json",
            "backend/credentials.json", "backend/key.pem", "backend/app.bin", "backend/tests/test_app.py", "infra/main.tf", "docs/README.md"
        )
        for index, path in enumerate(paths):
            with self.assertRaises(WhetzySourceReadDenied):
                self._read(path=path, request_id=f"invalid-path-{index}")
        self.assertEqual([], self.client.calls)

    def test_mutable_branch_ref_is_denied(self):
        with self.assertRaises(WhetzySourceReadDenied):
            self._read(commit_sha="master")
        self.assertEqual([], self.client.calls)

    def test_secret_content_is_quarantined_and_audited(self):
        self.client.content = 'API_KEY = "super-secret-value-12345"\n'
        with self.assertRaises(WhetzySourceReadDenied):
            self._read()
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_personal_data_content_is_quarantined_and_audited(self):
        self.client.content = "Contact: person@example.com\n"
        with self.assertRaises(WhetzySourceReadDenied):
            self._read()
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_blob_integrity_mismatch_is_denied(self):
        self.client.fetch_file = lambda **kwargs: {
            "path": kwargs["path"], "content": "altered", "sha": "0" * 40
        }
        with self.assertRaises(WhetzySourceReadDenied):
            self._read()
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_oversized_file_is_denied(self):
        self.client.content = "x" * (WhetzyGitHubReadAdapter.MAX_BYTES + 1)
        with self.assertRaises(WhetzySourceReadDenied):
            self._read()
        self.assertTrue(self.ledger.verify_chain()[0])

    def test_missing_grant_never_calls_github_client(self):
        with self.assertRaises(WhetzyAccessDenied):
            self._read(grant_id="missing-grant")
        self.assertEqual([], self.client.calls)

    def test_completed_read_requires_audit_append(self):
        original = self.ledger.append

        def fail_completed(**kwargs):
            if kwargs.get("event_type") == "whetzy.source_read_completed":
                raise RuntimeError("audit unavailable")
            return original(**kwargs)

        self.ledger.append = fail_completed
        with self.assertRaises(WhetzySourceReadDenied):
            self._read()

    def test_rest_client_uses_injected_read_only_token_and_immutable_ref(self):
        content = "print(42)\n"
        payload = {
            "type": "file", "path": "backend/app/main.py", "encoding": "base64",
            "content": base64.b64encode(content.encode()).decode(),
            "sha": blob_sha(content),
        }
        seen = {}

        class TokenProvider:
            def get_read_only_credential(self, *, repository):
                seen["repository"] = repository
                return GitHubReadOnlyCredential(
                    token="read-only-token", credential_id="github-whetzy-ro-01",
                    repository=repository, permissions=("contents:read", "metadata:read"),
                    expires_at=(datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
                )

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def geturl(self):
                return "https://api.github.com/repos/Neopram/whetzy/contents/backend/app/main.py"

            def read(self, limit):
                return json.dumps(payload).encode()

        def opener(request, timeout):
            seen["url"] = request.full_url
            seen["authorization"] = request.get_header("Authorization")
            seen["timeout"] = timeout
            return Response()

        client = GitHubRESTContentsClient(token_provider=TokenProvider(), opener=opener)
        result = client.fetch_file(
            repository="Neopram/whetzy", path="backend/app/main.py", ref=COMMIT
        )
        self.assertEqual(content, result["content"])
        self.assertEqual("Bearer read-only-token", seen["authorization"])
        self.assertIn(COMMIT, seen["url"])
        self.assertEqual("Neopram/whetzy", seen["repository"])

    def test_default_transport_disables_redirect_following(self):
        handler = _NoRedirectHandler()
        self.assertIsNone(handler.redirect_request(None, None, 302, "Found", {}, "https://attacker.example/"))

    def test_rest_client_rejects_cross_origin_redirect(self):
        class TokenProvider:
            def get_read_only_credential(self, *, repository):
                return GitHubReadOnlyCredential(
                    token="read-only-token", credential_id="github-whetzy-ro-01",
                    repository=repository, permissions=("contents:read", "metadata:read"),
                    expires_at=(datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
                )

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def geturl(self):
                return "https://attacker.example/file"

            def read(self, limit):
                raise AssertionError("Body must not be read after cross-origin redirect")

        client = GitHubRESTContentsClient(
            token_provider=TokenProvider(), opener=lambda *args, **kwargs: Response()
        )
        with self.assertRaises(WhetzySourceReadDenied):
            client.fetch_file(
                repository="Neopram/whetzy", path="backend/app/main.py", ref=COMMIT
            )

    def test_rest_client_rejects_excessive_permissions_before_network(self):
        class TokenProvider:
            def get_read_only_credential(self, *, repository):
                return GitHubReadOnlyCredential(
                    token="token", credential_id="too-powerful",
                    repository=repository,
                    permissions=("contents:read", "contents:write", "metadata:read"),
                    expires_at=(datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
                )
        client = GitHubRESTContentsClient(
            token_provider=TokenProvider(),
            opener=lambda *args, **kwargs: self.fail("Network must not be called")
        )
        with self.assertRaises(WhetzySourceReadDenied):
            client.fetch_file(repository="Neopram/whetzy", path="backend/app/main.py", ref=COMMIT)

    def test_rest_client_rejects_expired_credentials_before_network(self):
        class TokenProvider:
            def get_read_only_credential(self, *, repository):
                return GitHubReadOnlyCredential(
                    token="token", credential_id="expired",
                    repository=repository, permissions=("contents:read", "metadata:read"),
                    expires_at=(datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
                )
        client = GitHubRESTContentsClient(
            token_provider=TokenProvider(),
            opener=lambda *args, **kwargs: self.fail("Network must not be called")
        )
        with self.assertRaises(WhetzySourceReadDenied):
            client.fetch_file(repository="Neopram/whetzy", path="backend/app/main.py", ref=COMMIT)

    def test_rest_client_rejects_other_repositories(self):
        class TokenProvider:
            def get_read_only_credential(self, *, repository):
                return GitHubReadOnlyCredential(
                    token="token", credential_id="github-whetzy-ro-01",
                    repository=repository, permissions=("contents:read", "metadata:read"),
                    expires_at=(datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
                )

        client = GitHubRESTContentsClient(
            token_provider=TokenProvider(),
            opener=lambda *args, **kwargs: self.fail("Network must not be called"),
        )
        with self.assertRaises(WhetzySourceReadDenied):
            client.fetch_file(
                repository="other/repo", path="backend/app/main.py", ref=COMMIT
            )

    def test_no_client_is_created_or_credentials_are_assumed(self):
        with self.assertRaises(ValueError):
            WhetzyGitHubReadAdapter(gateway=self.gateway, client=None)

    def test_owner_source_read_uses_one_fgt_grant_and_audits_owner_identity(self):
        purpose="owner_source_read:initial-review:path_sha256:" + ("b" * 64)
        self.gateway.create_read_grant(
            owner_token=self.owner_token,
            grant_id="owner-grant",
            agent_id="FGT",
            resource="github.repository.source",
            target_repository="Neopram/whetzy",
            target_ref=COMMIT,
            environment="github_read_only",
            purpose=purpose,
            data_class="internal",
            expires_at=(datetime.now(timezone.utc)+timedelta(minutes=5)).isoformat(),
            max_calls=1,
            reason_ref="owner:direct-observation",
        )
        result=self.adapter.read_source_file_for_owner(
            owner_token=self.owner_token,
            grant_id="owner-grant",
            request_id="owner-read-1",
            path="backend/app/main.py",
            commit_sha=COMMIT,
            purpose=purpose,
        )
        self.assertEqual("print('safe')\\n",result["content"])
        self.assertEqual("FGT",result["authorization"]["principal_id"])
        self.assertEqual("owner_invoked",result["authorization"]["authorization_mode"])
        self.assertFalse(result["model_ingestion_allowed"])
        events=self.ledger.list_events(limit=20,latest=True)
        completed=next(e for e in events if e.event_type=="whetzy.source_read_completed")
        self.assertEqual("FGT",completed.actor_id)
        self.assertEqual("owner-session",completed.actor_version)
        self.assertEqual("owner_invoked",completed.payload["authorization_mode"])
        with sqlite3.connect(self.db) as db:
            row=db.execute("SELECT enabled,calls_used,max_calls FROM whetzy_access_grants WHERE grant_id='owner-grant'").fetchone()
        self.assertEqual((1,1,1),row)

if __name__ == "__main__":
    unittest.main()
