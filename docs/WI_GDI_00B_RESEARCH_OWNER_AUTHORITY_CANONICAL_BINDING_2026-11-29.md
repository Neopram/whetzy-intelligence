# WI GDI-00B — ResearchIntelligence canonical Owner authority binding

**Date:** 2026-11-29  
**Repository:** `Neopram/whetzy-intelligence`  
**Canonical line:** PR #25 — `integration/wi-single-release-2026-11-28`  
**Scope:** Mission Control / RuntimeHost composition guard and negative regression source. Static inspection plus source edits; no tests or runtime execution.

## 1. Finding

ResearchIntelligence's authenticated promotion path verifies an OwnerSessionAuthority on the same SQLite transaction as promotion. Mission Control's startup path assigns `httpd.owner_sessions` to `httpd.research_intelligence.owner_sessions`, and RuntimeHost supplies an OwnerGrantedReviewerAuthority bound to the same database, canonical Owner authority and RuntimeHost SessionAuthority.

Before this change, `attach_runtime_host()` checked that the reviewer authority used Mission Control's exact OwnerSessionAuthority, but did not independently require the ResearchIntelligence service itself to hold that exact object. A substituted ResearchIntelligence authority could therefore survive composition checks even when the reviewer authority was canonical. The normal startup constructor currently assigns the correct object; the missing protection was at the attachment boundary.

## 2. Change

- The research attachment gate now requires `research.owner_sessions is server.owner_sessions` by object identity, in addition to the existing reviewer database, Owner ID, RuntimeHost SessionAuthority and reviewer OwnerSessionAuthority checks.
- The check runs before the in-memory attachment commit. A mismatch raises a fail-closed RuntimeError; the verifier, coordination token verifier, runtime-host reference and reviewer-authority attachment remain untouched.
- Added `test_runtime_host_attach_rejects_research_owner_authority_substitution_without_partial_mutation` in `tests/test_mission_control.py`.

## 3. Boundaries preserved

- No second Owner authority or reviewer registry was introduced.
- No ResearchIntelligence write/read method was changed.
- No research HTTP route, agent tool or worker was added.
- No graph compartment policy was inferred from Owner identity.
- No EventLedger history, schema or persisted data was changed.
- Existing legacy service primitives remain trusted internal interfaces; this change only hardens object composition.

## 4. Verification status

- Source edits were committed to the existing PR #25 integration branch.
- Regression is **AUTHORED / NOT EXECUTED**.
- No tests, scripts, Actions, runtime, workers, providers, paid services, financial operations, deployment, merge or Whetzy writes were executed or activated.
- This is not a GDI-00B closure or acceptance PASS. Exact-SHA local verification and independent review remain required.

## 5. Next work

1. Complete method-to-caller classification for KnowledgeStore and ResearchIntelligence using the existing AST inventory, then manually resolve every candidate.
2. Verify production caller authority for research intake, evidence submission/review, assessment, promotion and raw reads.
3. Review KnowledgeStore Owner-ID legacy entry points and connector/reviewer boundaries without converting all ingestion to Owner-only.
4. Trace InstitutionalGraph raw references and define compartment-aware policy from the canonical clearance contract before adding agent-facing access.
5. Keep all unexecuted tests clearly labelled and update the handoff/index after each implementation tranche.
