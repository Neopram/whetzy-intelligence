# Independent Review & Quality Assurance

**Status:** Implemented as a fail-closed service boundary; trusted production authorities are not yet connected.  
**Wave mapping:** Cross-cutting W0–W11; immediate implementation gate before release readiness.  
**Budget:** EUR 0 new spend.  
**External effects:** None.

## Purpose

Provide immutable, independent review records bound to one registered product version and its artifact SHA-256. Review approval is not release approval and cannot publish, deploy, distribute, contact customers or move money.

## Trusted authority contracts

- `ReviewerEligibilityAuthority.resolve_reviewer(session_token)` must validate the live runtime session and current reviewer authorization, category eligibility, asset/compartment scope, clearance, active status and conflicts. Caller-supplied reviewer IDs, role names, clearances and evaluator labels are never proof.
- `ArtifactAuthorshipAuthority.resolve_author(version_id, artifact_ref, artifact_sha256)` must derive the author from trusted artifact provenance and return evidence references. A caller-provided author string is never accepted.
- Both adapters are mandatory. Missing adapters, invalid responses or unavailable authority cause the service to remain unavailable/fail closed.
- Test fakes validate the interface boundary only; they are not production authority or security evidence.

## Review case binding

A case binds asset ID, product version ID/number, artifact reference, artifact SHA-256, source metadata hash, authoritative author identity, authorship evidence and opening evidence. The case cannot be retargeted to a different artifact.

Required independent categories:
1. FUNCTIONAL
2. TECHNICAL
3. SECURITY
4. LICENSE

Each decision records trusted reviewer identity, clearance returned by the authority, category, decision, evidence references, findings, rationale, timestamp and payload digest. The author cannot review their own artifact; one reviewer cannot fill multiple categories; category duplication is rejected.

## Decisions and lifecycle

- `APPROVED`: this category passed.
- `REJECTED`: review set is rejected.
- `REWORK_REQUIRED`: changes are required; a new artifact/version and new review case are required.
- `READY_FOR_OWNER_RELEASE_APPROVAL`: all four distinct categories approved. This is only readiness for a separate Founder release decision.

Cases, decisions and events are append-only with database update/delete guards. Re-review does not overwrite prior records. A corrected artifact must be recorded as a new immutable product version and reviewed in a new case.

## Runtime integration boundary

The prepared runtime host exposes `asset_review` only when both trusted adapters and the existing authenticated Owner session authority are explicitly injected. The current runtime principal does not contain an independently enforced assurance clearance, and no production artifact-authorship authority has been established. Therefore the default host value remains `None`; no reviewer can be presumed eligible.

## Explicit non-goals

No public API, worker, polling, auto-start, release, publication, deployment, distribution, customer contact, payment, refund, external network action or spend is enabled. Founder release approval remains a distinct future service/gate.

## Verification status

Unit tests are authored but have not been executed. No production adapter, reviewer eligibility or artifact authorship source is claimed to be connected. The service is implemented as a fail-closed boundary, not a production-operating QA institution.
