# WI GDI-00B — EventLedger actor attribution inventory
**Date:** 2026-11-29  
**Repository:** `Neopram/whetzy-intelligence`  
**Canonical line:** PR #25 — `integration/wi-single-release-2026-11-28`

## Purpose

Add a repeatable static inventory for the source-level EventLedger write boundary. The audit needs to classify each event actor by provenance, not infer authentication from an actor string.

## Implementation

Added:
- `scripts/wi_eventledger_actor_inventory.py`
- `tests/test_eventledger_actor_inventory.py`

The script parses Python files under `src/` and `scripts/` and records candidate `append_in_transaction` calls and `append` calls on receivers named as a ledger. For each candidate it records file, line, class/function scope, receiver expression, actor ID expression, actor version expression, domain, event type and aggregate ID. Missing actor fields are explicit rather than silently inferred.

The regression source checks:
- canonical runtime principal expressions are retained as source expressions;
- missing actor metadata is reported as `MISSING`;
- class/function scope is preserved;
- syntax errors are reported rather than silently dropping a file.

## Interpretation

This is static discovery, not proof:
- actor expressions are not evaluated and are not considered authenticated merely because they mention `principal`;
- transaction sharing with a projection must be inspected at the callsite;
- dynamic dispatch, reflection, aliases, calls outside `src/`, `scripts/` and non-Python writers may be missed;
- a missing candidate does not prove that no ledger write exists.

The next audit must manually classify every candidate as one of:
1. Owner session verified on the active transaction;
2. runtime session verified on the active transaction;
3. trusted bounded system principal;
4. legacy caller-asserted identity requiring confinement or replacement.

Historical EventLedger records must not be rewritten. Corrections are append-only and must preserve provenance.

## Verification and safety

The tests are AUTHORED / NOT EXECUTED; the inventory script was not run. No runtime, worker, provider, financial operation, schema migration, deployment, merge or Whetzy write occurred. GDI-00B remains IN_PROGRESS.


## Source-level findings and transaction hardening — 2026-11-29

### EventLedger contract correction

The ledger is an append-only persistence and integrity primitive, not an identity provider. Its `actor_id` and `actor_version` columns preserve caller-supplied attribution. A non-empty string, a value named `owner`, `reviewer`, `agent_id` or `system`, and a successful hash-chain append do not prove authentication.

The implementation now makes that boundary explicit:
- `append_in_transaction()` rejects a connection whose SQLite `main` database is not the EventLedger's canonical database path.
- `append_in_transaction()` requires an already active caller-owned transaction. This prevents a caller from accidentally presenting a non-atomic domain/audit write as an atomic append.
- `append_in_transaction()` documents that the calling service must verify its Owner/runtime/bounded-system principal on the same connection before domain mutation and append.
- `append()` documents that its ledger-owned transaction does not authenticate the caller and is not an authorization boundary.

Regression tests were added for wrong-database connections and missing active transactions in `tests/test_ledger.py`. They are **AUTHORED / NOT EXECUTED**.

### Manual classification of inspected service paths

| Service path | Actor provenance | Disposition |
|---|---|---|
| DecisionJournal `create_authenticated`, `create_from_envelope_authenticated`, `add_forecast_authenticated` | Runtime principal verified through canonical RuntimeHost SessionAuthority on the same write transaction | Authenticated runtime actor |
| DecisionJournal `resolve` | Owner session verified on the same write transaction | Authenticated Owner actor |
| DecisionJournal legacy `create`, `create_from_envelope`, `add_forecast` | Caller-provided decision owner, envelope proposer or forecaster | Trusted internal primitive; not an auth boundary |
| InstitutionalGraph raw `add_node` / `add_edge` | Caller `actor_id`, default `WI`; authenticated Owner only when the private OwnerSessionAuthority path is supplied | Raw path is caller-asserted; Owner façade verifies FGT in transaction |
| ResearchIntelligence authenticated evidence review | Claim-scoped reviewer principal returned by transaction-bound reviewer authority | Authenticated reviewer actor |
| ResearchIntelligence legacy source/claim/evidence intake and legacy review/promotion | Caller-provided registered_by / created_by / reviewer_id / owner_id values | Caller-asserted attribution; trusted internal primitives only |
| ResearchIntelligence `assess_claim` | Fixed `research-assessor` with `rules-v1` | Bounded deterministic system actor; provenance is code-path identity, not a human/runtime session |
| KnowledgeStore Owner-token governance paths | Owner identity returned by the existing token verifier on the active database transaction | Authenticated Owner actor where that facade is used |
| KnowledgeStore legacy actor-ID governance and connector ingestion | Caller actor string plus local owner/source-state checks | Caller-asserted attribution or connector attribution; not proof of a runtime principal |

This table is a classification of the named methods inspected in this tranche and the preceding consumer-boundary audit, not a claim that every repository append callsite has been manually resolved. The AST candidate report must still be generated and reconciled during the authorized local verification phase.

### Important limitations

- The active-transaction guard establishes atomicity prerequisites and canonical database identity; it does not authenticate any actor.
- A caller with direct access to the SQLite file can bypass application-layer checks. The ledger is tamper-evident, not immutable storage or a security boundary against database administrators.
- No historical actor IDs, actor versions, event hashes or ledger rows were rewritten.
- No generic `LedgerPrincipal` object was introduced: doing so without a single trusted issuer would create a misleading authentication token that any caller could construct.
- No service was switched to a new actor identity model in this tranche. Each service must continue to verify its own canonical principal before calling the ledger.

### Verification status

- Code and regression tests were authored on the PR #25 integration branch.
- Tests and static inventory script remain **NOT EXECUTED**.
- No database, migration, historical event, runtime, worker, provider, financial operation, deployment, merge or Whetzy state was changed.
- GDI-00B remains **IN PROGRESS** until exact-HEAD local tests, full inventory generation, and manual callsite reconciliation are completed.



## Read-side EventLedger boundary — 2026-11-29

The ledger's `list_events` and `list_events_in_transaction` projections are now documented in source as internal-only; the ledger itself does not authenticate readers. Source inspection of Mission Control's `do_GET` handler confirmed that `/api/events`, `/api/presence` and `/api/agents/{id}/events` are classified Owner-only and require a verified principal with role `OWNER` before dispatch. The raw list projection is therefore currently used behind an Owner-gated adapter in those inspected routes.

This does not complete the repository-wide append or read consumer inventory. The AST inventory remains NOT EXECUTED and must be generated/reconciled in the authorized local verification phase. See `WI_GDI_00B_EVENTLEDGER_GRAPH_JOURNAL_RECONCILIATION_2026-11-29.md`.


## Operational-script and receiver-alias expansion — 2026-11-29

The EventLedger AST candidate inventory now scans both src/ and scripts/ and reports per-root file counts. Its receiver heuristic now recognizes dotted receiver components containing ledger (case-insensitive), in addition to the prior exact ledger and EventLedger forms. This captures common injected names such as event_ledger and self._ledger when they appear as direct attribute receivers.

A synthetic regression was added for both event_ledger.append(...) and event_ledger.append_in_transaction(...) inside an operational script, including explicit caller attribution and a missing actor field. The fixture newline escaping was corrected by source review before handoff.

This remains conservative static discovery, not call-graph or authorization proof. The script and tests are AUTHORED / NOT EXECUTED; the output inventory and every candidate still require manual triage during final verification.
