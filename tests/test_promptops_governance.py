import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from wi.ledger import EventLedger
from wi.promptops_governance import (
    PromptOpsRegistry,
    PromptOpsValidationError,
    build_context_snapshot,
    build_effective_prompt_bundle,
    sha256_text,
    validate_prompt_change_proposal,
    verify_context_snapshot,
    verify_effective_prompt_bundle,
)


class PromptOpsGovernanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.database = self.root / "wi.sqlite3"
        self.ledger = EventLedger(self.database)
        self.registry = PromptOpsRegistry(self.database, self.ledger)
        self.repo_root = self.root / "repo"
        (self.repo_root / "docs" / "promptops").mkdir(parents=True)
        (self.repo_root / "README.md").write_text("# WI\n", encoding="utf-8")
        (self.repo_root / "docs" / "promptops" / "MASTER_PROMPT.md").write_text(
            "# Master prompt\nDo bounded work with evidence.\n", encoding="utf-8"
        )
        self.head_sha = "a" * 40

    def tearDown(self):
        self.temp.cleanup()

    def make_snapshot(self):
        return build_context_snapshot(
            self.repo_root,
            repository="Neopram/whetzy-intelligence",
            branch="promptops/engine-foundation-2026-12-18",
            expected_head_sha=self.head_sha,
            observed_head_sha=self.head_sha,
            requested_sources=["README.md", "docs/promptops/MASTER_PROMPT.md"],
            allowlisted_sources=["README.md", "docs/promptops/MASTER_PROMPT.md"],
            created_by="session-001",
        )

    def make_bundle(self, snapshot):
        master_hash = next(
            item["content_sha256"] for item in snapshot["sources"]
            if item["path"] == "docs/promptops/MASTER_PROMPT.md"
        )
        return build_effective_prompt_bundle(
            [{
                "prompt_id": "WI-PO-00",
                "version": "1.1.0",
                "prompt_class": "CONSTITUTIONAL_CORE",
                "source_ref": f"git:{self.head_sha}:docs/promptops/MASTER_PROMPT.md",
                "content_sha256": master_hash,
            }],
            context_snapshot=snapshot,
            tool_policy_sha256="b" * 64,
            policy_sha256="c" * 64,
            created_by="session-001",
        )

    def make_proposal(self, **overrides):
        proposal = {
            "proposal_id": "proposal-001",
            "prompt_id": "WI-SPECIALIST-REVIEWER",
            "prompt_class": "SPECIALIST_WORKFLOW",
            "base_version": "1.0.0",
            "proposed_version": "1.1.0",
            "base_content_sha256": "d" * 64,
            "proposed_content": "Review source evidence, identify risks, and report exact limitations.",
            "change_summary": "Add explicit evidence and limitation checks.",
            "evidence_refs": ["git:review-commit:docs/reviewer.md", "audit:review-001"],
            "created_by": "prompt-author",
            "changes_authority": False,
            "changes_permissions": False,
            "requires_owner_approval": True,
            "requires_independent_review": True,
            "activation_state": "PROPOSED",
        }
        proposal.update(overrides)
        return proposal

    def test_context_snapshot_is_pinned_and_verifiable(self):
        snapshot = self.make_snapshot()
        self.assertTrue(verify_context_snapshot(snapshot))
        stored = self.registry.save_context_snapshot(snapshot, actor_id="session-001")
        self.assertEqual(stored["context_sha256"], snapshot["context_sha256"])
        self.assertEqual(stored["head_sha"], self.head_sha)

    def test_context_snapshot_rejects_head_drift(self):
        with self.assertRaisesRegex(PromptOpsValidationError, "HEAD drift"):
            build_context_snapshot(
                self.repo_root,
                repository="Neopram/whetzy-intelligence",
                branch="feature/test",
                expected_head_sha="a" * 40,
                observed_head_sha="b" * 40,
                requested_sources=["README.md"],
                allowlisted_sources=["README.md"],
                created_by="session-001",
            )

    def test_context_snapshot_rejects_other_repository(self):
        with self.assertRaises(PermissionError):
            build_context_snapshot(
                self.repo_root,
                repository="Neopram/whetzy",
                branch="feature/test",
                expected_head_sha=self.head_sha,
                observed_head_sha=self.head_sha,
                requested_sources=["README.md"],
                allowlisted_sources=["README.md"],
                created_by="session-001",
            )

    def test_context_snapshot_requires_allowlisted_source(self):
        with self.assertRaises(PermissionError):
            build_context_snapshot(
                self.repo_root,
                repository="Neopram/whetzy-intelligence",
                branch="feature/test",
                expected_head_sha=self.head_sha,
                observed_head_sha=self.head_sha,
                requested_sources=["README.md"],
                allowlisted_sources=["docs/promptops/MASTER_PROMPT.md"],
                created_by="session-001",
            )

    def test_context_snapshot_rejects_path_traversal(self):
        with self.assertRaises(PromptOpsValidationError):
            build_context_snapshot(
                self.repo_root,
                repository="Neopram/whetzy-intelligence",
                branch="feature/test",
                expected_head_sha=self.head_sha,
                observed_head_sha=self.head_sha,
                requested_sources=["../outside.md"],
                allowlisted_sources=["../outside.md"],
                created_by="session-001",
            )

    def test_context_snapshot_rejects_symlink_sources(self):
        target = self.repo_root / "README.md"
        link = self.repo_root / "docs" / "promptops" / "linked.md"
        link.symlink_to(target)
        with self.assertRaisesRegex(PromptOpsValidationError, "symbolic link"):
            build_context_snapshot(
                self.repo_root,
                repository="Neopram/whetzy-intelligence",
                branch="feature/test",
                expected_head_sha=self.head_sha,
                observed_head_sha=self.head_sha,
                requested_sources=["docs/promptops/linked.md"],
                allowlisted_sources=["docs/promptops/linked.md"],
                created_by="session-001",
            )

    def test_context_snapshot_rejects_secret_material(self):
        (self.repo_root / "docs" / "promptops" / "unsafe.md").write_text(
            "api_key = " + ("A" * 24), encoding="utf-8"
        )
        with self.assertRaisesRegex(PromptOpsValidationError, "secret material"):
            build_context_snapshot(
                self.repo_root,
                repository="Neopram/whetzy-intelligence",
                branch="feature/test",
                expected_head_sha=self.head_sha,
                observed_head_sha=self.head_sha,
                requested_sources=["docs/promptops/unsafe.md"],
                allowlisted_sources=["docs/promptops/unsafe.md"],
                created_by="session-001",
            )

    def test_context_snapshot_digest_detects_mutation(self):
        snapshot = self.make_snapshot()
        snapshot["sources"][0]["content"] += "tampered"
        with self.assertRaises(PromptOpsValidationError):
            verify_context_snapshot(snapshot)

    def test_bundle_pins_context_policy_and_prompt_hashes(self):
        snapshot = self.make_snapshot()
        bundle = self.make_bundle(snapshot)
        self.assertTrue(verify_effective_prompt_bundle(bundle))
        self.registry.save_context_snapshot(snapshot, actor_id="session-001")
        stored = self.registry.pin_effective_bundle(bundle, actor_id="session-001")
        self.assertEqual(stored["bundle_sha256"], bundle["bundle_sha256"])

    def test_bundle_rejects_prompt_content_hash_not_in_snapshot(self):
        snapshot = self.make_snapshot()
        with self.assertRaisesRegex(PromptOpsValidationError, "does not match captured source"):
            build_effective_prompt_bundle(
                [{
                    "prompt_id": "WI-PO-00",
                    "version": "1.1.0",
                    "prompt_class": "CONSTITUTIONAL_CORE",
                    "source_ref": f"git:{self.head_sha}:docs/promptops/MASTER_PROMPT.md",
                    "content_sha256": "e" * 64,
                }],
                context_snapshot=snapshot,
                tool_policy_sha256="b" * 64,
                policy_sha256="c" * 64,
                created_by="session-001",
            )

    def test_bundle_rejects_duplicate_prompt_ids(self):
        snapshot = self.make_snapshot()
        master_hash = next(
            item["content_sha256"] for item in snapshot["sources"]
            if item["path"] == "docs/promptops/MASTER_PROMPT.md"
        )
        components = [{
            "prompt_id": "WI-PO-00",
            "version": "1.1.0",
            "prompt_class": "CONSTITUTIONAL_CORE",
            "source_ref": "git:" + self.head_sha + ":docs/promptops/MASTER_PROMPT.md",
            "content_sha256": master_hash,
        }] * 2
        with self.assertRaisesRegex(PromptOpsValidationError, "duplicate prompt_id"):
            build_effective_prompt_bundle(
                components, context_snapshot=snapshot,
                tool_policy_sha256="b" * 64, policy_sha256="c" * 64,
                created_by="session-001",
            )

    def test_bundle_digest_detects_mutation(self):
        bundle = self.make_bundle(self.make_snapshot())
        bundle["tool_policy_sha256"] = "e" * 64
        with self.assertRaises(PromptOpsValidationError):
            verify_effective_prompt_bundle(bundle)

    def test_proposal_requires_monotonic_version_and_evidence(self):
        with self.assertRaises(PromptOpsValidationError):
            validate_prompt_change_proposal(self.make_proposal(proposed_version="1.0.0"))
        with self.assertRaises(PromptOpsValidationError):
            validate_prompt_change_proposal(self.make_proposal(evidence_refs=[]))

    def test_ephemeral_context_and_child_prompts_cannot_enter_persistent_proposal_store(self):
        for prompt_class in ("TASK_CONTEXT", "EPHEMERAL_CHILD_PROMPT"):
            with self.subTest(prompt_class=prompt_class):
                with self.assertRaises(PromptOpsValidationError):
                    validate_prompt_change_proposal(self.make_proposal(prompt_class=prompt_class))

    def test_proposal_cannot_change_authority_or_permissions(self):
        with self.assertRaises(PermissionError):
            validate_prompt_change_proposal(self.make_proposal(changes_authority=True))
        with self.assertRaises(PermissionError):
            validate_prompt_change_proposal(self.make_proposal(changes_permissions=True))

    def test_protected_prompt_class_requires_security_review_tier(self):
        proposal = validate_prompt_change_proposal(self.make_proposal(
            prompt_class="SECURITY_AND_AUTHORITY",
            prompt_id="WI-SECURITY-CORE",
        ))
        self.assertEqual(proposal["review_tier"], "OWNER_AND_INDEPENDENT_SECURITY_REVIEW")
        self.assertEqual(proposal["activation_state"], "PROPOSED")

    def test_persistent_proposal_cannot_be_submitted_without_review_gates(self):
        with self.assertRaises(PermissionError):
            validate_prompt_change_proposal(self.make_proposal(requires_owner_approval=False))
        with self.assertRaises(PermissionError):
            validate_prompt_change_proposal(self.make_proposal(activation_state="ACTIVE"))

    def test_proposal_storage_is_append_only_and_audited(self):
        proposal = self.registry.create_proposal(
            self.make_proposal(), actor_id="prompt-author"
        )
        self.assertEqual(proposal["activation_state"], "PROPOSED")
        self.assertEqual(proposal["proposed_content_sha256"], sha256_text(proposal["proposed_content"]))
        with sqlite3.connect(self.database) as db:
            events = db.execute(
                "SELECT event_type FROM ledger_events WHERE domain='promptops'"
            ).fetchall()
        self.assertIn(("promptops.prompt_change.proposed",), events)

    def test_author_cannot_evaluate_own_proposal(self):
        self.registry.create_proposal(self.make_proposal(), actor_id="prompt-author")
        with self.assertRaises(PermissionError):
            self.registry.record_evaluation(
                evaluation_id="eval-001", proposal_id="proposal-001",
                evaluator_id="prompt-author", profile_id="golden-set-v1",
                result="PASS", report_sha256="f" * 64, evidence_refs=["report:001"],
            )

    def test_evaluation_is_append_only_and_requires_evidence(self):
        self.registry.create_proposal(self.make_proposal(), actor_id="prompt-author")
        with self.assertRaises(PromptOpsValidationError):
            self.registry.record_evaluation(
                evaluation_id="eval-001", proposal_id="proposal-001",
                evaluator_id="reviewer-1", profile_id="golden-set-v1",
                result="PASS", report_sha256="f" * 64, evidence_refs=[],
            )
        result = self.registry.record_evaluation(
            evaluation_id="eval-001", proposal_id="proposal-001",
            evaluator_id="reviewer-1", profile_id="golden-set-v1",
            result="NOT_EXECUTED", report_sha256="f" * 64,
            evidence_refs=["report:not-executed"],
        )
        self.assertEqual(result["evaluations"][0]["result"], "NOT_EXECUTED")

    def test_registry_records_cannot_be_updated_or_deleted(self):
        snapshot = self.make_snapshot()
        self.registry.save_context_snapshot(snapshot, actor_id="session-001")
        bundle = self.make_bundle(snapshot)
        self.registry.pin_effective_bundle(bundle, actor_id="session-001")
        self.registry.create_proposal(self.make_proposal(), actor_id="prompt-author")
        self.registry.record_evaluation(
            evaluation_id="eval-001", proposal_id="proposal-001",
            evaluator_id="reviewer-1", profile_id="golden-set-v1",
            result="PASS", report_sha256="f" * 64, evidence_refs=["report:001"],
        )
        tables = [
            "promptops_context_snapshots", "promptops_effective_bundles",
            "promptops_change_proposals", "promptops_evaluations",
        ]
        with sqlite3.connect(self.database) as db:
            for table in tables:
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute(f"UPDATE {table} SET created_at=created_at")
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute(f"DELETE FROM {table}")

    def test_registry_and_ledger_must_share_file_backed_database(self):
        with self.assertRaisesRegex(ValueError, "file-backed"):
            PromptOpsRegistry(":memory:", self.ledger)
        other = self.root / "other.sqlite3"
        with self.assertRaisesRegex(ValueError, "share one database"):
            PromptOpsRegistry(other, self.ledger)

    def test_failed_ledger_append_rolls_back_context_snapshot(self):
        snapshot = self.make_snapshot()
        with patch.object(self.ledger, "append_in_transaction", side_effect=RuntimeError("ledger down")):
            with self.assertRaisesRegex(RuntimeError, "ledger down"):
                self.registry.save_context_snapshot(snapshot, actor_id="session-001")
        with sqlite3.connect(self.database) as db:
            count = db.execute("SELECT COUNT(*) FROM promptops_context_snapshots").fetchone()[0]
        self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
