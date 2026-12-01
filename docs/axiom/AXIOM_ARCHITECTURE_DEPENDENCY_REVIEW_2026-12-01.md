# AXIOM Architecture and Dependency Review — exact main baseline

**Source:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`  
**Date:** 2026-12-01  
**Scope:** static Python relative-import topology, runtime composition, command entrypoints and related test declarations  
**Mode:** read-only source inspection; report written only to AXIOM branch

## 1. Complete static module topology

The exact file manifest and consolidated symbol index match every `src/wi/*.py` path:

- 147 repository modules;
- 147 uniquely indexed modules;
- 148 scan records because `decision_envelope.py` was indexed in two topic batches;
- zero missing or unexpected source paths.

The declaration/import index contains 42,134 source lines, 312 class declarations, 1,452 function declarations and 1,144 per-module import entries. These are lexical counts; nested declarations and normalized import lists are included.

The relative-import graph has **234 edges** between existing modules. **Zero missing relative-import targets** were found. This does not cover absolute/dynamic imports, runtime dependency injection, factories, reflection or conditional execution.

Artifacts:
- `AXIOM_CONSOLIDATED_SOURCE_INDEX_2026-12-01.json`
- `AXIOM_INTERNAL_IMPORT_GRAPH_PARTIAL_2026-12-01.json`
- `AXIOM_FILE_MANIFEST_2026-12-01.json`

## 2. Dependency hubs

| Module | Relative inbound imports | Relative outbound imports | Interpretation |
|---|---:|---:|---|
| `ledger.py` | 60 | 0 | Highly shared event-ledger dependency. This is consistent with a canonical evidence source; audit its schema and invariants rather than duplicating it. |
| `runtime_host.py` | 2 | 102 | Runtime composition root; it imports and wires many service authorities. |
| `mission_control.py` | 0 | 22 | HTTP/control-plane entrypoint and broad integration boundary. |
| `clearance.py` | 6 | 0 | Shared clearance policy/validation dependency. |
| `accounting.py` | 5 | 0 | Shared accounting authority used across financial and commercial services. |
| `runtime.py` | 4 | 7 | Runtime execution and session authority layer. |
| `scheduler.py` | 3 | 3 | Core task scheduler and queue integration layer. |
| `asset_registry.py` | 4 | 0 | Shared asset identity/registry dependency. |

Twenty-three modules have no inbound *static relative import* in the inspected graph. This is not an orphan finding. `cli.py`, `__main__.py` and `mission_control.py` are explicit package/console entrypoints; others may be test-facing, runtime-composed, script-invoked or dynamically referenced. They require a use-site search before any removal.

## 3. RuntimeHost — composition root, not automatically a defect

Pinned `src/wi/runtime_host.py`:
- 813 lines;
- 102 relative imports;
- 3 class declarations and 26 function declarations from the static index;
- `build_runtime_host(...)` constructs the runtime's shared authorities and service graph, including sessions, event ledger, mission store, scheduler, policy, model gateway, resource budgets, artifact vault, institutional governance, agent memory, Academy, ventures/assets, financial and accounting subsystems, AQIL, token-readiness systems, Whetzy gateway, supervisors and projections;
- it returns one prepared host map with service references and explicit readiness signals.

The concentration is largely explained by a composition-root responsibility. Splitting it blindly risks multiple sources of truth for session authority, database, event ledger, policy, scheduler, identity or shutdown lifecycle.

### Explicit gates visible in source

- Owner identity is validated as canonical `FGT`.
- Runtime principals are loaded from `config/runtime_principals.json`; enabled grants must match profiles, departments, skill taxonomy, owner approval and independently assessed skills.
- Model adapters are built from the model catalog; provider readiness and agent execution readiness are separate checks.
- Services requiring Founder authority are only instantiated when the matching Owner session authority is available and the owner is `FGT`.
- Whetzy GitHub App setup requires explicit opt-in; disabled/missing config returns no provider, and DPAPI credentials must live outside the repository. Client construction does not itself fetch source or call an external API.
- Host lifecycle starts as `PREPARED_NOT_STARTED`; runtime start requires explicit lifecycle action. The host status explicitly reports workers not started and providers not called.
- Supervisors/services are tied into host shutdown and drain semantics; automatic replay of interrupted work is explicitly false.

These are source-level controls, not evidence that every path has passed at runtime.

## 4. Mission Control — large control-plane boundary

Pinned `src/wi/mission_control.py`:
- 4,833 lines;
- 22 relative imports;
- one handler class with `do_GET` and `do_POST` as very large dispatch methods;
- current literal scan: 139 unique GET paths and 191 unique POST paths (330 method/path pairs; 301 unique path strings).

The file is an explicit console entrypoint in `pyproject.toml` (`wi-mission-control = wi.mission_control:main`), not an orphan module. The package also exposes `wi = wi.cli:main` and `python -m wi` via `src/wi/__main__.py`.

The source shows that `attach_runtime_host()` checks shared OwnerSessionAuthority identity, canonical database paths, runtime session authority, reviewer authority, graph access and decision journal before committing the in-memory attachment. On failure it is designed not to partially mutate the server attachment.

**Reorganization assessment:** Mission Control is a valid future extraction candidate because route dispatch and HTTP concerns are concentrated in two large methods. However, do not extract routes yet. First create a normalized method/path/auth/request-schema/response-schema/service/store/test matrix and preserve all current fail-closed behavior. Prefer route-family adapters that keep the existing Handler as a thin dispatcher only after a behavior-preserving boundary is demonstrated.

## 5. Test declarations relevant to this topology

Static test inventory at the same main SHA:

| Test file | Declared test methods | Relevant surface |
|---|---:|---|
| `tests/test_runtime_host.py` | 27 | lifecycle, startup/readiness, shutdown, process lease, secret handling, Whetzy DPAPI opt-in, supervisor tick admission |
| `tests/test_wi_scheduler_call_graph.py` | 3 | constructor consumers, queue writers and import aliases |
| `tests/test_model_orchestration_e2e.py` | 2 | provider fallback, quota/accounting and persisted deferred result |
| `tests/test_mission_plan_dispatcher.py` | 21 | digest-bound dispatch, atomicity, authorization, duplicate IDs, skill evidence |
| `tests/test_mission_plan_contract_bridge.py` | 9 | inert plan proposals, acceptance-criteria mapping, task bounds and tamper rejection |
| `tests/test_whetzy_github_app_provider.py` | 13 | read-only scope, token cache, repo restrictions, redirect denial, DPAPI secret failure paths |

A test method existing is not proof it ran or passed. Session 012 will collect exact-SHA workflow evidence.

## 6. Findings

| ID | Priority | Finding | Classification | State |
|---|---|---|---|---|
| AXDEP-001 | P2 | All 147 source module paths are indexed and match the exact file manifest. | SOURCE_INVENTORY_COMPLETE | CONFIRMED |
| AXDEP-002 | P2 | No unresolved relative import target exists within the 147-module package. | RELATIVE_IMPORT_TARGETS | CONFIRMED |
| AXDEP-003 | P2 | `ledger.py` is imported by 60 source modules and is a highly central dependency. | SHARED_AUTHORITY_HUB | CONFIRMED; semantics still need review |
| AXDEP-004 | P2 | `runtime_host.py` is the dominant composition root with 102 relative imports. | COMPOSITION_ROOT_CONCENTRATION | CONFIRMED; not yet a defect |
| AXDEP-005 | P1 | Mission Control's route dispatch is concentrated in 4,833 lines and requires route-level tracing before safe extraction. | CONTROL_PLANE_DISPATCH_CONCENTRATION | CONFIRMED |
| AXDEP-006 | P2 | 23 modules lack inbound static relative imports, but entrypoints/runtime DI/test uses are not fully traced. | POTENTIAL_ORPHAN_REVIEW | UNRESOLVED; no modules condemned |
| AXDEP-007 | P1 | Service construction has conditional gates for FGT, Owner sessions, provider readiness and explicit runtime lifecycle; each route must be checked against the service actually attached. | CONSTRUCTION_VS_ROUTE_WIRING | PENDING ROUTE TRACE |

## 7. Recommended organization

No code movement is justified by the present evidence.

1. Keep `RuntimeHost` as the single composition root until a tested, stable assembly boundary is proven.
2. Keep `EventLedger` as one canonical event authority; audit consumer invariants instead of cloning ledgers.
3. Normalize and map Mission Control route families before extracting the HTTP handler.
4. Trace no-inbound modules through CLI scripts, imports, tests, dynamic factories and packaging before classifying unused code.
5. Check every route's service lookup against `build_runtime_host` keys and conditional construction; a class existing in source does not prove a service is attached.
6. Reorganization should be incremental and contract-preserving, with no new duplicate authority.

## 8. Limits

No Python tests, import execution, app startup, database migration, browser test, provider call, Whetzy read, credential access, source edit or runtime activation was performed by this review. All observations are exact-source static inspections.
