# PHOENIX — W1 document authority and supersession ledger

**Date:** 2026-11-30 (Europe/Athens)  
**Repository baseline:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`  
**Programme branch:** `program/phoenix-adaptive-audit-2026-11-30`  
**Status:** partial W1 register; source/PR cross-check completed for the high-impact documents below. This is not a claim that all 347 Markdown files have been read or reconciled.  
**Execution:** remote GitHub source and PR metadata only; no tests, runtime, browser E2E or local checkout.

## 1. Authority rules

1. Live `main` source at the pinned SHA determines what is currently present in the default branch.
2. An open PR is a proposal, not current implementation. Its contents may be used as evidence of a proposed correction, never as evidence that `main` already contains it.
3. A later report supersedes an earlier report only for the explicitly overlapping scope and only when its source SHA and evidence are stated. It does not erase the historical record.
4. A document index is navigation, not an authority override.
5. Tests described in a report remain AUTHORED / NOT EXECUTED unless an exact-SHA result is attached and inspectable.
6. Repository inventory, source wiring, acceptance, test execution, operation and resilience remain separate dimensions.
7. Unknown or inaccessible evidence stays UNKNOWN / UNVERIFIED. Do not infer completion from file presence, PR title, line count or workflow conclusion alone.

## 2. Current baseline facts

- Live default branch: `main`, exact SHA `d9b7c076606086d26bfb819629fb058b9ece387a`.
- Recursive tree baseline recorded by PHOENIX: 810 entries / 785 blobs; inventory includes 334 Python files, 174 Python test files, 5 JS/TS/TSX files, 79 JSON and 347 Markdown.
- PRs #47–#55 are OPEN / DRAFT at the time of this register; none is part of `main`.
- The current `Horas/trabajo.md` blob is `b44c25b7b15416b50fab204db3c3c8c1411f2699`; its opening snapshot still points to an earlier base SHA. Its 40-row percentage table is historical, not a reproducible current completion metric.
- The current machine snapshot `config/wi_current_main_snapshot_2026-11-30.json` blob `006827daa2f169e1de2a0243a1d664a95f27edf1` still declares `exact_head=fb911f8...`, despite the live branch being `d9b7c076...`.
- The exact-current-main corrections are proposed in PR #48 and PR #52, but neither is merged.

## 3. Report-to-source disposition register

| Artifact / scope | Source anchor or date | Current disposition | Superseding evidence / dependency | Remaining action |
|---|---|---|---|---|
| `Horas/trabajo.md` — historical 40-domain scorecard | Current main blob above; section 4 contains 40 estimated percentages | **HISTORICAL_ONLY**. Do not average or present as current WI completion. The percentages lack per-row denominators and a reproducible rubric. | PR #52 adds `WI_HORAS_SCORECARD_ADVERSARIAL_REBASE_2026-11-30.md` and a machine snapshot pinned to d9b7c076. PR #52 is OPEN / DRAFT. | Preserve original table; integrate only after combined PR #48/#52 conflict review. Never silently rewrite history. |
| `Horas/trabajo.md` — opening baseline / current status | Main blob b44c25...; opening cut says 2026-11-29 and older SHA | **STALE_ON_MAIN** for current-head status. | PR #48 and PR #52 both append/reconcile this file; PR #48 refreshes baseline, PR #52 challenges scorecard. | Review combined diff and append ordering before any merge decision. |
| `config/wi_current_main_snapshot_2026-11-30.json` | Main blob 006827...; `exact_head=fb911f8...` | **STALE_ON_MAIN**. Current live main is d9b7c076... | PR #48 proposes a refreshed snapshot; the scorecard snapshot in PR #52 is a separate scope-specific evidence artifact. | Prefer one exact-main snapshot authority; do not leave competing snapshots with conflicting head claims. |
| `docs/WI_W0_LIVE_MAIN_RECONCILIATION_2026-11-30.md` | Main version and PR #48 branch copy inspected | **STALE_OPENING_SNAPSHOT_ON_MAIN**; PR #48 proposes the current-head correction. | PR #48 body claims exact-main reconciliation and static consistency checks; it is unmerged. | Compare complete PR #48 diff against PR #52 and current main; preserve historical addenda. |
| `docs/LOCAL_VERIFICATION.md` | PR #48 change description | **PROPOSED_CORRECTION_ONLY**. Workflow trigger guidance in main was reported stale by PR #48. | PR #48 changes workflow-trigger explanation and failure classification. | Confirm against checked-in workflow YAML and exact Actions metadata before acceptance. |
| `docs/WI_WHETZY_BOUNDARY_CONNECTOR_AUDIT_BATCH_08.md` | Historical audit; PR #48 describes its correction | **PARTIALLY_SUPERSEDED**. PR #44 merged grant approval/event evidence; PR #45 merged GitHub App provider/vault foundations. The App remains unconfigured. | PR #48 proposes correcting WHT-01/WHT-02 and WHT-03/WHT-04 dispositions. PR #51 proposes a later FGT Owner source-read route. | Reconcile source at d9b7c076 and PR #51 as a proposal; keep live connection status NOT_CONNECTED. |
| `docs/PHOENIX_W0_W2_INITIAL_FINDINGS_2026-11-30.md` | PR #55 programme branch, pinned to d9b7c076 | **CURRENT_PROGRAMME_BASELINE_ON_PR55_ONLY**. It is not in main. | Detailed route/lifecycle report below and W1 ledger here. | Keep additive; do not cite as main-merged policy. |
| `docs/PHOENIX_W2_ROUTE_AND_MISSION_LIFECYCLE_REVIEW_2026-11-30.md` | PR #55 programme branch, pinned to d9b7c076 | **CURRENT_SOURCE_REVIEW_ON_PR55_ONLY**; source findings are provisional, tests not executed. | PR #47, #49, #50 and #51 are separate Draft proposals. | Re-review if main advances; preserve explicit test and exploitability limitations. |
| `docs/PHOENIX_ADAPTIVE_AUDIT_AND_EVOLUTION_PROGRAM_2026-11-30.md` | PR #55 programme branch | **CURRENT_AUDIT_GOVERNANCE_PROPOSAL_ON_PR55_ONLY** | This ledger is its W1 continuation artifact. | Use as audit method only after FGT review; not a product acceptance registry. |
| Mission Control historical route inventories / 198-route matrix | Historical source SHA/branch; exact provenance varies by artifact | **STALE_FOR_CURRENT_ROUTE_COUNT**. PHOENIX reports a historical 198-route matrix and a current static string scan, but neither is a normalized route count. | PHOENIX W0/W2 findings; route source review. | Generate a source-aware extractor and validate against handler branches, UI consumers and tests before publishing counts. |
| Mission Control button/UI wiring inventories | Current main static scan described in PHOENIX handoff | **SOURCE_WIRING_ONLY**. 135 ID-bearing buttons have bindings; six navigation buttons use delegated/class listeners. | PHOENIX continuation handoff; UI/API behavioral crosswalk remains incomplete. | Trace every action through API, authorization, persistence, outcome/error UI and tests; no E2E claim. |
| JARVIS MissionContract schema and pure builder docs | Current main files listed in docs index; detailed source review in PHOENIX W2 report | **PARTIALLY_CURRENT_FOUNDATION**. Structured contract construction/validation exists; natural-language intent interpretation and shipped UI lifecycle are not demonstrated. | PHOENIX W2 review; PR #47 addresses proposal retry only. | Keep intent interpretation, human-readable plan, digest ratification and dispatch as separate acceptance gates. |
| MissionPlanDispatcher authorization/idempotency audits | Historical audit plus current main source; PR #47 proposes retry fix | **AUTHORIZATION_AUDIT_REMAINS_RELEVANT; IDEMPOTENCY_FIX_PROPOSED**. | PR #47 is OPEN / DRAFT and its tests are not executed. | Review exact replay, transaction/concurrency/partial-commit behavior at exact head. |
| GDI-00B audit family (KnowledgeStore, ResearchIntelligence, graph/journal, Owner facades) | Multiple 2026-11-29 documents indexed in main | **SPECIALIZED_AUDITS_EXIST; GLOBAL_SUPERSESSION_NOT_YET_RECONCILED**. Some later PRs add narrow follow-ups; no single report supersedes the whole family. | Docs index links and PHOENIX inventory; PR history must be mapped per control/path. | W1 follow-up: build per-document source SHA/path/symbol map and reconcile each security claim against current callers. |
| WI-AOS / WI 3.0 / WI OS roadmaps and ADRs | 2026-11-29 documents indexed in main | **ARCHITECTURE_AND_ROADMAP_AUTHORITY; NOT_ACCEPTANCE_EVIDENCE**. Multiple overlapping planning views exist but must not be collapsed into a common denominator. | Docs index and PHOENIX programme rules; separate crosswalks retained. | Map every programme to canonical phase/control owners and identify duplicate registries without deleting them. |
| Technology scorecard and model capability matrix | 2026-11-29 JSON snapshots | **DATED EVIDENCE SNAPSHOTS**. Technology candidate scores are intentionally null/insufficient evidence; capability states are not test or operational proof. | PRs #53/#54 add benchmark and threat-doctrine proposals, both Draft. | Do not promote candidates or model routes until identity, license, privacy, quota, benchmark and cost gates are verified. |
| Deployment, provider, finance and Whetzy operational runbooks | Current docs and config declarations | **DESIGN/CONFIGURATION EVIDENCE ONLY**. Runtime is dormant; providers, finance, deployment and Whetzy connector are not proven live. | PHOENIX W0 baseline; config states; no local host evidence. | Require Owner-host exact-SHA verification and explicit approval for activation. |

## 4. PR dependency and conflict map

### PR #48 and PR #52 — shared documentation surface
Both change `Horas/trabajo.md` and `docs/INDEX.md`. PR #48 refreshes the exact-main/W0/verification snapshot; PR #52 retires the unsupported aggregate scorecard as a current metric and adds a measurement snapshot. They must be reviewed as one documentation integration set. Do not merge either independently without comparing the combined resulting file order and all head/SHA claims.

### PR #49, #50 and #51 — one Whetzy HTTP trust boundary
- #49 is an audit/design proposal for the read-only source boundary and originally recommends a designated service principal.
- #50 proposes the default-deny POST namespace guard and exact generic-message route allowlist.
- #51 proposes a direct FGT Owner-invoked single-file read route and includes the same POST guard.
- #50 and #51 overlap in `mission_control.py`; do not merge both unchanged.
- #51 changes the trust model from #49's original service-principal recommendation. Record an explicit ADR before accepting the design.
- All remain Draft; source code in a PR is not current-main behavior.

### PR #47 — separate dispatcher idempotency boundary
#47 proposes exact replay of an already persisted inert mission proposal. It does not solve natural-language intent interpretation or provide the missing shipped UI flow. Review it independently, but test it against the JARVIS bridge and canonical dispatcher transaction boundaries.

### PR #53 and #54 — model governance proposals
These are research/security artifacts, not provider activation. Benchmark candidate identity, data terms, spend, privacy and threat controls remain unverified until evidence is collected. Do not connect a provider or route user data as part of this audit.

## 5. Contradictions and open authority questions

1. **Snapshot split:** main's machine snapshot still points at fb911f8 while live main is d9b7c076. PR #48 proposes a correction; the scorecard report in PR #52 independently records d9b7c076.
2. **Historical score vs current maturity:** the 40 percentages in Hours cannot support a global completion percentage. The 214-control registry and 18-capability registry are dated baselines and not exact-current acceptance.
3. **Whetzy trust model:** service-principal read and direct FGT Owner read are materially different authorization designs. No silent choice is valid.
4. **Route count:** historical normalized route counts and current raw string-literal counts are not comparable.
5. **UI coverage:** event binding is not end-to-end behavior; a button can be wired but unusable, unauthorized, non-persistent or misleading.
6. **CI diagnosis:** recent failures with missing step/log data are UNOBSERVABLE; they are neither passing tests nor confirmed assertion failures nor a verified runner-allocation failure unless job metadata explicitly proves that.
7. **Operational state:** configuration declarations and runbooks do not prove local host execution, active providers, workers, agents or live Whetzy reads.
8. **Whetzy POST finding correction:** the first PHOENIX draft alleged unsupported Whetzy POST fallthrough. Full current-main control-flow tracing shows the positive Owner mutation allowlist returns 405 before the generic fallback; the vulnerability claim is withdrawn. Explicit namespace guards in PR #50/#51 are defense-in-depth, while #51's exact source-read exception is a proposed new route.

## 6. W1 status and next work

| Work item | Status |
|---|---|
| Verify exact live main SHA | COMPLETE — d9b7c076... |
| Reconcile Horas + machine snapshot + W0 correction PRs | PARTIAL — #48/#52 overlap identified; no merge |
| Reconcile Whetzy boundary audits with #44/#45 and #49–#51 | PARTIAL — trust-model decision remains open |
| Inventory high-impact PHOENIX/JARVIS/GDI/AOS/technology/deployment reports | PARTIAL — this register is deliberately scoped, not all 347 Markdown files |
| Map every audit document to exact source SHA/path/symbol and superseding commit | NOT COMPLETE |
| Resolve competing authority claims without erasing history | IN PROGRESS |
| Independent human review / FGT decisions | NOT STARTED |

### Next bounded batch

1. Fetch every audit/report artifact linked by `docs/INDEX.md` in the high-risk domains and record its source SHA, inspected symbols, claim, status and superseding evidence.
2. Reconcile the complete #48 + #52 combined documentation diff; recommend a safe merge sequence but do not merge.
3. Inspect current source and all changed files in #47 and #49–#51; produce one acceptance matrix for the overlapping boundaries.
4. Start W2 with a route inventory extractor that distinguishes exact routes, prefixes, method guards, fallback branches and dynamic path segments. Validate its output manually before publishing counts.
5. Keep all test/runtime/activation claims unpromoted until exact-SHA evidence is available.

**No files in main were changed. No PR was merged or closed. No test, runtime, provider, connector, Whetzy repository, deployment, financial or external action was started.**
