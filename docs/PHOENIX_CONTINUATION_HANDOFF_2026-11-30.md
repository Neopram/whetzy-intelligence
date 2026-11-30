# PHOENIX — Continuation Handoff

**Updated:** 2026-11-30 (Europe/Athens)  
**Repository:** Neopram/whetzy-intelligence  
**Audit baseline:** main@d9b7c076606086d26bfb819629fb058b9ece387a  
**Programme branch:** program/phoenix-adaptive-audit-2026-11-30  
**Draft PR:** #55 — https://github.com/Neopram/whetzy-intelligence/pull/55  
**Status:** OPEN / DRAFT / NOT MERGED. Resolve the current branch head from GitHub on resume; do not rely on a hardcoded programme-head SHA.

## Binding decisions

Complete WI scope; adaptive evidence-led execution; preserve-first; initial audit read-only; all remediation on isolated branches/PRs; no direct main writes; FGT approval required for destructive, security/permission, credential, provider, financial, external, deployment and release actions. No tests/runtime/provider/connector/deployment actions are claimed unless exact evidence is attached.

## Completed in this tranche

1. Captured exact main SHA and complete recursive tree (810 entries, 785 blobs; not truncated).
2. Captured inventory: 334 Python, 174 Python test, 5 JS/TS/TSX, 79 JSON, 347 Markdown, 9 PowerShell, 2 YAML, 1 TOML.
3. Recorded open Draft PRs #47–#54 and identified branch divergence/overlap requiring review.
4. Created PHOENIX master plan, baseline JSON and initial findings report; linked them from docs/INDEX.md.
5. Created Draft PR #55 containing documentation/baseline artifacts only.
6. Inspected Mission Control, UI scripts, HTTP tests, JARVIS contract/bridge, mission dispatcher, scheduler, AgentRuntime, RuntimeHost and Whetzy gateway/reader code at the pinned main SHA.
7. Added PHOENIX_W2_ROUTE_AND_MISSION_LIFECYCLE_REVIEW_2026-11-30.md with the detailed adversarial review of POST routing, PR #47 idempotency, PR #49–#51 trust boundary, and JARVIS intent/dispatch gap.
8. Added PHOENIX_W1_DOCUMENT_AUTHORITY_AND_SUPERSESSION_LEDGER_2026-11-30.md and indexed it. It reconciles the high-impact Hours/scorecard, W0 snapshot, Whetzy, Mission Control, JARVIS, GDI, AOS, technology and deployment reports; explicitly marks W1 as partial rather than claiming all 347 Markdown files were reviewed.
9. Confirmed PR #48 and #52 both modify Horas/trabajo.md and docs/INDEX.md; treat them as one combined documentation review set. Confirmed PR #50/#51 overlap on the Mission Control POST boundary; do not merge both unchanged.
10. Added PHOENIX_W2_MISSION_CONTROL_ROUTE_INVENTORY_2026-11-30.md: exact-main raw literal counts (139 GET, 191 POST, 301 union), handler auth order, Whetzy/JARVIS route slices, UI/test string cross-check and normalization limitations. Ten test-only strings were classified as seven dynamic-prefix examples and three intentional KnowledgeStore negative tests; no missing route inferred.
11. Added PHOENIX_W3_JARVIS_MISSION_LIFECYCLE_REVIEW_2026-11-30.md. It distinguishes conversational Direct Line from structured MissionContract, confirms no JARVIS principal in the 39-entry agents.json, identifies missing UI intent/plan/ratification wiring and parent mission finalization, and finds PR #47's replay proof omits approval/dispatch ledger residue checks.
12. Added PHOENIX_W4_NEMESIS_ADVERSARIAL_CAMPAIGN_2026-11-30.md: 48 synthetic test cases across HTTP, Whetzy source-read, proposal idempotency, FGT dispatch, runtime, artifact review, mission closure and JARVIS authority. TEST DESIGN ONLY; none executed.
13. Inspected latest PR #55 auto-run 46358470441: both jobs have runner_id=0, blank runner names, empty steps; step endpoint empty and job logs return BlobNotFound. No runner was assigned and no job step ran. Root cause remains unobservable. We did not manually rerun workflows.
7. Confirmed all 135 ID-bearing HTML buttons have source-level bindings across app.js and wealth-capital.js; six navigation buttons use delegated/class listeners. This is wiring evidence, not E2E proof.
8. Identified the JARVIS gap: structured MissionContract validation/dispatch exists, but the pure builder explicitly does not parse natural language or call a model; no shipped UI script references the contract/plan/dispatch endpoints.
9. Identified main's deterministic proposal retry collision; PR #47 proposes exact, digest-checked idempotent replay.
10. Identified main's unsupported Whetzy POST fallthrough to generic Owner message dispatch; PR #50 proposes the namespace guard; PR #51 includes the guard plus an explicit FGT-only one-file read route. Treat #50/#51 as one trust-boundary review, not two blind merges.
11. Confirmed RuntimeHost is dormant by default, runtime principal registry empty, model/research providers disabled, Whetzy App unconfigured, deployment not provisioned.
12. Recorded that all tests and browser E2E remain NOT EXECUTED in this remote tranche.

