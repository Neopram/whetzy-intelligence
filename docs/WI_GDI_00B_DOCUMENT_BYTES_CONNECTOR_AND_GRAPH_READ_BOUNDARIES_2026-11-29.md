# WI GDI-00B — Document bytes, connector identity and graph/journal read boundaries

**Date:** 2026-11-29  
**Repository:** `Neopram/whetzy-intelligence`  
**Canonical line:** PR #25 — `integration/wi-single-release-2026-11-28`  
**Method:** exact-branch source inspection of KnowledgeStore, ResearchIntelligence, InstitutionalGraph, DecisionJournal, RuntimeHost and Mission Control. No AST inventory, test, script or runtime was executed.

## 1. Executive disposition

This tranche is an authorization-boundary audit, not a feature activation. The inspected services are composed or available as internal primitives, but the inspected Mission Control HTTP routes do not expose their sensitive raw reads or ResearchIntelligence intake writes. That absence is a useful current containment fact, not proof that no dynamic or external consumer exists.

No new reader, connector, agent tool or HTTP route is introduced. Existing raw primitives remain internal-only until a real consumer and its department/compartment scope are established.

## 2. KnowledgeStore reviewed document bytes

Source: `src/wi/knowledge.py`, `KnowledgeStore.get_reviewed_document_bytes(document_id)`.

The method opens a read transaction and re-reads the document joined to its current source. It requires:
- document review status `REVIEWED`;
- source currently enabled;
- current source license not `unknown` or `permission_required`;
- document's recorded rights status not `unknown` or `permission_required`.

It then returns the document summary and the complete `content_blob` bytes.

**Boundary finding:** these are review and rights gates, not caller authentication. The method accepts no Owner token, runtime session, agent principal, department, compartment, claim scope or purpose. A reviewed document can therefore be rights-eligible without being authorized for every institutional reader.

**Observed route disposition:** Mission Control's inspected `/api/knowledge/*` GET routes expose only Owner-authenticated summary/source/document/claim metadata facades. No document-byte route was found in the inspected GET or POST handlers. No agent parser/retrieval route was identified in the inspected Mission Control surface.

**Decision:** keep this method a trusted internal primitive. Do not pass it to agents, generic retrieval tools, workers or departmental services. Before any such use, define a narrow reader grant with canonical runtime identity, department/compartment scope, purpose and claim/document scope; verify that grant in the same read transaction as the bytes and audit the access. Do not add a blanket Owner facade merely to make bytes available: no current Owner-facing bytes consumer was identified.

## 3. ResearchIntelligence connector and actor identity

Source: `src/wi/research_intelligence.py`.

The following intake methods persist caller-provided identity strings:
- `register_source(..., registered_by=...)`;
- `create_claim(..., created_by=...)`;
- `add_evidence(..., reviewer_id=...)`.

Those strings are written to the projection and EventLedger actor fields; the methods do not verify a canonical runtime principal or service credential. In `add_evidence`, the parameter named `reviewer_id` identifies the submitter of pending evidence, not an authenticated reviewer.

The existing `review_evidence_authenticated` facade verifies a live, claim-scoped reviewer session on the same write transaction and derives the reviewer actor from that principal. Legacy `review_evidence` remains a trusted primitive. The authenticated promotion path also has Owner/reviewer checks; it does not retroactively authenticate intake provenance.

**Observed route disposition:** the inspected Mission Control GET handler exposes Owner-authenticated `/api/research/summary`. No source, claim, evidence intake, review or promotion write route was found in the inspected Mission Control POST handler. The inspected RuntimeHost construction excerpt does not construct a ResearchIntelligence connector adapter or register an intake tool.

**Decision:** no connector identity scheme is invented in this tranche. Until a real adapter is identified, intake remains a trusted-host primitive and must not be exposed as an agent tool or HTTP endpoint. Any future adapter must derive its actor from an existing canonical service/runtime principal and bind its department, allowed source domains, rights/purpose and write scope. Caller-supplied actor IDs remain attribution only.

## 4. InstitutionalGraph compartment read boundary

Source: `src/wi/institutional.py`.

`InstitutionalGraphOwnerAccess` is an FGT Owner-session facade and validates that its OwnerSessionAuthority shares the graph database. Its `neighbors` call verifies the live Owner session inside the graph read transaction.

