# WI GDI-00B — EventLedger, InstitutionalGraph and DecisionJournal reconciliation — 2026-11-29

**Canonical line:** PR #25 — `integration/wi-single-release-2026-11-28`  
**Scope:** bounded source-level reconciliation and graph read hardening.  
**Status:** implementation tranche authored and source re-fetched; tests NOT EXECUTED. GDI-00B remains IN PROGRESS.

## 1. Executive result

This tranche closes one concrete gap without creating another identity, graph or audit subsystem:

- InstitutionalGraph's authenticated Owner read facade now requires an explicit compartment.
- A scoped graph read returns an edge only when the edge and both endpoint nodes all belong to that same requested compartment. Cross-compartment edges are withheld rather than leaking an opposite-endpoint identifier.
- DecisionJournal legacy writes and raw reads are now explicitly marked internal-only in source contracts; authenticated runtime/Owner facades remain the supported boundaries.
- EventLedger's unauthenticated list projections are explicitly marked internal-only. The inspected Mission Control event/presence routes are Owner-gated before reading.
- No graph, journal or raw ledger read route was added.

## 2. InstitutionalGraph — implemented compartment filter

Changed: `src/wi/institutional.py`.

### Authenticated facade

`InstitutionalGraphOwnerAccess.neighbors()` now requires `compartment`. It validates the value and passes it into the graph read transaction alongside the canonical OwnerSessionAuthority and live Owner token.

The underlying query applies all three conditions:

1. `graph_edges.compartment = requested compartment`;
2. source node compartment equals requested compartment;
3. target node compartment equals requested compartment.

This prevents an edge tagged to one compartment from revealing the identifier of an endpoint belonging to another compartment. A cross-compartment edge is deliberately absent from every single-compartment result.

### Raw method contract

- `InstitutionalGraph.neighbors()` remains an unscoped internal projection when called without a compartment.
- If a live Owner authority is supplied to the raw method, an explicit compartment is mandatory; the method fails closed otherwise.
- Raw `add_node` / `add_edge` remain trusted internal primitives when the private authority parameters are omitted. The FGT facade verifies Owner inside the same write transaction and derives the ledger actor from that session.
- The Owner facade is not an agent/department facade. It does not create agent grants or infer department access.

### Regression intent

Added `test_owner_graph_read_is_confined_to_one_compartment_and_hides_cross_compartment_edges` in `tests/test_institutional.py`. It creates same-compartment and cross-compartment edges, verifies only the same-compartment edge is returned, and verifies an authority-bound unscoped read is rejected.

Updated existing Owner facade test calls to supply an explicit compartment. These tests are AUTHORED / NOT EXECUTED.

### Remaining graph design decision

Cross-compartment relationships may be legitimate institutional facts. This implementation hides them from single-compartment projections; it does not define a multi-compartment declassification or Owner-wide aggregation policy. Any such capability requires a separate explicit policy, purpose, audit and negative tests. No blanket graph access is granted.

## 3. DecisionJournal — explicit internal/authenticated split

Changed: `src/wi/institutional.py`.

Source docstrings now make the service contract explicit:

- Legacy `create`, `create_from_envelope`, and `add_forecast` accept caller-supplied actor metadata and are trusted internal primitives, not authenticated boundaries.
- `create_authenticated`, `create_from_envelope_authenticated`, and `add_forecast_authenticated` verify the live runtime principal on the same write transaction, derive actor/version from that principal, and avoid returning the all-agent raw forecast projection.
- `resolve` verifies the Owner session on the same write transaction.
- Raw `get` and `brier_scores` are unauthenticated internal projections. `get_authenticated` and `brier_scores_authenticated` are Owner-only; they are not agent-scoped readers.
- No agent-scoped read facade is implemented because no valid read policy has been established for other agents' forecasts, outcome evidence and calibration.

The inspected Mission Control handler contains no direct DecisionJournal read/write route. The separate governance docket route is not treated as a DecisionJournal route.

## 4. EventLedger — actor and read boundary

Changed: `src/wi/ledger.py`.

