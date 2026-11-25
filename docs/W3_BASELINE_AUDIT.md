# W3 baseline audit — memory, identity and evolution

**Date:** 2026-11-25  
**Branch:** `feature/master-continuation-execution-program`  
**Base snapshot:** `feae8275b07a8144de6ee6b452075381812c451a`  
**Disposition:** W3 implementation may proceed; this audit is not an acceptance or readiness report.

## Existing foundations confirmed in source

| Area | Existing implementation | Boundary |
|---|---|---|
| Runtime identity | `AgentPrincipal`, `SessionAuthority` in `src/wi/runtime.py` | Canonical runtime identity and short-lived/revocable sessions; profile metadata must not mutate grants |
| Profiles | `ProfileStore` in `src/wi/profiles.py` | Versioned descriptive profiles and UNKNOWN-by-default behavioral observations; not yet a governed activation workflow |
| Encrypted context | `ContextRegistry` in `src/wi/context_registry.py` | Encrypted content, source hash, provenance, ACL, compartment/data-class policy, allowlist, expiry and read audit |
| Candidate artifacts | `ArtifactStore` in `src/wi/runtime.py` | Immutable SHA-256 content-addressed snapshots; not encrypted and therefore unsuitable for sensitive memory payloads |
| Institutional decisions | `InstitutionalGovernanceEngine` and W2 decision journal | Canonical docket, resolution, Owner ratification and dissent history |
| Generic learning prototype | `LearningMemory` in `src/wi/learning_memory.py` | Legacy prototype only; not a complete W3 memory lifecycle |

## Material gaps discovered

1. This gap has been addressed in the current branch: legacy caller-supplied identity mutation entrypoints are disabled; authenticated Owner/runtime session methods derive the actor from verified sessions.
2. Profile history is versioned, but there is no complete profile candidate → independent evaluation → FGT approval → activation-state workflow. Runtime principals remain a separate source and must remain unchanged in W3.1.
3. `LearningMemory.propose`, `review` and `promote` trust supplied author/reviewer/Owner identifiers. They do not verify SessionAuthority sessions.
4. Learning proposal evidence references are accepted as strings; the prototype does not resolve them against EventLedger, MissionStore or ArtifactStore.
5. Prototype retrieval checks caller-supplied compartments but is not bound to an authenticated runtime principal or ContextRegistry data-class/expiry ACL.
6. Prototype content metadata is stored separately from ContextRegistry. W3 must not extend that into a second plaintext memory content store.
7. Existing ContextRegistry publication is Owner-only and fails closed without encryption. Agent-created memory therefore needs a proposal/review boundary before Owner publication.
8. The W3 plan originally referenced G3-01..G3-10, but those IDs are already assigned to the Opportunity and Revenue Engine. W3 controls are now uniquely named MEM-01..MEM-10.

## Implementation order

1. Harden and extend the existing ProfileStore without changing AgentPrincipal or runtime grants.
2. Introduce the typed memory index over ContextRegistry, with session-bound retrieval.
3. Add verified event/mission/artifact ingestion and explicit semantic review.
4. Add immutable skill/profile candidates and deterministic evaluation metadata.
5. Add reflection, supersession/retention and Owner workspace.
6. Update MEM-01..MEM-10 evidence incrementally. Tests are authored only; do not execute them before the final integrated verification wave.

## Non-negotiable limits

- FGT remains the sole final authority.
- No agent may self-approve, self-promote, change its runtime principal, grant itself tools, change clearance or expand its compartments.
- No cross-agent access without explicit ACL/allowlist.
- No sensitive memory content in the unencrypted ArtifactStore.
- No paid APIs, external vector service, production self-modification, Whetzy repo changes or Whetzy autonomy changes.
- W1/W2 residual gates remain open; no test/CI/merge/deployment is performed in W3.


## W3.1 current-source verification update

The current branch implementation now provides authenticated profile administration and immutable descriptive versioning:

- `ProfileStore.__init__` accepts both OwnerSessionAuthority and runtime SessionAuthority dependencies; RuntimeHost passes the Owner authority at construction and binds runtime sessions after creation.
- `assign_runtime_version_authenticated` verifies FGT Owner session, records parent version/change kind/approval reference and explicitly records that runtime activation was not performed.
- `add_observation_authenticated` derives evaluator identity and runtime version from a verified runtime session and rejects self-evaluation.
- Legacy unauthenticated mutation methods deny access; immutable triggers protect profile and metadata version rows.
- `_validate_metadata` rejects authority-bearing fields so profile descriptions cannot grant capabilities.

The existing `tests/test_profiles_leadership.py` still used the disabled legacy methods at the time of audit. The test file is being aligned with the authenticated API; tests remain NOT EXECUTED.
