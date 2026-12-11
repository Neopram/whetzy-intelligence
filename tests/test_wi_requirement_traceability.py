"""Regression tests for requirement-level WI closure traceability."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.wi_requirement_traceability import audit


def sample_documents():
    manifest = {
        "schema_version": "1.0.0",
        "repository": "Neopram/whetzy-intelligence",
        "branch": "execution/wi-code-config-closure-2026-12-04",
        "workstreams": [
            {
                "id": "W00",
                "title": "Baseline",
                "status": "IN_PROGRESS",
                "dependencies": [],
                "domains": ["git"],
                "objective": "Preserve the exact baseline.",
                "acceptance": ["Branch and SHA are recorded."],
            },
            {
                "id": "W01",
                "title": "Inventory",
                "status": "NOT_STARTED",
                "dependencies": ["W00"],
                "domains": ["source"],
                "objective": "Map the source tree.",
                "acceptance": ["Every in-scope file is classified."],
            },
        ],
    }
    registry = {
        "schema_version": "1.0.0",
        "registry_id": "WI_REQUIREMENT_TRACEABILITY",
        "repository": "Neopram/whetzy-intelligence",
        "source_manifest": "config/wi_code_closure_workstreams.json",
        "candidate_branch": manifest["branch"],
        "candidate_sha": "a" * 40,
        "status_vocabulary": [
            "DISCOVERED", "IMPLEMENTATION_IN_PROGRESS", "IMPLEMENTED",
            "INTEGRATED", "VERIFIED", "BLOCKED", "DEFERRED", "NOT_APPLICABLE"
        ],
        "evidence_policy": {
            "verified_requires": ["implementation_refs", "contract_refs", "evidence_refs"],
            "evidence_must_bind_exact_sha": True,
            "empty_refs_never_imply_completion": True,
            "author_cannot_self_certify_high_risk": True,
        },
        "summary": {
            "requirement_count": 2,
            "workstream_count": 2,
            "status": "IMPLEMENTATION_IN_PROGRESS",
            "status_counts": {"DISCOVERED": 2},
        },
        "requirements": [
            {
                "requirement_id": "W00-R01",
                "workstream_id": "W00",
                "statement": "Branch and SHA are recorded.",
                "status": "DISCOVERED",
                "implementation_refs": [],
                "contract_refs": [],
                "evidence_refs": [],
                "independent_review": "NOT_REQUIRED_YET",
                "notes": "Not yet assessed.",
            },
            {
                "requirement_id": "W01-R01",
                "workstream_id": "W01",
                "statement": "Every in-scope file is classified.",
                "status": "DISCOVERED",
                "implementation_refs": [],
                "contract_refs": [],
                "evidence_refs": [],
                "independent_review": "NOT_REQUIRED_YET",
                "notes": "Not yet assessed.",
            },
        ],
    }
    return manifest, registry


class RequirementTraceabilityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "config").mkdir()
        self.manifest, self.registry = sample_documents()
        self.write_documents()

    def write_documents(self) -> None:
        (self.root / "config/wi_code_closure_workstreams.json").write_text(
            json.dumps(self.manifest), encoding="utf-8"
        )
        (self.root / "config/wi_requirement_traceability.json").write_text(
            json.dumps(self.registry), encoding="utf-8"
        )

    def refresh_summary(self) -> None:
        counts: dict[str, int] = {}
        for item in self.registry["requirements"]:
            state = item["status"]
            counts[state] = counts.get(state, 0) + 1
        self.registry["summary"]["status_counts"] = counts
        self.registry["summary"]["requirement_count"] = len(self.registry["requirements"])
        self.registry["summary"]["workstream_count"] = len(self.manifest["workstreams"])

    def result(self):
        self.write_documents()
        return audit(self.root)

    def test_consistent_registry_passes(self) -> None:
        result = self.result()
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["summary"]["requirement_count"], 2)

    def test_candidate_branch_must_match_manifest(self) -> None:
        self.registry["candidate_branch"] = "another-branch"
        result = self.result()
        self.assertTrue(any("candidate_branch" in error for error in result["errors"]))

    def test_candidate_sha_must_be_full_git_sha(self) -> None:
        self.registry["candidate_sha"] = "not-a-sha"
        result = self.result()
        self.assertTrue(any("candidate_sha" in error for error in result["errors"]))

    def test_summary_counts_must_match_requirement_states(self) -> None:
        self.registry["summary"]["status_counts"] = {"DISCOVERED": 1}
        result = self.result()
        self.assertTrue(any("summary status_counts" in error for error in result["errors"]))

    def test_not_started_workstream_cannot_contain_progressed_requirements(self) -> None:
        self.manifest["workstreams"][0]["status"] = "NOT_STARTED"
        self.registry["requirements"][0]["status"] = "IMPLEMENTATION_IN_PROGRESS"
        self.refresh_summary()
        result = self.result()
        self.assertTrue(any("NOT_STARTED conflicts" in error for error in result["errors"]))

    def test_pass_workstream_requires_verified_children(self) -> None:
        self.manifest["workstreams"][0]["status"] = "PASS"
        result = self.result()
        self.assertTrue(any("PASS requires every requirement" in error for error in result["errors"]))

    def test_verified_requirement_requires_implementation_contract_and_evidence(self) -> None:
        self.registry["requirements"][0]["status"] = "VERIFIED"
        self.refresh_summary()
        result = self.result()
        errors = result["errors"]
        self.assertTrue(any("VERIFIED requires implementation_refs" in error for error in errors))
        self.assertTrue(any("VERIFIED requires contract_refs" in error for error in errors))
        self.assertTrue(any("VERIFIED requires evidence_refs" in error for error in errors))

    def test_requirement_statement_must_match_manifest(self) -> None:
        self.registry["requirements"][0]["statement"] = "A different acceptance condition."
        result = self.result()
        self.assertTrue(any("acceptance mismatch" in error for error in result["errors"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
