# NÉMESIS — UI control-to-action adversarial inventory

**Repository:** Neopram/whetzy-intelligence  
**Inspected source:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`  
**Scope:** static source inspection of `ui/index.html`, `ui/app.js`, `ui/wealth-capital.js`, and `ui/office-3d.js`  
**Execution:** no browser, HTTP server, backend, tests, provider, or runtime started  
**Disposition:** inventory and attack plan; not an E2E acceptance report

## Executive verdict

The first NÉMESIS pass does **not** find dead buttons by source-reference count: all 135 identified button IDs have a source-level binding in the inspected JavaScript. The HTML contains 141 button elements: 135 have IDs and 6 are ID-less controls.

- 126 IDs have a direct click-listener reference.
- 9 IDs use the shared `bindJsonAction` helper.
- 0 IDs have no matching listener/helper pattern in this extraction.
- 141 distinct API path literals were found in the bounded per-control source windows. This is not a normalized route count and some controls call shared helpers or multi-step functions.

**Important correction to the easy victory:** source binding is the weakest possible gate. It does not prove that the correct API is called, that the server route exists, that permissions match the button label, that the mutation is transactional, that duplicate clicks are safe, that failures are rendered truthfully, or that the browser state refreshes from the authoritative backend.

The ID-less controls are navigation/camera/view controls, not evidence of missing API listeners. They still need keyboard, focus, pointer, and browser behavior checks.

## Adversarial findings

### NEM-UI-01 — 135/135 wired is not 135/135 working

All 135 button IDs are referenced by a direct listener or shared JSON-action binder. That is a positive source fact, but the prior PHOENIX statement should be read narrowly: "source-level binding found." No browser E2E or behavioral test was executed. A handler can be wired and still call the wrong route, submit stale values, report success prematurely, or leave stale UI state.

**Attack:** for each control, verify method/path/payload, Owner identity, server guard, service preconditions, persistence/event, idempotency, failure behavior, and refreshed UI projection.

### NEM-UI-02 — the UI exposes powerful operations whose readiness depends on dormant services

Runtime start/stop, workers, operations, mailbox, reconciliation, financial recovery, release approval, finance approvals, and provider actions are visible controls. The backend frequently returns 503 when the corresponding RuntimeHost service is not attached. RuntimeHost and providers are disabled/dormant by default in the current configuration.

**Attack:** distinguish "button is enabled after Owner login" from "service is attached and operation is safe." Test absent service, partially prepared host, stale lifecycle state, concurrent clicks, shutdown races, and timeout recovery. UI readiness must be derived from authoritative service capability state, not just Owner authentication.

### NEM-UI-03 — JARVIS is not the same thing as sending a message to an agent

The UI's `owner-send-message` posts to `/api/owner/coordination/messages`; its own status says the message is stored and ready for an explicitly requested response if RuntimeHost is attached. `owner-process-message` separately calls `/api/owner/coordination/process`. The current PHOENIX source review found no shipped UI reference to the MissionContract proposal, MissionPlan proposal, or plan-dispatch endpoints.

**Attack:** do not label this interface "JARVIS understands and executes Founder intent." It is a persisted coordination-message workflow. A real JARVIS vertical slice still needs semantic interpretation, ambiguity handling, plan preview, exact digest, Owner ratification, and only then canonical dispatch.

### NEM-UI-04 — high-impact controls require server-side FGT proof, not a disabled button

The inspected server has explicit FGT Owner checks for sensitive examples including Business Studio release approval and accounting period-close approval. Other endpoints use a generic `role == OWNER` check (for example the pilot acceptance branch). That difference may be legitimate for a record-only operation, but it must be intentional and documented against the authority matrix. A client-side button state is never authorization.

**Attack:** classify every mutation by authority class (FGT-only, Owner, delegated agent, or read-only); compare exact actor ID, role, compartment, evidence reference, and side-effect boundary at the server. Review all exceptions, especially finance, governance, commercial release, provider capability, and recovery.

### NEM-UI-05 — success copy is not independent outcome evidence

Several UI handlers display narrow status messages such as "acceptance recorded", "release approval recorded", "period is ...; lock ...", or "paper order simulated". These are better than claiming external execution, but must be checked against returned server status and subsequent readback. The pilot-accept UI explicitly says no pilot execution occurred; the release-approval UI explicitly says unpublished and undeployed; restore is a preview, not live restore.

**Attack:** force 4xx/5xx, timeout-after-commit, stale readback, duplicate submit, malformed JSON, and browser refresh. The UI must not claim success when the authoritative readback disagrees.

### NEM-UI-06 — static route literals are not an endpoint contract

The current HTML/JS contains many endpoint strings and shared helper flows. Literal scans can overcount because they include route prefixes, refresh calls, comments, and multi-step helper functions; they can undercount dynamic path construction. A trustworthy matrix must parse handler boundaries and trace each action to the exact server branch and service.

**Attack:** generate the control→handler→method/path→server branch→service→persistence/event→authorization→test matrix from source-aware extraction, then validate each row with negative and positive HTTP tests.

## Verified source examples (not runtime-tested)

| Control | UI request | Server-side observation |
|---|---|---|
| `owner-send-message` | POST `/api/owner/coordination/messages` | Persists an Owner coordination message; does not itself prove a JARVIS mission |
| `owner-process-message` | GET thread, then POST `/api/owner/coordination/process` | Separate processing action; runtime/agent availability remains a dependency |
| `commercial-pilot-accept` | POST `/api/owner/pilot/accept` | Records Owner acceptance; UI says no pilot execution occurred |
| `studio-release-approve` | POST `/api/owner/business-studio/releases/approve` | Requires FGT Owner; release remains unpublished/undeployed |
| `accounting-close-approve` | POST `/api/owner/finance/period-close/approve` | Requires FGT Owner and attached accounting close service |
| `financial-restore-preview` | POST `/api/owner/finance/recovery/restore-preview` | Preview only; does not execute live restore |
| `research-search-button` | POST `/api/owner/research/search` | Requires Tavily explicitly enabled; results are shown as quarantined/unverified |
| `w10-run-create` | `bindJsonAction` → `/api/owner/aqil/research-runs` | Records a research run plan; does not demonstrate a completed experiment |

## Mandatory test plan before any "button complete" claim

1. **Binding:** one and only one listener per control; no duplicate listener after reconnect/refresh; no orphan controls.
2. **Auth:** no token, expired token, revoked token, non-Owner, Owner-but-not-FGT, wrong compartment, and forged client actor.
3. **Payload:** missing/unknown fields, malformed JSON, oversized body, invalid enum, invalid reference, stale evidence, and Unicode/control characters.
4. **Idempotency:** double click, retry after timeout, concurrent duplicate requests, and response loss after commit.
5. **State:** service absent, service prepared/dormant, service degraded, concurrent stop/start, and stale UI projection.
6. **Persistence:** assert database rows and EventLedger effects; rejected requests must leave no unintended side effects.
7. **Truthful UI:** returned status, backend readback, and displayed status must agree; error paths must not leave controls falsely enabled.
8. **Accessibility:** keyboard activation, focus visibility, disabled-state announcement, labels, and responsive browser behavior.
9. **Financial/release actions:** use synthetic data only; prove no payment, publication, deployment, wallet, or external commitment is triggered by a record/approval control unless a separately approved execution path exists.

## Limitations and non-claims

- This is remote source inspection against the pinned main SHA only.
- No tests or browser automation were run.
- No server, RuntimeHost, worker, model provider, web provider, Whetzy connector, wallet, payment, or deployment was activated.
- The ledger is a source inventory. It is not a complete semantic endpoint map; `api_path_literals` are bounded source-window literals.
- No finding here establishes exploitability. Authority mismatches are review targets until the full Owner identity model and service contract are traced.
- NÉMESIS may recommend disabling or removing a control if its promise cannot be substantiated by an exact contract and tests.

**NÉMESIS verdict:** the UI is more wired than the previous fear suggested, but its behavioral truth is still unproven. We do not have 135 working controls; we have 135 source-bound controls awaiting contract and browser verification.


## Cross-audit correction — Whetzy POST namespace (PHOENIX PR #55)

NÉMESIS reviewed its initial assumptions against PHOENIX's complete Mission Control control-flow trace. The earlier PR #50 description of a current-main Whetzy POST fallthrough is **withdrawn**: current main's positive Owner mutation allowlist already rejects unsupported Whetzy POST paths before the generic coordination-message fallback. No demonstrated current-main exploit path is established. PR #50 is defense-in-depth and code clarity. PR #51 combines the exact FGT source-read exception with the namespace guard; #50 and #51 must not be merged independently unchanged. The existing unsupported-POST status on current main is 405, and regression expectations must preserve that unless a deliberate API-contract change is separately justified.
