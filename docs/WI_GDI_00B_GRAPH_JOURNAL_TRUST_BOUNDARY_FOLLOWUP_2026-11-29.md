# WI GDI-00B — InstitutionalGraph and DecisionJournal trust-boundary follow-up
**Date:** 2026-11-29  
**Repository:** `Neopram/whetzy-intelligence`  
**Canonical line:** PR #25 — `integration/wi-single-release-2026-11-28`  
**Inspection scope:** current candidate source for `src/wi/institutional.py`, `src/wi/runtime_host.py`, and Mission Control attachment. Static inspection only.

## 1. Executive finding

The existing graph and decision journal are composed into the prepared RuntimeHost/Mission Control boundary, but their raw service methods are not uniformly authenticated. The current safety argument is therefore *dormant composition plus trusted-caller discipline*, not a complete service-level authorization boundary.

Do not expose these raw objects to agent tools, workers, public HTTP routes or departmental consumers until the method-level identity and compartment contracts below are implemented and tested.

## 2. InstitutionalGraph

### Existing controls
- Constructor requires the graph and EventLedger to share one resolved SQLite database.
- `add_node` and `add_edge` write their projection and EventLedger event in one `BEGIN IMMEDIATE` transaction.
- When `_owner_sessions` is supplied, the session is verified on that same transaction and the canonical FGT actor replaces the caller-supplied actor.
- `neighbors` uses one read transaction and verifies the Owner session when the authority is supplied.
- `InstitutionalGraphOwnerAccess` validates that OwnerSessionAuthority and graph use the same database and passes the authority/session into each raw operation.
- RuntimeHost prepares the graph and Owner façade; Mission Control validates database and OwnerSessionAuthority identity before attachment.

### Open boundary
- Raw `add_node`, `add_edge` and `neighbors` still accept omitted authority arguments. A direct caller can therefore use the trusted primitive without a session check.
- The FGT façade authenticates Owner identity but does not itself enforce department/compartment membership. `neighbors` returns graph edges without a compartment predicate.
- The presence of a façade does not prove all consumers use it. A full reference/callsite inventory and a deny-by-default exposure test are still required.

### Required disposition
Treat raw graph methods as internal-only primitives. Before adding any consumer, define compartment-aware read/write policy using the existing canonical policy/clearance model, then route it through a narrow authenticated façade. Do not solve this by simply granting every Owner access to every compartment.

## 3. DecisionJournal

### Existing controls
- Constructor requires the same database as EventLedger.
- `resolve` requires a live OwnerSessionAuthority and verifies it inside the same write transaction; outcome state and ledger event commit atomically.
- `get_authenticated` verifies Owner in the same read snapshot.
- `brier_scores_authenticated` builds on the authenticated decision snapshot.

### Open boundary
- `create` accepts caller-supplied `decision_owner` and records it as EventLedger actor.
- `add_forecast` accepts caller-supplied `forecaster_id` and `runtime_version` and records them as actor metadata.
- `create_from_envelope` validates the envelope's structure and digest, but its own docstring explicitly delegates proposer authentication to a trusted orchestrator; the method itself does not verify a runtime session.
- Raw `get` and `brier_scores` are unauthenticated projections and must remain internal-only.
- The Owner-authenticated outcome/read methods do not authenticate the agent who created a decision or forecast.

### Required disposition
Add transaction-bound runtime-session facades for decision creation, envelope submission and forecast recording. The authenticated principal must match the envelope proposer or forecast author; actor ID and runtime version must be derived from the verified principal, never copied from the payload. Keep legacy primitives only for explicitly inventoried trusted internal callers. No public route or agent tool is added by this audit.

## 4. EventLedger actor consistency

The graph's authenticated path and DecisionJournal outcome path derive canonical Owner identity. Other paths still accept identity metadata from trusted callers, including DecisionJournal proposal/forecast creation and ResearchIntelligence intake/review primitives. This is not evidence of an unauthenticated HTTP endpoint; it is a service-contract gap.

The next audit must classify every ledger append by principal source:
1. live Owner session verified on the active transaction;
2. live runtime session verified on the active transaction;
3. trusted system principal emitted by a bounded internal service;
4. legacy caller-supplied identity requiring migration or explicit confinement.

Do not rewrite historical ledger events. Any correction must preserve append-only history and add an auditable superseding event or migration evidence.

## 5. Verification and non-activation

No tests, scripts, Actions or runtime services were executed. No new routes, tools, workers, agent assignments, schema changes, database writes, providers, paid operations, financial actions, deployment, merge or Whetzy writes occurred.

No acceptance control is promoted. GDI-00B remains IN_PROGRESS. The graph and journal remain dormant in the prepared composition; no operational distribution is claimed.

## 6. Next implementation tranche

