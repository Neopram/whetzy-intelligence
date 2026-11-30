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
