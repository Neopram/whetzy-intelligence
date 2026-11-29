# WI GDI-00B — Research and graph trust-boundary audit

**Date:** 2026-11-29  
**Repository:** `Neopram/whetzy-intelligence`  
**Canonical release line:** PR #25, `integration/wi-single-release-2026-11-28`  
**Inspected candidate SHA:** `9ecba2b493bf0a22d036ad660fd2c3c4c1883fab`  
**Scope:** static source and caller audit only. No tests, scripts, workers, providers, Actions, deployment, merge or financial operation executed.

## 1. Result

This audit does not add another knowledge registry, graph, fetcher or gateway. It identifies the remaining trust-boundary work in the existing ResearchIntelligence, KnowledgeStore and InstitutionalGraph services before GDI-01 contracts are approved.

The current Mission Control surface exposes authenticated summary reads for KnowledgeStore and ResearchIntelligence. The inspected routes call `summary_authenticated(owner_token=...)`. No Mission Control write route for ResearchIntelligence was found in the inspected route/call-site search. Therefore the findings below are service-boundary risks and unresolved internal-consumer contracts, not evidence that an unauthenticated HTTP endpoint currently exposes those writes.

## 2. ResearchIntelligence findings

Inspected: `src/wi/research_intelligence.py`, `tests/test_research_intelligence.py`, and the ResearchIntelligence wiring/routes in `src/wi/mission_control.py`.

### Existing protections

- Constructor checks that EventLedger and the configured OwnerSessionAuthority use the same SQLite database.
- `summary_authenticated` verifies the Owner session inside its read transaction and checks the configured Owner identity.
- Mission Control's ResearchIntelligence summary route calls that authenticated method.
- Domain writes and EventLedger appends share a transaction, so an audit append failure rolls back the corresponding write.
- Evidence submitters cannot review their own evidence; source-group diversity is required before a claim is labelled corroborated.

### Remaining gaps

1. `register_source`, `create_claim`, `add_evidence`, `review_evidence`, and `assess_claim` accept caller-supplied actor/reviewer identifiers and do not themselves bind those identities to a verified principal. They must remain explicitly trusted internal primitives unless and until authenticated façades are introduced.
2. `promote_claim` accepts `owner_id` as a string, checks equality with the configured Owner ID, and accepts an `independent_reviewer_id` string. These values are not proof of authenticated Owner or reviewer identity.
3. `promote_claim` assesses the claim before opening the promotion transaction. The assessment and promotion are therefore separate state transitions, and the independent reviewer is not checked against a live qualified reviewer authority in the promotion transaction.
4. `assess_claim` mutates claim status and appends an event, but its actor is a fixed service label rather than a verified initiating principal.
5. `get_source`, `get_claim`, and the legacy `summary` are unauthenticated service reads. The inspected Mission Control route uses the authenticated summary, but all internal consumers still need an explicit trust classification.

### Required closure

- Inventory every production callsite and classify it as authenticated Owner, authenticated runtime principal, trusted internal coordinator, test-only, or obsolete.
- Introduce a narrow authenticated façade for Owner-governed lifecycle operations; do not make a raw actor ID equivalent to a session.
- Bind Owner verification to the exact SQLite connection used for promotion.
- Resolve independent-reviewer identity through the existing reviewer/qualification authority, in the same transaction as the promotion decision.
- Recompute eligibility and persist promotion atomically; do not trust a status computed before the write lock.
- Keep evidence submission, independent review, claim assessment and Owner promotion as distinct authorities.
- Add revoked-session, reviewer-revocation, concurrent-review/promotion, audit-failure rollback and no-mutation tests.

## 3. InstitutionalGraph findings

Inspected: `src/wi/institutional.py`.

### Existing protections

