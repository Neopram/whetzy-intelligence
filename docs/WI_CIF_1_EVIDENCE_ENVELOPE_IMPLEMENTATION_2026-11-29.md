# WI-CIF 1 — Evidence-Carrying Decision Envelope implementation — 2026-11-29

## Status
**IMPLEMENTED as a pure contract + DecisionJournal persistence adapter. NOT RuntimeHost-integrated. Tests AUTHORED / NOT EXECUTED.**

## Components
- `src/wi/decision_envelope.py`: deterministic validation, canonical normalization and SHA-256 digest.
- `DecisionJournal.create_from_envelope()` in `src/wi/institutional.py`: persists a validated proposal in the existing DecisionJournal and appends `decision.envelope.recorded` in the same SQLite transaction.
- `tests/test_decision_envelope.py`: contract and persistence regressions.

## Contract guarantees
- Strict top-level and nested schemas; unknown fields rejected.
- Claim-to-evidence references must resolve; evidence includes source reference, content SHA-256, source version, retrieval time, compartment, evidence type and license reference.
- Evidence compartment must match the envelope compartment; cross-compartment data mixing is rejected.
- Claims are explicitly typed (observed fact, external claim, inference, assumption, forecast, scenario) and include confidence and a falsification criterion.
- Council opinions include agent/model metadata, role, conflicts, dissent and independence status/basis.
- Declared independent reviews require at least two documented independence bases; declared different model/provider must match the actual metadata.
- READY_FOR_POLICY requires proposer, domain reviewer, red team and evidence reviewer; the red team must be independently evidenced.
- Critical/high unresolved objections block policy readiness; resolved objections require resolution evidence.
- Secret-bearing fields and agent-authored policy/permission fields are rejected.
- Expiry, timezone-aware timestamps, unique identifiers and 1 MiB maximum envelope size are enforced.
- Digest is deterministic over the normalized contract.

## Persistence behavior
DecisionJournal stores the normalized envelope and digest in its existing assumptions projection, stores evidence IDs/content digests in the evidence projection, and appends one EventLedger event in the same `BEGIN IMMEDIATE` transaction. An injected ledger failure must roll back the decision row. Duplicate envelope IDs cannot overwrite existing decisions.

## Critical trust boundary
The envelope validator validates structure and consistency, not truth. Model/provider/agent identity fields are claims until the trusted orchestrator binds them to authenticated runtime sessions. `create_from_envelope` is an internal service primitive; it must not be exposed as an unauthenticated API or MCP/A2A tool. It records a proposal only:
- no Owner approval;
- no policy grant;
- no tool permissions;
- no dispatch;
- no financial action;
- no automatic execution.

## Regression coverage authored
- deterministic digest;
- secret and unknown-field rejection;
- missing evidence and cross-compartment rejection;
- readiness role requirements;
- independent red-team metadata;
- unresolved critical objection block;
- conflict-of-interest rejection;
- timezone/expiry validation;
- DecisionJournal persistence;
- ledger-failure rollback;
- duplicate envelope rejection.

All tests are AUTHORED / NOT EXECUTED. No provider, agent, worker, runtime or external action was activated.

## Next CIF-1 integration gates
1. Bind each opinion to a real AgentRuntime run/session and immutable model/provider record.
2. Connect envelope creation to existing MissionStore/MissionPlanDispatcher and InstitutionalGovernance docket only through authenticated adapters.
3. Add blinded independent review, conflict declarations and red-team assignment from qualified Agent Academy profiles.
4. Add exact evidence-source retrieval and artifact content hashing; current contract accepts source metadata but does not fetch or verify remote content itself.
5. Add replay/expiry/duplicate/revocation tests and independent review before any shadow-mode use.


### Provenance refinement
Each council opinion now requires a runtime run ID, trace reference, model provider/family/version, and prompt/output SHA-256 digests. The contract checks digest format and internal consistency of declared model/provider independence. These values still require trusted-runtime attestation; the schema does not authenticate them itself.
