# WI Core Documentation vs Code Reality — Batch 05

**Date:** 2026-11-26  
**Code baseline:** `feature/master-continuation-execution-program` at `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Method:** read-only comparison of architecture/runbook documents against inspected source, config and tests.

## 1. Confirmed alignment

These documents correctly distinguish ambition from current implementation and remain useful as architectural authority:
- `docs/MASTER_BLUEPRINT.md`: owner-directed, default-deny, compartments, zero-budget-first, no live trading/custody and no unbounded autonomy.
- `docs/IMPLEMENTATION_CONTRACT.md`: exact-scope approval, append-only evidence, no completion without tests/security/failure handling/rollback/documentation.
- `docs/SECURITY_MODEL.md`: deterministic policy separate from LLM, untrusted model/external content, exact approval binding, kill switch and financial isolation.
- `docs/WI_SYSTEM_ARCHITECTURE_V2.md`: explicitly labels itself architecture specification and says its full system is not already implemented or running.
- `docs/WI_ENTERPRISE_EVOLUTION_V2.md`: explicitly labels aspirational capabilities as non-runtime claims.
- `docs/CONNECTOR_REGISTRY.md`: explicitly says design only and no external service connected.
- `docs/LOCAL_VERIFICATION.md`: explicitly states its verification command has not yet been executed against the checkout and defines AUTHORED vs EXECUTED vs PASSED correctly.

## 2. DOC-11 — Owner activation runbook uses a non-canonical Owner ID

**Evidence**
- `docs/OWNER_ACTIVATION_RUNBOOK.md` instructs `$env:WI_OWNER_ID = "owner"`.
- `src/wi/mission_control.py` creates the OwnerSessionAuthority with `WI_OWNER_ID` defaulting to `owner`.
- `src/wi/runtime_host.py::validate_runtime_owner_identity` requires `configured_owner_id == "FGT"`; it also rejects an injected OwnerSessionAuthority whose `owner_id` differs.
- `tests/test_runtime_host.py` explicitly confirms `owner` is not the canonical identity and `FGT` is.

**Reality:** the runbook's current environment example can start Mission Control but is incompatible with preparing the canonical runtime host. It must not be followed unchanged for runtime activation.

**Closure:** update the runbook to one canonical value `WI_OWNER_ID=FGT` and explain that both Mission Control and RuntimeHost must share the same FGT OwnerSessionAuthority. Add a preflight that reports the exact mismatch without exposing secrets. Do not silently map `owner` to `FGT`.

## 3. DOC-12 — Runbook overstates empty-principal rejection; RuntimeHost behavior and test disagree

**Evidence**
- `config/runtime_principals.json` contains an empty list.
- `build_runtime_host` reads the list, checks that it is a list, then loops through entries. It does not explicitly reject an empty list. It computes `agent_execution_ready = bool(principals)`; the worker pool is `None` unless principals and all readiness prerequisites exist. The host can be assembled in a dormant state with zero agent IDs.
- `docs/OWNER_ACTIVATION_RUNBOOK.md` says: “The host factory refuses an empty manifest.”
- `tests/test_runtime_host.py::test_runtime_does_not_start_without_explicit_principals` expects `RuntimeHostUnavailable`, but its temporary fixture creates only `runtime_principals.json`, not the required `departments.json`, `skill_taxonomy.json`, model catalog and other config files. The inspected code attempts to read `departments.json` before it could validate an empty principal list, so the fixture can raise `FileNotFoundError` instead of the expected `RuntimeHostUnavailable`.

**Reality:** the implementation, runbook and test fixture do not agree on the contract for an empty principal list. The exact test is predicted to fail with the current source/fixture; this is a static prediction, not an executed test.

**Closure:** choose and document one contract rather than assuming either behavior. Two valid designs exist: (A) allow a fully configured host to be prepared in a dormant Owner-only state with zero principals, `agent_execution_ready=false`, `worker_execution_ready=false`, no worker pool and no background execution; then update the runbook and test to assert this state; or (B) reject zero principals early with `RuntimeHostUnavailable`; then add that explicit check and a complete fixture that isolates the empty-manifest condition. In either design, the current test fixture must include all required catalog files or deliberately test the first validation step, so it does not accidentally assert `RuntimeHostUnavailable` while the code raises `FileNotFoundError`. The current implementation is closer to design A when the full config tree is present.

## 4. DOC-13 — Runtime supervision document contains stale test counts

`docs/RUNTIME_SUPERVISION.md` says its focused files contain:
- 18 RuntimeSupervisor tests;
- 17 RuntimeHost tests;
- 15 WorkerSupervisor tests;
- 18 AgentRuntime tests;
- 9 provider-adapter tests.

The inspected implementation branch currently contains:
- `tests/test_runtime_supervisor.py`: 20 declared methods;
- `tests/test_runtime_host.py`: 20;
- `tests/test_worker_supervisor.py`: 16;
- `tests/test_runtime.py`: 23;
- `tests/test_providers.py`: 11.

**Reality:** the prose count is stale and the label “AgentRuntime tests” is not a one-to-one file name. The current counts are source declarations, not executed results.

**Closure:** replace hand-maintained counts with a generated test inventory or omit counts from subsystem documents. State exact filenames and SHA, and always label them authored/not executed until real evidence exists.

## 5. DOC-14 — Architecture document references a model candidate not present in the current catalog

`docs/ARCHITECTURE.md` says Model Gateway selects an eligible free OpenCode model or existing Ollama model. The current `config/model_catalog.json` contains OpenRouter/NVIDIA Nemotron, Google Gemini and Ollama Local; it contains no OpenCode entry. All three current entries are disabled/unavailable with no fresh quota/terms/benchmark evidence.

**Reality:** provider-neutral model routing exists, but no model is currently eligible. The architecture phrase is stale or ambiguous and must not imply OpenCode is a configured runtime model provider.

**Closure:** describe the catalog as the source of provider/model eligibility and list OpenCode only as a developer tool if that is the intended meaning. State explicitly that the current catalog yields no eligible model until Owner-reviewed evidence is added.

## 6. DOC-15 — External model adapter prose should be synchronized to the actual catalog

`docs/EXTERNAL_MODEL_ADAPTERS.md` documents GroqCloud and OpenRouter adapters. The fixed endpoint registry in `src/wi/providers.py` supports GroqCloud, OpenRouter, OpenRouter/NVIDIA, Google Gemini and Ollama Local; the current model catalog includes only OpenRouter/NVIDIA, Google Gemini and Ollama Local. All catalog entries remain disabled.

**Reality:** the code's adapter registry is broader than the active candidate catalog. The docs are not wholly false, but should distinguish adapter support from catalog eligibility and activation.

**Closure:** generate the supported-provider list from `_ENDPOINTS` or maintain a single provider manifest consumed by docs/tests; state which candidates are catalogued, enabled, verified and actually reachable as separate fields.

## 7. DOC-16 — Local verification is the intended zero-cost path, but no execution evidence exists

`docs/LOCAL_VERIFICATION.md` says GitHub Actions are not required and local compile/JSON/Node/unittest commands are the supported zero-cost verification path. It also explicitly says the command has not been run against the checkout. This is consistent with the missing valid hosted-runner evidence.

**Closure:** preserve the zero-cost local verification path. A trusted owner/reviewer must run the exact commands on the final candidate SHA and record OS/Python/Node versions, command, exit code and logs. A local pass still does not establish production readiness, external connectivity, Windows DPAPI behavior unless on Windows, or backup/restore.

## 8. Required corrections backlog

| ID | File(s) | Required correction |
|---|---|---|
| DOC-11 | `OWNER_ACTIVATION_RUNBOOK.md`, `mission_control.py`, `runtime_host.py` | Align canonical Owner identity to FGT; add environment preflight |
| DOC-12 | `runtime_host.py`, `test_runtime_host.py`, `OWNER_ACTIVATION_RUNBOOK.md` | Define empty-principal contract and make implementation/test/runbook agree |
| DOC-13 | `RUNTIME_SUPERVISION.md`, test inventory | Remove stale test counts or generate them |
| DOC-14 | `ARCHITECTURE.md`, `model_catalog.json` | Remove ambiguous OpenCode model claim; reflect no currently eligible model |
| DOC-15 | `EXTERNAL_MODEL_ADAPTERS.md`, `providers.py`, `model_catalog.json` | Separate adapter-supported providers from catalogued/enabled/verified candidates |
| DOC-16 | `LOCAL_VERIFICATION.md` | Execute on final SHA and attach evidence; preserve zero-cost policy |

## 9. Status

- Core constitutional and security documents are broadly aligned with the actual controlled-autonomy design.
- The detailed runbook contains at least two runtime activation contradictions (Owner ID and empty-principal behavior).
- Runtime supervision test counts are stale.
- Architecture's OpenCode model phrase is not represented in the current model catalog.
- No source or config edits are included in this batch.
- No tests were executed.