- `append_in_transaction` already requires the canonical database and an active caller-owned transaction. This is an atomicity precondition, not authentication.
- `append` owns its transaction but does not authenticate the actor.
- `list_events` and `list_events_in_transaction` are now explicitly documented as internal projections; caller services must authenticate and authorize the principal before reading event payloads and actor metadata.
- No historical actor IDs, event rows, timestamps, hashes or hash-chain links were rewritten.

### Mission Control route exposure inspected

In `src/wi/mission_control.py`, the `do_GET` handler classifies these routes as Owner-only before dispatch:

- `/api/events`;
- `/api/presence`;
- `/api/agents/{agent_id}/events`.

The guard calls the principal verifier and requires role `OWNER`. Those routes then use the raw ledger list projection. This is acceptable as a current Owner-only adapter boundary, but the ledger method itself remains internal and must not be reused by an agent/department route without a new scoped facade.

The inspected `/api/health` projection reports chain integrity and counts, not raw event payloads. No graph or DecisionJournal route was found in the inspected Mission Control handler.

This is a scoped source inspection, not proof that no other dynamic, external or future consumer exists.

## 5. Composition and caller observations

- Mission Control's `attach_runtime_host` checks InstitutionalGraphOwnerAccess against the canonical Mission Control database and exact OwnerSessionAuthority object.
- The same attachment path checks DecisionJournal's canonical database and exact RuntimeHost SessionAuthority object.
- The inspected handler stores graph/journal references on the server but does not dispatch graph or DecisionJournal HTTP routes.
- No graph agent tool or worker reader was established in the inspected RuntimeHost/Mission Control surfaces.
- No claim is made that every constructor, import, dynamic consumer or ledger append callsite in the repository has been reconciled. The AST inventory tools remain unexecuted and their outputs require manual triage.

## 6. Changes in this tranche

| Path | Change |
|---|---|
| `src/wi/institutional.py` | Explicit compartment requirement and edge + both endpoint compartment filtering for authenticated graph reads; DecisionJournal internal/authenticated method contracts clarified |
| `tests/test_institutional.py` | Owner facade callsites updated; compartment-isolation and cross-compartment edge regression authored |
| `src/wi/ledger.py` | Raw event listing documented as internal-only; authorization responsibility assigned to caller |
| `docs/INDEX.md` | This reconciliation report indexed |
| `docs/WI_CURRENT_CONTINUATION_HANDOFF_2026-11-29.md` | Current continuation and remaining gates recorded |

## 7. Definition-of-done status

| Criterion | Status |
|---|---|
| Graph Owner reads require explicit compartment | IMPLEMENTED IN SOURCE; tests authored |
| Cross-compartment endpoint identifiers hidden from scoped result | IMPLEMENTED IN SOURCE; tests authored |
| DecisionJournal raw/authenticated contract documented in code | COMPLETED |
| EventLedger raw read boundary documented in code | COMPLETED |
| Inspected Mission Control event routes confirmed Owner-gated | SOURCE INSPECTION COMPLETED |
| Full EventLedger append candidate inventory generated and reconciled | NOT COMPLETED — requires authorized local inventory run and manual triage |
| Full graph/journal/knowledge callsite inventory generated and reconciled | NOT COMPLETED — requires authorized local inventory run and manual triage |
| Exact-SHA tests executed | NOT COMPLETED |
| Runtime/agent/worker exposure independently verified | NOT COMPLETED |
| Independent security review | NOT COMPLETED |

## 8. Safety and verification

- No tests, scripts, AST inventories or Actions were executed.
- New/updated regression tests are NOT EXECUTED; no pass claim is made.
- No service, worker, agent, provider, connector, paid operation, wallet, trading, financial operation or external publication was activated.
- No schema, migration, database, historical ledger row, credential, allowlist, deployment or merge changed.
- Whetzy remains separate and untouched.
- PR #25 remains Draft and unmerged.
- GDI-00B remains IN PROGRESS. This tranche closes only the bounded source changes listed above; it does not claim complete repository-wide consumer reconciliation or production readiness.
