# WI InstitutionalGraph Atomic Persistence — Batch 30

**Date:** 2026-11-26  
**Implementation PR:** [#14](https://github.com/Neopram/whetzy-intelligence/pull/14)  
**Implementation head inspected:** `ffa47ddce3e6cd46d6724dbd0fe607de9637ccdc`  
**Audit PR:** [#23](https://github.com/Neopram/whetzy-intelligence/pull/23)  
**Mode:** bounded persistence correction and regression-test authoring. Tests were not executed.

## 1. Change implemented

Batch 29 confirmed that `InstitutionalGraph` had a projection/ledger split-write window and did not verify that its database was the same file used by EventLedger. This batch closes those two persistence defects without claiming that the graph is ready for agent or UI integration.

### GRAPH-DB-01 — same-database invariant

`InstitutionalGraph.__init__` now resolves the configured database path and rejects construction if `EventLedger.database` resolves to a different file.

### GRAPH-TX-01 — atomic node creation

`add_node` now:
1. opens the configured SQLite database with a bounded connection timeout;
2. starts `BEGIN IMMEDIATE`;
3. inserts the graph node projection;
4. appends `graph.node.created` through `EventLedger.append_in_transaction` using the same connection;
5. commits both or rolls both back.

### GRAPH-TX-02 — atomic edge creation

`add_edge` now enables foreign keys, starts `BEGIN IMMEDIATE`, inserts the edge projection and appends `graph.edge.created` through the same transaction. An event-write failure cannot leave an edge projection without its audit event.

## 2. Regression tests authored

File: `tests/test_institutional.py`

- `test_graph_projection_and_ledger_rollback_together` injects EventLedger append failure after node and edge projection writes, and asserts both projection and event are absent after rollback.
- `test_graph_requires_shared_ledger_database` verifies that a graph cannot be initialized against a different ledger database.

Existing graph provenance, invalid-confidence and missing-endpoint tests remain in the file.

## 3. Security boundary remains open

This change fixes persistence consistency, not authorization.

The inspected class still:
- accepts `actor_id` as a caller-supplied string for writes;
- returns incoming and outgoing edges through `neighbors` without a verified principal;
- does not filter edge and endpoint data by principal compartment or need-to-know;
- has no integrated trusted Owner/Agent façade.

No graph route or RuntimeHost graph service was found in the inspected Mission Control/RuntimeHost composition. Therefore this remains a **pre-integration P0 blocker**, not a claim of active remotely reachable exposure. Do not connect it to Institute Observatory, Virtual Headquarters, agent tools or social graph reads until a trusted façade and negative ACL tests exist.

## 4. Acceptance updates

The PR #20 transformation acceptance file was extended without changing any status:
- CAP-04: atomic succession and promotion transitions plus trusted façade boundaries;
- CAP-13: graph same-database atomic writes, principal-bound mutation and compartment-filtered traversal;
- CAP-18: explicit pre-integration block on InstitutionalGraph until the trusted graph contract is complete.

The acceptance baseline remains `overall_status=IN_PROGRESS`, `accepted_capabilities=0`. These criteria are requirements, not evidence that the graph is already authorized or integrated.

## 5. Verification and non-claims

- Static source review: performed.
- Regression tests: authored, not executed.
- GitHub Actions workflow-run lookup for exact PR #14 head `ffa47ddce3e6cd46d6724dbd0fe607de9637ccdc`: empty workflow-run list.
- No local Python execution, full suite, coverage, concurrency test, live API test or independent security review was performed.
- No capability accepted, no wave closed, no merge/deployment/provider activation, no financial action and no Whetzy repository access occurred.

## 6. Next bounded work

1. Complete repository-wide caller inventory for InstitutionalGraph and its containing institutional module.
2. Define graph principal contract: Owner global view, Agent self/authorized compartments, explicit delegation only, and no caller-selected actor identity.
3. Implement a trusted façade with compartment filtering over both edges and endpoints, including mixed-compartment edges and revocation tests.
4. Only then add a read-only graph projection to Mission Control/Observatory, using the existing graph as the single source of truth.
5. Execute graph, Academy, succession, career, merit, training and Mission Control tests on a pinned PR #14 checkout before changing acceptance statuses.
