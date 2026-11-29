# WI GDI-00B — Runtime reviewer authority composition and authenticated evidence review

**Date:** 2026-11-29  
**Repository:** `Neopram/whetzy-intelligence`  
**Canonical line:** PR #25 — `integration/wi-single-release-2026-11-28`  
**Implementation scope:** RuntimeHost → Mission Control → ResearchIntelligence.

## Changes incorporated

1. `build_runtime_host` now exposes the existing `OwnerGrantedReviewerAuthority` and canonical `OwnerSessionAuthority` in the prepared host composition. It reuses the authority already constructed for asset review; no second reviewer registry or session authority was introduced.
2. `attach_runtime_host` binds the same reviewer authority to Mission Control's existing `ResearchIntelligence` service only after checking:
   - reviewer database path equals the ResearchIntelligence database path;
   - reviewer Owner identity equals the Mission Control Owner identity;
   - reviewer runtime-session authority is the exact SessionAuthority instance attached to the host.
   A split database, Owner identity or runtime authority fails closed.
3. `ResearchIntelligence.review_evidence_authenticated` now performs the evidence lookup, live claim-scoped reviewer verification, submitter/reviewer separation, evidence status update and EventLedger append inside one `BEGIN IMMEDIATE` transaction.
4. `promote_claim_authenticated` can use the reviewer authority attached by RuntimeHost/Mission Control when no explicit authority is injected. Explicit injection remains available for isolated service tests and composition.
5. Regression tests were added for successful runtime composition, split-database rejection, claim-scoped authenticated evidence review, canonical reviewer attribution, revoked/invalid session denial, self-review denial and no mutation on denial.

## Security properties and limits

- Research reviewer qualification continues to require the existing Owner grant, live runtime session, category `RESEARCH`, and exact `claim:<id>` scope.
- Reviewer session and Owner session checks occur on the same SQLite connection used for the evidence/promotion transaction.
- EventLedger actor attribution uses the canonical reviewer principal returned by the authority, not a caller-supplied reviewer ID.
- This is a service-composition improvement, not proof that a public/HTTP evidence-review endpoint exists or is needed. No new research write route was added.
- Existing legacy ID-based research methods remain trusted internal primitives; they must not be exposed as authorization boundaries.
- KnowledgeStore Owner-governance methods that accept actor ID strings, the complete graph/DecisionJournal consumer inventory, and full institutional EventLedger actor consistency remain open.

## Verification

- Regression tests: **AUTHORED — NOT EXECUTED**.
- No test suite, script, migration, workflow, runtime, worker, provider or external operation was run.
- No acceptance control or wave was promoted to PASS.
- PR #25 remains Draft and unmerged; no deployment or Whetzy write occurred.

## Next P0/P1 work

1. Reconcile all KnowledgeStore governance and review call sites; introduce transaction-bound authenticated facades where a real caller requires them, while preserving trusted internal primitives.
2. Complete ResearchIntelligence writer/reviewer caller inventory and expose only explicitly authorized HTTP/service operations.
3. Prove InstitutionalGraph and DecisionJournal raw primitives are confined to trusted internal callers; wire the existing facades into RuntimeHost only where there is an actual consumer.
4. Reconcile EventLedger actor identity across Owner, reviewer, agent, connector and system events.
5. Add real-authority concurrency/revocation and rollback tests; execute the exact candidate verification locally before any release decision.


## KnowledgeStore governance write continuation

- The six existing Owner-governance mutation methods now accept an Owner session token path: source registration, source enablement, source disablement, document review, claim assessment and publisher-perspective review.
- When `owner_token` is supplied, each method acquires `BEGIN IMMEDIATE` first and verifies the live Owner session using that exact SQLite connection before mutation or EventLedger append.
- For document review, claim assessment and publisher-perspective review, the persisted reviewer/assessor identity is derived from the verified Owner session; a caller-supplied reviewer ID is not trusted on the authenticated path.
- Existing `actor_id` calls remain available as trusted internal primitives for compatibility. They are not acceptable as HTTP authorization boundaries and still require caller-inventory reconciliation.
- Added tests for in-transaction session verification, revoked-session no-mutation behavior, and canonical Owner attribution despite a spoofed reviewer argument. **NOT EXECUTED**.
- No new public write route was added. Mission Control must continue to expose only operations with an explicit authorization contract and a justified caller.


## Existing graph and DecisionJournal composition — dormant only

- RuntimeHost now constructs the existing `InstitutionalGraph`, its FGT-only `InstitutionalGraphOwnerAccess` façade and the existing `DecisionJournal` over the canonical WI database/EventLedger when Owner sessions are available.
- The raw graph object is not exported in the host result; only the authenticated Owner façade is exposed.
- Mission Control host attachment validates the graph database and exact OwnerSessionAuthority identity, and validates the DecisionJournal database before publishing either service on the server object.
- Host attachment was made all-or-nothing in memory: all reviewer, graph and journal identity checks plus OwnerCoordinationBridge construction happen before any server verifier/runtime references are mutated. A failed identity check leaves the server unattached.
- No graph or DecisionJournal HTTP route, agent tool, worker, or runtime start was added. This is dormant composition, not operational graph distribution.
- Regression tests cover successful façade/journal binding and rejection of split graph identity without partial attachment. **NOT EXECUTED**.


### Final attachment guard correction

- Mission Control now also requires the exact same `OwnerSessionAuthority` object in the prepared RuntimeHost and HTTP server, even when optional graph/reviewer services are absent.
- All reviewer, graph and DecisionJournal identity checks plus OwnerCoordinationBridge construction precede mutation of server references. Failed attachment leaves `runtime_host`, principal verifier, coordination verifier and service attributes unchanged.
- Added regression coverage for this all-or-nothing graph attachment boundary. Tests remain NOT EXECUTED.
