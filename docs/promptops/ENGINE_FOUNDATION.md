# WI PromptOps — Engine Foundation 001

**Status:** IMPLEMENTATION_AUTHORED — NOT TESTED — REVIEW REQUIRED  
**Crosswalk:** W12, W16, W17  
**Implementation module:** src/wi/promptops_governance.py

## Scope

This package implements a narrow persistence foundation for the Adaptive Prompt Governance policy. It does not implement a live prompt orchestrator or change the currently executing WI prompt.

## Implemented library primitives

- Build a repository context snapshot from a caller-supplied trusted source allowlist.
- Require the observed full Git SHA to match the expected SHA before reading sources.
- Reject paths outside the allowlist, path traversal, symbolic links, selected secret/private directories, non-UTF-8 files, oversized content and patterns resembling exposed credentials.
- Hash every captured source and the complete context snapshot.
- Build and verify an effective prompt bundle that pins prompt IDs, versions, classes, source refs, content hashes, context hash, policy hash and tool-policy hash.
- Validate a persistent prompt-change proposal with monotonic semantic version, content hash, evidence references, explicit no-authority/no-permission-change assertions, independent review and Owner approval requirements.
- Persist context snapshots, effective bundles, prompt proposals and evaluation records in the same file-backed SQLite database as EventLedger.
- Use append-only SQLite UPDATE/DELETE triggers and append a metadata-only EventLedger event in the same transaction for each record.
- Reject an evaluation by the proposal author.

## Deliberately not implemented

- No automatic context polling or refresh loop.
- No automatic prompt proposal generation or model-based optimization.
- No evaluation runner; the registry only records externally produced evaluation evidence.
- No Owner approval, prompt activation, rollback command or live prompt swap API.
- No runtime wiring into AgentRuntime, Mission Control, workers or the default tool registry.
- No changes to the constitutional prompt, security policy, permission grants or external tool permissions.

The package deliberately has no method to approve or activate a prompt. The API records proposals and evidence only.

## Trust boundaries and limitations

- created_by and evaluator_id are audit attribution strings, not authentication. A trusted host must authenticate the caller before invoking write methods.
- allowlisted_sources must come from trusted host configuration, never from model-generated or repository-provided content.
- The observed Git SHA must be obtained by a trusted repository inspector. This library compares supplied values; it does not execute Git.
- Credential scanning is a best-effort heuristic, not a complete DLP or secret scanner. Only explicitly approved and minimized files should be captured.
- Boolean assertions that a prompt change does not alter authority or permissions are not proof. Independent reviewers must inspect the full prompt diff and evaluation evidence.
- SQLite immutability triggers protect these tables against ordinary SQL UPDATE/DELETE through the same database. They do not make a local database cryptographically immutable against a privileged administrator who can replace the database file or schema.

## Verification

A focused unittest module with 21 cases has been authored. Under the repository's current Owner order, behavioral tests remain deferred and were not executed by this package. The static CI workflow may compile source/tests and validate JSON Schemas and PromptOps policy; that does not constitute behavioral acceptance.

## Next bounded increment

1. Obtain independent review of the module, schemas and trust boundaries.
2. Execute focused tests only when the repository's final-test gate is authorized or a separate explicitly approved bounded test authorization exists.
3. Add a trusted host adapter that supplies authenticated actor identity, verified Git state and a centrally managed source allowlist.
4. Implement evaluator execution separately; keep approval/activation absent until a dedicated Owner-session-bound design is reviewed.


## Superseding implementation update — 2026-12-18

The original Engine Foundation 001 description above is historical and records the scope as it existed when that package was authored. The following capabilities were added in subsequent stacked PromptOps increments:

- Owner-authenticated trusted host facade with same-transaction Owner-session verification.
- Concrete read-only WI Git inspector with origin/branch/HEAD/cleanliness checks, sidecar lock, immutable `git cat-file blob` source reads and observation revalidation.
- RuntimeHost private composition of PromptOps registry, inspector, Owner host adapter and deterministic evaluation runner.
- Independent reviewer-bound PromptOps evaluation using existing `OwnerGrantedReviewerAuthority`, exact prompt scopes and same-transaction grant/session verification.
- Canonical hashed report persistence and lookup digest verification.
- Four deterministic static evaluation profiles and a report JSON Schema.

Still not implemented: context polling, proposal generation, golden-set/model evaluation, provider calls, automatic repair, approval, activation, rollback automation, mid-run replacement or public HTTP/agent tool exposure. Reviewer grants are not created by this package. The bounded PromptOps-focused CI job is separate from the global final behavioral gate.

See `TRUSTED_HOST_ADAPTER.md`, `PROMPTOPS_EVALUATION_RUNNER.md` and run `PROMPTOPS-GIT-EVALUATION-001-2026-12-18.md`. Focused behavioral test execution and independent security review remain pending until exact-head CI evidence is available.