## Current findings

- PHX-W0-01: main W0 reconciliation document's opening snapshot is stale; PR #48 contains a refresh.
- PHX-W2-01: historical 198-route matrix is pinned to older source. Current-main raw scan has 139 GET, 191 POST and 301 combined unique `/api/` string literals; the new W2 inventory documents method guards, auth order and limits. It is not a normalized route count; AST/control-flow extraction remains open.
- PHX-W2-02: UI/API/service/test behavioral crosswalk remains incomplete despite source-level button wiring.
- PHX-SEC-01: first fallthrough claim withdrawn after full do_POST trace. The positive Owner mutation allowlist returns 405 for unsupported Whetzy paths before the generic fallback. PR #50/#51 namespace guards are defense-in-depth; #51 additionally proposes a new FGT source-read route.
- PHX-MISSION-01: identical JARVIS proposal retry collides after successful persistence; PR #47 proposes exact replay verification.
- PHX-JARVIS-01: no free-text intent interpretation or shipped UI route for MissionContract/plan/dispatch found.
- PHX-OPS-01: no active runtime principals; runtime remains prepared/dormant.
- PHX-WHETZY-01: connector is not configured or connected.
- PHX-TEST-01: no exact-SHA local verification or browser E2E evidence. Latest PR #55 run 46358470441 has both jobs failed with runner_id=0, blank runner names, empty steps and BlobNotFound job logs; no step executed, but root cause remains unobservable.

Severity labels are priority gates, not claims of exploitability. PR proposals are not accepted fixes until reviewed and tests executed.

## Next adaptive batch

### W1-A — document authority and supersession ledger
- Read docs/INDEX.md and all existing audit batches.
- For each audit, record its source SHA, paths/symbols, scope, status, superseding PR/commit and current applicability.
- Prioritize documents whose source SHAs predate major merges.
- Do not rewrite historical reports; append current-SHA dispositions.

### W2-A — current Mission Control route matrix
- Build a source-aware extractor for exact/prefix route conditions, method, guard, payload schema, service call, side effects, UI consumer and tests.
- Normalize dynamic identifiers and query strings.
- Reconcile current main against tests/test_mission_control.py and all UI scripts.
- Do not reuse the historical 198 count as current.

### W2-B — control-to-contract crosswalk
- Start with JARVIS, runtime lifecycle, Whetzy, finance/AQIL and governance controls.
- Trace each HTML ID/class → JS handler → method/path → handler branch → service → persistence/ledger → authorization → error state → test.
- Distinguish wired, API-only, intentionally disabled and missing.

### W3-A — mission vertical slice
- Trace Founder Direct Line message → structured MissionContract → plan bridge → Owner approval/digest → dispatcher → scheduler queue/lease → qualified AgentRuntime → artifact/evidence → independent review → outcome report.
- Identify exactly where free-text interpretation is expected and absent.
- Review PR #47's idempotency proposal without merging.