- `InstitutionalGraphOwnerAccess` is a narrow FGT façade.
- The façade requires an OwnerSessionAuthority whose database matches the graph database.
- `add_node`, `add_edge` and `neighbors` pass the Owner token to graph methods.
- The graph methods verify the session against the active SQLite transaction when the authority is supplied.
- Graph writes and EventLedger append occur in the same transaction.

### Remaining gaps

- The raw `InstitutionalGraph` methods still accept optional internal authority arguments. Direct calls that omit them are not authenticated.
- The inspected file establishes the façade but does not, by itself, prove every production consumer uses it.
- The graph is a temporal projection and must not become a second source/document/claim store or raw payload archive.
- Compartment filtering and cross-compartment read policy require explicit review; Owner authentication alone does not establish departmental entitlement.

### Required closure

- Search all constructors and callsites; prove that application wiring exports the façade rather than the raw graph to request handlers and agents.
- Inventory every graph read/write method, including DecisionJournal consumers, and classify principal, compartment and purpose.
- Add negative tests proving direct untrusted consumers cannot obtain the raw graph object through application wiring.
- Verify compartment constraints are applied before returning graph rows, not after data has crossed the service boundary.
- Preserve provenance references and temporal validity; graph ingestion remains review-gated.

## 4. KnowledgeStore findings

Inspected: `src/wi/knowledge.py` and Mission Control wiring.

- KnowledgeStore verifies database identity against EventLedger and, when configured, OwnerSessionAuthority.
- The current `_require_owner(actor_id)` check compares a caller-supplied string with `owner_id`; it is not itself a session verification.
- Several governance methods use that ID check, while other internal ingestion/read methods accept actor identifiers as trusted service inputs.
- Mission Control's observed summary endpoint calls `summary_authenticated`; this does not prove that all internal consumers use a safe façade.
- The next audit must classify every method by purpose and authority before any signature migration. Do not blanket-convert ingestion actors to Owner-only operations: connectors and independent reviewers have different roles.

## 5. Architectural decision — no duplicate subsystem

Retain the existing ownership boundaries:

- KnowledgeStore: source rights, document bytes, quarantine, claim/evidence corpus.
- ResearchIntelligence: research-source metadata, publisher-group evidence and claim assessment.
- ExternalProviderRegistry: provider identity/capability dossier, not dataset rights approval.
- AQIL catalog and pipeline: financial dataset metadata and gated experiment plans.
- InstitutionalGraph: sourced temporal relationships and decision projections.
- EventLedger: consequential lifecycle audit events, not the evidence archive.

GDI-01 must compose these systems through explicit identifiers, entitlements, provenance and delivery contracts. It must not clone their tables or imply cross-database SQLite atomicity.

## 6. Status and next execution order

| Work item | Status |
|---|---|
| Source-level ResearchIntelligence review | COMPLETED — static only |
| Mission Control summary route check | COMPLETED — static only |
| ResearchIntelligence internal caller inventory | OPEN |
| Owner/reviewer authenticated promotion contract | OPEN |
| InstitutionalGraph façade consumer proof | OPEN |
| Graph compartment-read policy audit | OPEN |
| KnowledgeStore method/consumer authority matrix | OPEN |
| Regression tests for identified gaps | NOT AUTHORED in this tranche |
| Runtime/test verification | DEFERRED by Owner instruction |

### Next oleada

1. Build a complete method-to-caller matrix for ResearchIntelligence and KnowledgeStore.
2. Trace InstitutionalGraph and DecisionJournal object construction and every consumer.
3. Inspect the reviewer authority contract and use it rather than inventing a second reviewer registry.
4. Implement only the smallest additive authenticated façade and transaction changes justified by that call graph.
5. Add negative/concurrency/rollback regressions; keep them labelled AUTHORED / NOT EXECUTED.
6. Reconcile the GDI crosswalk, capability matrix and handoff against the exact resulting SHA.

No acceptance control is promoted by this audit. GDI remains DOCUMENTED_ONLY at the unified capability level until the full end-to-end gates are evidenced.
