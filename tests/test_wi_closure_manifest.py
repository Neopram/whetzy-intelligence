"""Tests for the WI technical-closure manifest validator."""
from __future__ import annotations

import copy
import unittest

from scripts.wi_closure_manifest import validate_document


def sample_manifest():
    return {
        "schema_version": "1.0.0",
        "repository": "Neopram/whetzy-intelligence",
        "target_scope": ["src", "tests"],
        "completion_policy": {
            "unit": "requirement",
            "pass_requires": ["exact_sha_execution"],
            "disallow_inference_from": ["file_presence"],
            "unresolved_statuses": ["BLOCKED"],
        },
        "workstreams": [
            {
                "id": "W00", "title": "Baseline", "status": "IN_PROGRESS",
                "dependencies": [], "domains": ["git"],
                "objective": "Preserve the exact baseline.",
                "acceptance": ["Branch and SHA are recorded."],
            },
            {
                "id": "W01", "title": "Inventory", "status": "NOT_STARTED",
                "dependencies": ["W00"], "domains": ["source"],
                "objective": "Map the source tree.",
                "acceptance": ["Every in-scope file is classified."],
            },
        ],
    }


class ClosureManifestTests(unittest.TestCase):
    def test_valid_dependency_graph_has_topological_order(self):
        result = validate_document(sample_manifest())
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["topological_order"], ["W00", "W01"])
        self.assertEqual(result["summary"]["workstream_count"], 2)

    def test_duplicate_ids_are_rejected(self):
        document = sample_manifest()
        document["workstreams"].append(copy.deepcopy(document["workstreams"][0]))
        result = validate_document(document)
        self.assertTrue(any("duplicate workstream id" in e for e in result["errors"]))

    def test_missing_dependency_is_rejected(self):
        document = sample_manifest()
        document["workstreams"][1]["dependencies"] = ["W99"]
        result = validate_document(document)
        self.assertTrue(any("missing dependency W99" in e for e in result["errors"]))

    def test_dependency_cycle_is_rejected(self):
        document = sample_manifest()
        document["workstreams"][0]["dependencies"] = ["W01"]
        result = validate_document(document)
        self.assertTrue(any("dependency cycle" in e for e in result["errors"]))

    def test_invalid_status_and_empty_acceptance_are_rejected(self):
        document = sample_manifest()
        document["workstreams"][1]["status"] = "DONE"
        document["workstreams"][1]["acceptance"] = []
        result = validate_document(document)
        self.assertTrue(any("invalid status" in e for e in result["errors"]))
        self.assertTrue(any("acceptance criteria" in e for e in result["errors"]))

    def test_self_dependency_is_rejected(self):
        document = sample_manifest()
        document["workstreams"][0]["dependencies"] = ["W00"]
        result = validate_document(document)
        self.assertTrue(any("self-dependency" in e for e in result["errors"]))


if __name__ == "__main__":
    unittest.main()