### W3-B — trust and dormant gates
- Review PR #49–#51 as a unified Whetzy boundary.
- Verify Owner/Agent authorization, POST namespace allowlists, DPAPI bootstrap, token provider, read grant, revocation/outbox and no-model-ingestion contract.
- Review model/provider opt-in, runtime principal qualification and deployment defaults.
- Keep all integrations disabled until FGT local setup and synthetic evidence.

## Safety/non-claims

- No product source, tests or runtime configuration in main was changed.
- No main mutation, PR merge/close, branch deletion, force-push or release occurred.
- No local Windows verifier, test suite, browser E2E, Mission Control server, worker, provider or deployment was run.
- No Whetzy repository contents, secrets, credentials or external services were accessed.
- PR #55 is a documentation-only Draft and must not be merged until FGT approves.
- Do not claim background execution between sessions. Resume by rereading this handoff, the PHOENIX plan, baseline JSON and findings report, then re-resolve main SHA before new source inspection.

**Next state:** W1-A + W2-A, with W3-A mission-chain review in parallel where dependencies permit.

## Adaptive continuation update — 2026-11-30 10:52 Europe/Athens

### Candidate branches updated after adversarial review

- PR #47 (`fix/wi-mission-proposal-idempotency-2026-11-30`) HEAD `28b511c8845f637f6000d3957e31417d5a810867`, 5 files, +471/-5, OPEN/DRAFT. Added exact dispatch replay verification for approval, mission projection, dispatch ledger event, exact queued task IDs/payloads, task.queued events and current task state. Added a dispatch-time revalidation of the original FGT/JARVIS coordination row, payload digest and source ledger event. Added regressions for missing queue evidence, current task state and source-row tampering after proposal.
- PR #58 (`feat/jarvis-owner-mission-workbench-2026-11-30`) HEAD `b0ffd632795f418564c671a7426574fbb2d66220`, 9 files, +860/-25, OPEN/DRAFT. Added exact task/queue/ledger verification and Founder source-row revalidation to saved-plan detail reads; added regressions for altered task digest and altered Founder source after dispatch. Corrected stale UI copy and local-verification documentation.
- PR #55 programme branch updated with W3 candidate review and W4 NÉMESIS D07/D08; campaign now contains 50 designed cases, still TEST DESIGN / NOT EXECUTED.

### New material findings and decisions

- Founder Direct Line provenance was verified when MissionContract was prepared but not re-read by the dispatcher at later FGT approval. Since the coordination row can be modified at the database layer, this was a real integrity-continuity gap. PR #47 now checks the row, recomputed digest and single matching source event inside the approval transaction.
- Dispatch replay previously could return a positive replay response without re-proving the approval record, dispatch event, exact task set and per-task task.queued evidence. PR #47 now fails closed if any are missing or inconsistent.
- Saved-plan recovery in PR #58 previously used queue row count as a proxy for task identity. It now checks exact IDs, plan-bound task fields, assignments, skill evidence and matching task ledger events.
- Merge sequencing, if eventually accepted: #47 first, then #58 after rebase/revalidation. PR #58 does not modify `mission_plan_dispatcher.py`; keep the dispatcher replay/provenance implementation canonical in #47.
- JARVIS remains a structured human-authored workbench, not natural-language intelligence. No model interpretation, clarification engine, automatic workers, task-result aggregation or parent mission closure has been added.

### CI evidence for updated candidates

- PR #47 latest head run `46385043528`; PR #58 latest head run `46385176942`.
- Both runs completed in about 1–2 seconds. Every job had `runner_id=0`, blank `runner_name`, and `steps=[]`; step endpoints were empty and all four job-log requests returned `BlobNotFound`.
- No verifier, tests or Docker build step ran. Root cause remains unobservable; no test assertion result or runner-pool diagnosis is inferred. No manual rerun was triggered.

### Current blockers

