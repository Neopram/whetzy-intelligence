# PHOENIX — Mission Control route inventory baseline (W2)

**Baseline:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`  
**Source:** `src/wi/mission_control.py`, blob `e285766974d9aafac596cf89d570d75d6f9fadfa`, 4,832 lines  
**Cross-check files:** `tests/test_mission_control.py` blob `3d18963e067e3d6d957eb68eb2ad1113b9e9007f`; `ui/app.js` blob `b9e12101fa9687238a8f488ce05f208426d96135`; `ui/wealth-capital.js` blob `efbd1d0888b1e1bc21886a180633f07174cac8cb`  
**Mode:** remote source inspection and deterministic text extraction; no runtime, tests, browser or local checkout.

## 1. Executive result

The historical 198-route matrix is not a valid count for current main. A fresh literal scan of the current Mission Control handler produced:

| Measurement | GET section | POST section | Combined |
|---|---:|---:|---:|
| Handler line range | 304–2192 | 2193–4832 | 304–4832 |
| Unique quoted `/api/` path strings | 139 | 191 | 301 |
| Total `/api/` string occurrences | — | — | 535 |
| Branch-condition lines matching path checks | 137 | 188 | 325 |

**These are source-text inventory metrics, not normalized route counts.** The literals include exact endpoint names, prefixes used by `startswith`, suffix checks, paths repeated in allowlists, and references used for owner-only gates. One dynamic route may be represented by a prefix literal; one exact route may appear multiple times. Do not call 301 the number of HTTP routes.

### Literal family distribution

| Method | Family | Unique literals |
|---|---|---:|
| GET | `/api/owner/*` | 94 |
| GET | `/api/agent/*` | 9 |
| GET | `/api/knowledge/*` | 5 |
| GET | `/api/whetzy/*` | 4 |
| GET | `/api/runtime/*` | 4 |
| GET | `/api/research/*` | 3 |
| GET | `/api/institution/*` | 3 |
| GET | `/api/operations/*` | 2 |
| GET | `/api/agents/*` | 2 |
| GET | Other exact/singleton families | 13 |
| POST | `/api/owner/*` | 148 |
| POST | `/api/agent/*` | 41 |
| POST | `/api/knowledge*` | 2 |

The scan was repeated against the exact current-main blob and the returned line count was 4,832. A source-aware parser is still needed to separate exact dispatch, prefix dispatch, suffix dispatch, allowlist membership, guard-only literals and dead/unreachable conditions.

## 2. HTTP boundary and authentication model

### GET

Observed order in `Handler.do_GET()`:

1. Parse the URL path with `urlsplit(self.path).path`.
2. Apply `_host_allowed()`, with a narrow platform health-probe exception.
3. Compute `owner_only` from explicit path families and exact paths.
4. For Owner-only requests, call `_owner_principal()` and require a principal dictionary with `role == OWNER`.
5. Dispatch explicit path branches; unknown paths inside KnowledgeStore and Whetzy namespaces return 404.

Owner-only path families include Whetzy, institution, operations, research, runtime and KnowledgeStore prefixes; the exact set includes core projections such as agents, tasks and missions. Agent-event reads are gated by the `/api/agents/*/events` pattern.

Not every `/api/*` string is an endpoint: some are only authorization-gate literals or dynamic prefixes.

### POST

Observed order in `Handler.do_POST()`:

1. Require allowed Host.
2. Require allowed Origin.
3. Reject `/api/knowledge` and nested KnowledgeStore paths with 405 before body interpretation.
4. Handle explicit Agent endpoints with Bearer authentication, verified principal role and route-specific service checks.
5. Apply a positive allowlist for Owner mutation paths. A path not in the set receives `405 Mutation is not exposed` and returns.
6. Only after that allowlist, parse the Owner token and process approved Owner operations.

**Important corrected control-flow fact:** unsupported `/api/whetzy` POST paths are not in the Owner mutation allowlist on current main. They receive 405 before the generic coordination-message fallback. The earlier PHOENIX claim that such a path could fall through is withdrawn. The generic `recipient_id` / `subject` / `body` fallback is reached only by an allowlisted route without an earlier dedicated branch; the intended route is `/api/owner/coordination/messages`.

A dedicated Whetzy POST guard could still be useful as defense-in-depth and as a local statement of the read-only contract. It is not a fix for a demonstrated current-main fallthrough.

## 3. High-risk route slices

### Whetzy observatory

Current main exposes these GET branches under the Owner-only `/api/whetzy/` prefix:

- `GET /api/whetzy/integration-status` — reports integration status from RuntimeHost/ledger.
- `GET /api/whetzy/summary` — local stewardship summary.
- `GET /api/whetzy/proposals` — local stewardship proposals.

There is no `POST /api/whetzy/source-read` handler on current main. PR #51 proposes that route; it remains a Draft proposal. The GitHub App/provider remains disabled and unconfigured in the main configuration baseline.

### JARVIS / mission lifecycle

The current POST allowlist and handlers expose the following distinct stages:

| Route | Current handler behavior | Authority / payload gate |
|---|---|---|
| `POST /api/owner/jarvis/mission-contract/propose` | Builds/prepares a structured MissionContract via `JarvisMissionContractService.prepare()` | Requires verified Owner role and actor FGT; exact keys `founder_request_id`, `proposal`; ExecutiveAuthority must be attached |
| `POST /api/owner/jarvis/mission-plan/propose` | Uses `JarvisMissionPlanBridge.propose_plan()` | Requires verified FGT Owner; exact keys `founder_request_id`, `proposal`, `tasks`; authority and dispatcher attached |
| `POST /api/owner/missions/plan/propose` | Calls `MissionPlanDispatcher.propose()` | Verified configured Owner; exact keys `mission_id`, `objective`, `department`, `tasks` |
| `POST /api/owner/missions/plan/dispatch` | Calls `approve_and_dispatch()` | Verified Owner session; exact keys `mission_id`, `plan_digest`, `approval_ref` |

These are structured API stages, not proof of a complete natural-language JARVIS interface. The UI scripts inspected do not contain the MissionContract/mission-plan propose or dispatch path. This agrees with the separate PHOENIX intent/UI finding: a governed intent adapter, human-readable plan, digest ratification and dispatch UI remain unproven.

### Coordination message creation

`POST /api/owner/coordination/messages` is in the positive Owner mutation allowlist. It reaches the generic fallback, which validates `recipient_id`, `subject` and `body`, then calls `CoordinationFabric.send()`. This is the intended generic message route and should remain exact-path constrained.

## 4. UI and test source cross-check

Static literal extraction, stripping query strings but retaining dynamic example paths, produced:

| File | Unique normalized `/api/` strings | Other observed evidence |
|---|---:|---|
| `src/wi/mission_control.py` | 301 | 4,832 lines |
| `tests/test_mission_control.py` | 185 | 2,917 lines; 121 `test_*` methods |
| `ui/app.js` | 176 | 2,091 lines; 142 `addEventListener` occurrences |
| `ui/wealth-capital.js` | 15 | 168 lines; 8 `addEventListener` occurrences |
| UI files combined | 177 | 110 normalized path strings also occur in the test file |

The UI path set is a subset of source path literals after normalization in this scan. Ten test path strings did not match a source literal exactly: seven are dynamic examples covered by source prefixes (Agent governance docket detail, Agent events, Owner governance docket detail, Owner memory export and Owner pilot detail); three are deliberate KnowledgeStore negative tests (two expect 405 and one nested bytes path expects 404). None of these ten is evidence of a missing route. Conversely, 126 source path strings did not occur in the test file and 124 did not occur in UI literals. Those deltas include guard-only literals, internal references, dynamic prefixes and API-only paths; they are candidates for manual crosswalk, not defect counts.

Earlier PHOENIX static inspection recorded 141 button tags, 135 unique button IDs and source-level bindings for the 135 ID-bearing buttons across the UI scripts; six navigation buttons use delegated/class listeners. This is event-wiring evidence only. It does not prove that the resulting action is authorized, reaches the intended handler, persists the expected state, renders the right outcome/error, or passes browser E2E.

## 5. Confirmed gaps and non-claims

1. **Normalized route inventory remains incomplete.** The literal scan is reproducible, but it does not yet produce one row per method/path/handler branch.
2. **Route-to-service/persistence/auth matrix remains incomplete.** High-risk JARVIS and Whetzy slices are mapped above; the full route surface is not.
3. **UI/API/test behavioral crosswalk remains incomplete.** Static URL overlap is not functional coverage.
4. **No tests were executed.** Test method counts and test source presence are not pass results.
5. **No browser E2E was executed.**
6. **No request was sent to Mission Control.** No side effect or exploitability claim is made.
7. **No Whetzy repository, credentials, connector, provider, runtime, worker, deployment or finance capability was activated.**

## 6. Next extraction and acceptance work

- Parse Python AST/control flow to capture each branch condition, method, exact/prefix/suffix semantics and return behavior.
- Resolve nested path parameters and query handling without counting example IDs as separate routes.
- For each row, record: handler line range, auth gate, role/scope, request schema, service call, persistence/ledger effect, status/error mapping, UI consumer and test references.
- Compare all routes with tests and UI handlers; classify API-only, UI-only, intentionally disabled, untested, dynamic and unknown.
- Prioritize routes that start/stop runtime, dispatch tasks, mutate finance/governance, handle model/provider policy, or cross the Whetzy trust boundary.
- Validate the extractor against hand-reviewed samples before publishing any normalized route count.

**Disposition:** W2 route inventory is PARTIALLY COMPLETE for static literal baseline and high-risk control-flow slices; NOT ACCEPTED as a complete route matrix.
