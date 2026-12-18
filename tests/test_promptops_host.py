import sqlite3
import tempfile
import unittest
from contextlib import contextmanager, nullcontext
from pathlib import Path

from wi.ledger import EventLedger
from wi.owner_auth import OwnerAuthenticationError, OwnerSessionAuthority
from wi.promptops_governance import PromptOpsRegistry, build_effective_prompt_bundle
from wi.promptops_host import PromptOpsHostAdapter, RepositoryObservation


class StaticInspector:
    def __init__(self, observation):
        self.observation = observation
        self.calls = 0
        self.read_requests = []

    def locked_observation(self):
        self.calls += 1
        return nullcontext(self.observation)

    def read_source_blobs(self, observation, paths):
        self.read_requests.append(tuple(paths))
        return {path: (self.observation.repository_root / path).read_bytes() for path in paths}

    def verify_observation(self, observation):
        return observation == self.observation


class PromptOpsHostAdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.database = self.root / "wi.sqlite3"
        self.ledger = EventLedger(self.database)
        self.registry = PromptOpsRegistry(self.database, self.ledger)
        self.secret = bytes(range(32))
        self.owner_sessions = OwnerSessionAuthority(
            self.secret, self.database, owner_id="FGT", ttl_seconds=300
        )
        self.token = self.owner_sessions.issue()
        self.repo_root = self.root / "repository"
        (self.repo_root / "docs" / "promptops").mkdir(parents=True)
        (self.repo_root / "README.md").write_text("# WI\n", encoding="utf-8")
        (self.repo_root / "docs" / "promptops" / "MASTER_PROMPT.md").write_text(
            "# Master prompt\nUse evidence and keep work bounded.\n", encoding="utf-8"
        )
        self.observation = RepositoryObservation(
            repository="Neopram/whetzy-intelligence",
            branch="promptops/engine-foundation-2026-12-18",
            head_sha="a" * 40,
            repository_root=self.repo_root,
            is_clean=True,
        )
        self.inspector = StaticInspector(self.observation)
        self.adapter = PromptOpsHostAdapter(
            repo_root=self.repo_root,
            registry=self.registry,
            owner_sessions=self.owner_sessions,
            inspector=self.inspector,
            allowed_sources=["README.md", "docs/promptops/MASTER_PROMPT.md"],
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_context_capture_derives_identity_and_audits_in_same_database(self):
        snapshot = self.adapter.capture_context(
            self.token, requested_sources=["README.md", "docs/promptops/MASTER_PROMPT.md"]
        )
        self.assertEqual(snapshot["created_by"], "FGT")
        self.assertEqual(snapshot["repository"], "Neopram/whetzy-intelligence")
        self.assertEqual(snapshot["head_sha"], "a" * 40)
        with sqlite3.connect(self.database) as db:
            rows = db.execute(
                "SELECT actor_id,event_type FROM ledger_events WHERE domain='promptops'"
            ).fetchall()
        self.assertEqual(rows, [("FGT", "promptops.context_snapshot.recorded")])

    def test_invalid_owner_session_is_rejected_before_repository_inspection(self):
        with self.assertRaises(OwnerAuthenticationError):
            self.adapter.capture_context(
                "not-a-session", requested_sources=["README.md"]
            )
        self.assertEqual(self.inspector.calls, 0)

    def test_request_cannot_enlarge_host_source_allowlist(self):
        with self.assertRaisesRegex(PermissionError, "not allowlisted"):
            self.adapter.capture_context(
                self.token, requested_sources=["README.md", "private.md"]
            )
        with sqlite3.connect(self.database) as db:
            count = db.execute(
                "SELECT COUNT(*) FROM promptops_context_snapshots"
            ).fetchone()[0]
        self.assertEqual(count, 0)
        self.assertEqual(self.inspector.read_requests, [])

    def test_revocation_between_preflight_and_write_is_fenced_in_write_transaction(self):
        class RevokingInspector:
            def __init__(inner_self, authority, token, observation):
                inner_self.authority = authority
                inner_self.token = token
                inner_self.observation = observation

            @contextmanager
            def locked_observation(inner_self):
                inner_self.authority.revoke(inner_self.token)
                yield inner_self.observation

            def read_source_blobs(inner_self, observation, paths):
                return {
                    path: (inner_self.observation.repository_root / path).read_bytes()
                    for path in paths
                }

            def verify_observation(inner_self, observation):
                return observation == inner_self.observation

        revoking = RevokingInspector(
            self.owner_sessions, self.token, self.observation
        )
        adapter = PromptOpsHostAdapter(
            repo_root=self.repo_root,
            registry=self.registry,
            owner_sessions=self.owner_sessions,
            inspector=revoking,
            allowed_sources=["README.md"],
        )
        with self.assertRaises(OwnerAuthenticationError):
            adapter.capture_context(self.token, requested_sources=["README.md"])
        with sqlite3.connect(self.database) as db:
            count = db.execute(
                "SELECT COUNT(*) FROM promptops_context_snapshots"
            ).fetchone()[0]
        self.assertEqual(count, 0)

    def test_adapter_rejects_mismatched_registry_and_owner_database(self):
        other_database = self.root / "other.sqlite3"
        other_authority = OwnerSessionAuthority(
            bytes(reversed(range(32))), other_database, owner_id="FGT"
        )
        with self.assertRaisesRegex(ValueError, "share one database"):
            PromptOpsHostAdapter(
                repo_root=self.repo_root,
                registry=self.registry,
                owner_sessions=other_authority,
                inspector=self.inspector,
                allowed_sources=["README.md"],
            )

    def test_adapter_rejects_other_repository_observation(self):
        wrong = RepositoryObservation(
            repository="Neopram/whetzy",
            branch="main",
            head_sha="a" * 40,
            repository_root=self.repo_root,
            is_clean=True,
        )
        adapter = PromptOpsHostAdapter(
            repo_root=self.repo_root,
            registry=self.registry,
            owner_sessions=self.owner_sessions,
            inspector=StaticInspector(wrong),
            allowed_sources=["README.md"],
        )
        with self.assertRaises(PermissionError):
            adapter.capture_context(self.token, requested_sources=["README.md"])

    def test_dirty_checkout_observation_is_rejected(self):
        dirty = RepositoryObservation(
            repository="Neopram/whetzy-intelligence",
            branch="promptops/engine-foundation-2026-12-18",
            head_sha="a" * 40,
            repository_root=self.repo_root,
            is_clean=False,
        )
        adapter = PromptOpsHostAdapter(
            repo_root=self.repo_root,
            registry=self.registry,
            owner_sessions=self.owner_sessions,
            inspector=StaticInspector(dirty),
            allowed_sources=["README.md"],
        )
        with self.assertRaisesRegex(PermissionError, "clean, locked checkout"):
            adapter.capture_context(self.token, requested_sources=["README.md"])

    def test_bundle_pin_is_owner_authenticated_but_does_not_activate(self):
        snapshot = self.adapter.capture_context(
            self.token, requested_sources=["docs/promptops/MASTER_PROMPT.md"]
        )
        prompt_hash = snapshot["sources"][0]["content_sha256"]
        bundle = build_effective_prompt_bundle(
            [{
                "prompt_id": "WI-PO-00",
                "version": "1.1.0",
                "prompt_class": "CONSTITUTIONAL_CORE",
                "source_ref": f"git:{'a' * 40}:docs/promptops/MASTER_PROMPT.md",
                "content_sha256": prompt_hash,
            }],
            context_snapshot=snapshot,
            tool_policy_sha256="b" * 64,
            policy_sha256="c" * 64,
            created_by="FGT",
        )
        pinned = self.adapter.pin_effective_bundle(self.token, bundle)
        self.assertEqual(pinned["bundle_sha256"], bundle["bundle_sha256"])
        self.assertFalse(hasattr(self.adapter, "activate_prompt"))

    def test_proposal_creator_is_derived_from_session_not_request(self):
        proposal = {
            "proposal_id": "host-proposal-001",
            "prompt_id": "WI-SPECIALIST-REVIEWER",
            "prompt_class": "SPECIALIST_WORKFLOW",
            "base_version": "1.0.0",
            "proposed_version": "1.1.0",
            "base_content_sha256": "d" * 64,
            "proposed_content": "Review evidence, record risks, and state limits.",
            "change_summary": "Add explicit evidence and limitation checks.",
            "evidence_refs": ["git:review:docs/reviewer.md"],
            "changes_authority": False,
            "changes_permissions": False,
            "requires_owner_approval": True,
            "requires_independent_review": True,
            "activation_state": "PROPOSED",
        }
        created = self.adapter.submit_change_proposal(self.token, proposal)
        self.assertEqual(created["created_by"], "FGT")
        self.assertEqual(created["activation_state"], "PROPOSED")
        self.assertFalse(hasattr(self.adapter, "approve_prompt"))
        self.assertFalse(hasattr(self.adapter, "activate_prompt"))

    def test_request_cannot_spoof_proposal_creator(self):
        proposal = {
            "proposal_id": "host-proposal-spoof",
            "prompt_id": "WI-SPECIALIST-REVIEWER",
            "prompt_class": "SPECIALIST_WORKFLOW",
            "base_version": "1.0.0",
            "proposed_version": "1.1.0",
            "base_content_sha256": "d" * 64,
            "proposed_content": "Review evidence and state limitations.",
            "change_summary": "A proposal with a forged actor.",
            "evidence_refs": ["git:review:docs/reviewer.md"],
            "created_by": "UNTRUSTED-AGENT",
            "changes_authority": False,
            "changes_permissions": False,
            "requires_owner_approval": True,
            "requires_independent_review": True,
            "activation_state": "PROPOSED",
        }
        with self.assertRaisesRegex(PermissionError, "derived from the authenticated Owner"):
            self.adapter.submit_change_proposal(self.token, proposal)


if __name__ == "__main__":
    unittest.main()