However:
- raw `InstitutionalGraph.neighbors` can be called without authority arguments;
- the Owner facade accepts a node ID and optional relation, not a compartment grant;
- the SQL query selects incoming and outgoing edges by endpoint and does not apply a compartment predicate;
- no agent-scoped graph read facade or graph HTTP/agent route was identified in the inspected Mission Control/RuntimeHost surfaces.

The Owner facade is suitable only as an Owner-only internal boundary. It is not a departmental/agent access facade. A graph may contain edges across compartments, so filtering only the requested node or relying on the caller's department label would not establish non-disclosure.

**Decision:** keep raw graph methods and the Owner facade unavailable to agent tools and departmental consumers. Before distributing graph reads, define an explicit policy over both edge compartment and endpoint-node compartment, including cross-compartment edge semantics, then enforce it in the same read transaction. Do not infer this policy from department names or grant every agent Owner-equivalent access.

## 5. DecisionJournal read boundary

Source: `src/wi/institutional.py`.

- `get()` and `brier_scores()` are raw projections without caller authentication.
- `get_authenticated()` verifies the configured Owner session inside a read transaction, but returns every forecast associated with the decision.
- `brier_scores_authenticated()` builds on that Owner-authenticated decision snapshot.
- Runtime-authenticated creation/envelope/forecast facades return only the proposal/forecast data written by that transaction; they deliberately avoid calling raw `get()`, which would disclose other agents' forecasts.
- The inspected Mission Control handler has no DecisionJournal GET route; RuntimeHost attaches the journal to the prepared host, but no agent tool or worker consumer was established in this inspection.

**Decision:** keep raw reads internal-only and Owner read facades Owner-only. Do not use `get_authenticated()` as an agent read API. A future agent read must be scoped to the authenticated agent and explicitly define whether it may see its own forecasts, the decision proposal, other agents' forecasts, outcome evidence and aggregate calibration. No such policy is assumed here.

## 6. EventLedger actor attribution follow-up

The ledger append API accepts actor metadata from its caller by design; the ledger itself validates non-empty fields and payload secret exclusion but does not authenticate the actor. Authentication therefore belongs to each service transaction or a bounded trusted system-principal adapter.

This tranche reinforces the previously recorded categories:
1. live Owner principal verified in the active transaction;
2. live runtime principal verified in the active transaction;
3. bounded internal system principal with an explicit service contract;
4. legacy/caller-supplied actor string requiring confinement or migration.

No historical ledger events are rewritten. The complete caller-by-caller reconciliation remains open.

## 7. Verification and limits

- Exact-branch source inspection only; no code behavior changed in this tranche.
- Static AST inventory and tests remain **AUTHORED / NOT EXECUTED**; neither was run.
- Route findings are limited to the inspected Mission Control handlers. They do not prove the absence of dynamic imports, out-of-process consumers, plugins or future routes.
- No tests, scripts, Actions, runtime, workers, providers, paid services, financial operations, database mutations, deployment, merge or Whetzy writes occurred.
- GDI-00B remains **IN PROGRESS**. No acceptance PASS or production-readiness claim is made.

## 8. Next safe work

1. On the authorized local verification phase, run the static consumer inventory and manually resolve every document-byte, research-intake, graph and journal candidate.
2. Identify any actual document parser/retrieval consumer before designing scoped byte grants.
3. Identify the canonical service principal and adapter lifecycle before hardening ResearchIntelligence intake.
4. Ratify graph cross-compartment edge semantics before implementing graph filters.
5. Define agent-scoped DecisionJournal read policy before adding any read facade or route.
6. Reconcile all EventLedger actor call sites without rewriting historical events.



## 9. Graph read implementation update — 2026-11-29

The prior recommendation to add an explicit compartment predicate to the Owner graph read facade has now been implemented in source. The facade requires one compartment; the query requires the edge and both endpoint nodes to belong to that compartment. Cross-compartment edges are withheld from the scoped result. Raw graph methods remain internal-only, and no agent-scoped facade or HTTP route was added.

Tests were authored but NOT EXECUTED. The multi-compartment semantics, full consumer inventory and independent review remain open. See `WI_GDI_00B_EVENTLEDGER_GRAPH_JOURNAL_RECONCILIATION_2026-11-29.md`.