1. Owner-side exact-SHA local verification on a clean Windows checkout. PR #58 now documents the correct PR-ref fetch/detach procedure.
2. Browser E2E is not configured: no Playwright dependency, config or `tests/e2e` browser suite exists. The normal verifier can only report a core pass with `CORE_PASS_BROWSER_E2E_GAP`; `--require-browser-e2e` should fail closed until the harness exists.
3. Review all new test code and run it. Tests authored in #47/#58 are NOT EXECUTED and must not be counted as passes.
4. Complete runtime/worker crash-recovery, artifact review, parent mission finalization and final Founder delivery tests.

**No main changes, merges, provider activation, Whetzy connection, deployment or hosted workflow rerun occurred.**

### PR #47 exact-head correction — 2026-11-30 10:55 Europe/Athens
- Final PR #47 HEAD is now `3c1bc598823c2a365af0b60202bf561c2bf887f6` (an additional replay payload-to-compartment binding check was added after the earlier handoff snapshot).
- Latest auto-run `46385686523` also had both jobs with `runner_id=0`, blank runner names, empty steps and `BlobNotFound` logs. No tests or build steps ran; root cause remains unobservable.


### PR #47 fixture correction and latest CI — 2026-11-30 11:00 Europe/Athens
- Corrected the synthetic FGT source-tamper test to reuse the existing database Owner signing-key fingerprint when issuing a separate FGT Owner session; the previous fixture used a different key against the same singleton key-state row.
- Current PR #47 HEAD: `da7f95d751c0edfdda0da095db34380d1e111083`.
- Auto-run `46386318929` again had two jobs with `runner_id=0`, blank runner names, empty steps and `BlobNotFound` logs. No tests/build steps ran; root cause remains unobservable.


### PR #58 recovery binding and CI — 2026-11-30 11:02 Europe/Athens
- Saved-plan detail recovery now also checks that each task payload's compartment equals the canonical plan compartment.
- Current PR #58 HEAD: `dc656814f309dbc6f9f6c3fdf99cd4a950d5285f`.
- Auto-run `46386694534` had both jobs with `runner_id=0`, blank runner names, empty steps and `BlobNotFound` logs. No tests/build steps ran; root cause remains unobservable.


### PR #47 proposal replay fail-closed hardening — 2026-11-30 11:08 Europe/Athens
- Added explicit schema requirements for `task_queue`, `mission_approvals` and `ledger_events` before returning an exact inert proposal replay. Missing tables no longer count as proof that no side effects occurred.
- Proposal replay now rejects stale mission approval rows, `mission.plan.dispatched`, `task.*` lifecycle ledger events, and mission approval/status transition events even if the mission/plan status fields were reset to AWAITING_APPROVAL.
- Added four synthetic regressions: missing task_queue table, missing mission_approvals table, stale approval row, orphan `task.queued` event.
- Current PR #47 HEAD `d58c890d9dcdcefac8630c77be53143dd4bab09b`; latest auto-run `46387380801` again had runner_id=0, empty steps and BlobNotFound logs. No tests/build steps ran.


### PR #58 replay-state UI and latest CI — 2026-11-30 11:12 Europe/Athens
- Dispatch replay UI now displays the current mission status and per-task status counts returned by the verified server response; it no longer implies every task is still QUEUED after replay.
- Current PR #58 HEAD `c32514ddd135c106562609979aef793562e8efcf`; auto-run `46388051141` had both jobs with runner_id=0, empty steps and BlobNotFound logs. No tests/build steps ran.


### Local verification sequence published — 2026-11-30 11:16 Europe/Athens
- `docs/LOCAL_VERIFICATION.md` now gives the exact sequential local procedure for PR #47 then PR #58, with separate evidence reports (`pr47.json`, `pr58.json`), exact live-head comparisons and a mandatory re-verification if #47 is merged before #58.
- Current PR #58 HEAD `b4657c1d9f90433ff2862a8dd7b21568c7dd0bca`; auto-run `46388738946` again had runner_id=0, empty steps and BlobNotFound logs. No tests/build steps ran.
