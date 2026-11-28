# WI Career, Merit, Succession and Institutional Graph — Implementation Reconciliation Batch 29

**Date:** 2026-11-26  
**Implementation PR:** [#14](https://github.com/Neopram/whetzy-intelligence/pull/14) — `feature/master-continuation-execution-program`  
**Implementation source head inspected:** `e92577cc351419f8f9e942ccedbf6e6b75842e61`  
**Audit PR:** [#23](https://github.com/Neopram/whetzy-intelligence/pull/23) — `audit/wi-code-reality-and-closure-plan`  
**Mode:** bounded implementation plus static source/test inspection. No local execution environment or Actions run was available for this head. Tests authored in this batch are NOT executed.

## 1. Scope and evidence

This batch continues the service-boundary review from Batches 20, 24 and 26. It inspects:
- `src/wi/institutional.py` — InstitutionalGraph;
- `src/wi/career.py` — CareerService;
- `src/wi/merit.py` — MeritEngine;
- `src/wi/succession.py` — SuccessionRegistry;
- `src/wi/academy.py` — authenticated Academy façade;
- `src/wi/runtime_host.py` — service construction and exposure;
- `src/wi/mission_control.py` — Academy API routes;
- `tests/test_academy.py`, `tests/test_succession.py`, `tests/test_career.py`, `tests/test_merit.py`, and `tests/test_mission_control.py`.

## 2. Implemented in PR #14 — succession write atomicity

### SUCCESSION-TX-01 — transaction-aware registry operations

`SuccessionRegistry` now has transaction-aware methods:
- `create_role_in_transaction`;
- `add_candidate_in_transaction`;
- `assess_readiness_in_transaction`;
- `appoint_successor_in_transaction`.

Each method requires an active caller-owned SQLite transaction, verifies that the transaction targets the registry database, and appends the corresponding EventLedger event using the same connection. The existing public/internal convenience methods remain as atomic `BEGIN IMMEDIATE` wrappers.

The constructor also verifies that SuccessionRegistry and EventLedger use the same database. This avoids silently creating a split-store transaction that SQLite cannot make atomic.

### ACADEMY-TX-02 — one transaction for succession projection + Academy history + ledger

`AcademyService` now verifies that its SuccessionRegistry and MeritEngine share the Academy database, in addition to the pre-existing ledger, KnowledgeRegistry and CareerService checks.

The following operations now use one `BEGIN IMMEDIATE` transaction spanning the SuccessionRegistry projection, its ledger event and the append-only `academy_succession_events` row:
1. create succession role;
2. add candidate;
3. assess readiness;
4. appoint successor.

The Academy succession history writer now requires the active caller-owned transaction and checks the database identity. It is no longer an independently committed side write.

### CAREER-TX-02 — promotion review and career state are atomic

Previously, `review_promotion` committed the Academy review projection and ledger event, then called `CareerService.record` in a separate transaction. A failure in the second operation could leave an approved promotion without its career-state event.

The approved promotion's `career.state.changed` event is now appended with `CareerService.record_in_transaction` before the Academy review transaction commits. The review projection, Academy ledger event and career event now commit or roll back together.

## 3. Regression tests authored

### `tests/test_academy.py`
- `test_succession_projections_and_ledger_rollback_as_one_transaction`: failure injection after the SuccessionRegistry write checks rollback for role creation, candidate addition, readiness assessment and successor appointment. It checks both domain projections and ledger events.
- `test_promotion_review_and_career_projection_rollback_together`: injects failure after the career event append and checks that promotion review, Academy ledger and career ledger all roll back.

### `tests/test_succession.py`
- `test_standalone_role_write_rolls_back_when_ledger_append_fails`: verifies the standalone wrapper does not leave a role projection if the ledger append fails.
- `test_transactional_helpers_require_active_transaction_on_registry_database`: rejects a missing caller transaction and a transaction connected to another database.

These are authored regression tests only. No test result is claimed.

## 4. Current service authority boundaries

### CareerService
- The inspected Mission Control paths do not expose CareerService directly.
- Academy is the façade for promotion review and career progression.
- `record` and `record_in_transaction` accept actor IDs as parameters; these remain internal primitives. Do not expose them as direct agent or HTTP tools.
- `institutional_cv` reads the ledger projection and has no principal parameter. No direct Mission Control route was found in the inspected route source. Keep it behind an authenticated projection if later exposed.

### MeritEngine
- RuntimeHost constructs MeritEngine and passes it into AcademyService.
- The inspected Agent API calls `AcademyService.assess_merit`, which verifies the Agent session, assessor role/skills, non-self assessment, department and evidence before calling MeritEngine.
- No direct MeritEngine Mission Control route was found in the inspected source.
- `MeritEngine.assess` still accepts raw evaluator IDs and is not an authorization boundary. Keep it internal and do not expose the engine directly.

### SuccessionRegistry
- RuntimeHost constructs and retains the registry; AcademyService receives the same instance.
- Mission Control exposes succession actions through the Owner/Agent Academy routes, which delegate to AcademyService. Academy Owner methods verify an actual OwnerSessionAuthority session and require `owner_id == FGT`; Agent assessment requires a verified Agent session and qualified assessor scope.
- SuccessionRegistry methods still accept actor/owner IDs as data. They are internal transaction primitives, not independently authenticated APIs. Do not expose the registry directly to agents or network routes.
- Succession readiness and appointments remain descriptive continuity records. They do not provision runtime permissions, credentials, clearance or financial authority.

### InstitutionalGraph — still blocked before integration

Static source inspection confirms:
- `InstitutionalGraph.add_node` and `add_edge` accept caller-provided `actor_id` values and commit the graph projection before separately appending the ledger event.
- `neighbors` returns graph edges without principal or compartment filtering.
- Its constructor does not verify that graph and ledger databases are the same file.
- No construction/import path was found in the inspected RuntimeHost and Mission Control files, and no Mission Control route was found for this graph.

Disposition: **pre-integration P0 blocker**, not a confirmed remotely reachable vulnerability. Do not connect this class to Institute Observatory, social graph, agent tools or Mission Control until it has a trusted principal-aware façade, compartment filtering, same-database transaction coordinator and negative authorization/rollback tests. A repository-wide caller inventory remains required before classifying it as wholly unused.

## 5. Verification matrix

| Area | Source change | Regression tests | Execution | Acceptance |
|---|---|---|---|---|
| SuccessionRegistry atomic operations | Implemented | Added | Not run | Pending |
| Academy succession history atomicity | Implemented | Added | Not run | Pending |
| Promotion + CareerService atomicity | Implemented | Added | Not run | Pending |
| Succession standalone wrapper rollback | Implemented | Added | Not run | Pending |
| CareerService direct authorization boundary | Internal-only requirement documented | Existing tests only | Not run | Not accepted as public API |
| MeritEngine direct authorization boundary | Internal-only requirement documented | Existing tests only | Not run | Not accepted as public API |
| InstitutionalGraph auth/compartment/atomicity | Open | Required | Not run | Blocked before integration |

## 6. Remaining work and next order

1. Execute `test_succession`, `test_academy`, `test_career`, `test_merit`, `test_training` and the relevant Mission Control tests on the exact PR #14 head.
2. Complete a repository-wide caller inventory for CareerService, MeritEngine, SuccessionRegistry and InstitutionalGraph, including scripts, worker jobs, plugin/tool registration and test-only call sites.
3. Add explicit negative tests proving direct registry/engine primitives cannot be reached through agent or HTTP tool surfaces.
4. Implement InstitutionalGraph's trusted façade and atomic writes only after the caller inventory establishes the intended API and data-compartment policy.
5. Review promotion/succession concurrent transitions, idempotency, append-only Academy history, and whether multiple READY candidates require explicit revalidation after incumbent changes.
6. Only then update the relevant CAP acceptance records. Source implementation alone does not set a capability to ACCEPTED.

## 7. Non-claims

- No local tests, CI, HTTP runtime, concurrency stress or fault-injection test was executed.
- GitHub Actions workflow-run lookup for this exact PR #14 head returned an empty list.
- No capability is accepted and no wave is closed by this batch.
- No PR merge, deployment, provider activation, external publication, financial action or Whetzy repository access occurred.