1. Complete exact candidate inventory using `scripts/wi_gdi_consumer_inventory.py` and manually resolve every graph/journal candidate.
2. Add real SessionAuthority-bound DecisionJournal facades for create, envelope submission and forecast recording, with canonical ledger actors.
3. Add transaction-bound concurrency/revocation, payload-principal mismatch and audit-rollback tests.
4. Define graph compartment read/write authorization and test cross-compartment denial.
5. Prove Mission Control, RuntimeHost, agent tools and worker registries expose only the authenticated façades.
6. Reconcile all EventLedger actor categories without rewriting history.
7. Update the acceptance mapping only after FGT approves the control mapping and exact-SHA evidence exists.


## DecisionJournal write-facade implementation follow-up — 2026-11-29

The two non-envelope write paths identified above now have explicit runtime-authenticated alternatives:
- `create_authenticated()` derives the decision owner and EventLedger actor/version from a live runtime principal verified inside `BEGIN IMMEDIATE`.
- `add_forecast_authenticated()` derives forecaster identity and runtime version the same way; caller-supplied identity metadata is not accepted.

Both require the SessionAuthority to share the exact journal database. Four regression methods were added for transaction binding, canonical actor attribution, revoked-session denial and audit-failure rollback. They are AUTHORED / NOT EXECUTED.

This is not yet a production integration: no Mission Control route, agent tool or worker uses the new facades. Legacy methods remain trusted internal primitives. Authenticated envelope submission, raw read confinement and graph compartment authorization remain open. See `WI_GDI_00B_DECISION_JOURNAL_RUNTIME_AUTH_WRITE_FACADES_2026-11-29.md`.


## DecisionJournal status correction — 2026-11-29

The earlier open-boundary description above is superseded for the three write paths:
- `create_authenticated()`, `create_from_envelope_authenticated()` and `add_forecast_authenticated()` now verify the live runtime principal on the same `BEGIN IMMEDIATE` connection as the journal and EventLedger writes.
- RuntimeHost injects the canonical SessionAuthority at DecisionJournal construction. The authenticated methods fail closed if the journal is unbound or if a different same-database authority is supplied.
- Mission Control's atomic attachment check requires the exact RuntimeHost SessionAuthority object.
- Authenticated decision/envelope responses no longer call raw `get()`; they return only the proposal data written by that transaction, avoiding cross-agent forecast disclosure.

Still open: no Mission Control route, agent tool or worker invokes these facades; raw `get()` and `brier_scores()` remain internal primitives; InstitutionalGraph raw method confinement and compartment-aware reads/writes remain open; EventLedger actor-source reconciliation and exact-SHA test execution remain open. See `WI_GDI_00B_DECISION_JOURNAL_CANONICAL_RUNTIME_BINDING_2026-11-29.md`.

All new tests remain AUTHORED / NOT EXECUTED. No GDI-00B completion or acceptance PASS is claimed.


## 7. Graph and journal read-disclosure follow-up — 2026-11-29

See [WI_GDI_00B_DOCUMENT_BYTES_CONNECTOR_AND_GRAPH_READ_BOUNDARIES_2026-11-29.md](WI_GDI_00B_DOCUMENT_BYTES_CONNECTOR_AND_GRAPH_READ_BOUNDARIES_2026-11-29.md) for the exact-branch source findings.

- InstitutionalGraph's Owner facade verifies FGT in the read transaction, but `neighbors()` has no compartment predicate and the facade accepts no compartment grant. It is not safe as an agent/dept read API. Cross-compartment edge semantics must be defined before filtering is implemented.
- Raw DecisionJournal `get()` and `brier_scores()` are unauthenticated. `get_authenticated()` is Owner-only and includes all forecasts; it is not an agent-scoped reader. Runtime-authenticated write responses intentionally avoid returning the full raw projection.
- No DecisionJournal HTTP route or agent/worker reader was established in the inspected Mission Control/RuntimeHost surfaces. Keep all raw reads internal-only.
- No code behavior changed and no tests/scripts were run. Full consumer inventory remains deferred to the authorized local verification phase.



## 8. Implementation supersession — compartment-scoped graph read — 2026-11-29

This addendum supersedes the earlier open item in sections 2 and 7 regarding an explicit compartment predicate for authenticated graph reads.

- `InstitutionalGraphOwnerAccess.neighbors()` now requires a compartment.
- The underlying query filters by edge compartment and both endpoint-node compartments.
- Cross-compartment edges are withheld from a single-compartment projection.
- A regression test was authored for same-compartment visibility, cross-compartment suppression and fail-closed authority-bound unscoped reads. It has NOT been executed.
- Raw graph methods remain internal-only; this is not an agent/department facade and does not implement a multi-compartment declassification policy.
- See `WI_GDI_00B_EVENTLEDGER_GRAPH_JOURNAL_RECONCILIATION_2026-11-29.md` for the current method contract and verification status.
