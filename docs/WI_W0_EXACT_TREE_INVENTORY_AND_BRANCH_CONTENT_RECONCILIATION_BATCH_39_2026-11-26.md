# WI W0 — Exact Git Tree Inventory & Branch Content Reconciliation — Batch 39

**Observed:** 2026-11-26  
**Repository default branch:** `main`  
**Mode:** read-only Git tree inspection at immutable commit SHAs. Counts are based on recursive Git tree responses with `truncated=false`; no source/test/config files were modified.

## 1. Exact tree snapshots

The repository metadata confirms the default branch is `main`. Its live branch ref resolves to:

`bb51d49097b9f0c00734f32b4b05570a9b5349ec`

The following trees were fetched recursively at exact commits:

| Snapshot | Commit SHA | Tree entries | Files | `src/**/*.py` | `tests/**/*.py` | `docs/**/*.md` | JSON files | `ui/` files |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| main | `bb51d49097b9` | 223 | 201 | 32 | 32 | 67 | 37 | 6 |
| PR #14 implementation | `5b8907227e88` | 513 | 490 | 135 | 142 | 126 | 51 | 7 |
| PR #20 programme | `916a6c7e887b` | 228 | 205 | 31 | 33 | 69 | 38 | 6 |
| PR #23 audit | `91358184c448` | 294 | 271 | 31 | 33 | 136 | 37 | 6 |

All four recursive tree responses reported `truncated=false`.

**Important count correction:** the current PR #14 tree still has exactly 135 source Python files and 142 Python test files. The prior 125 Markdown count is now superseded: current PR #14 contains 126 Markdown files under `docs/`. The prior 1,015 declared test-method count was not recalculated here and remains an older static count, not execution evidence.

## 2. Branch content comparison

| Comparison | Shared paths | Only first snapshot | Only second snapshot |
|---|---:|---:|---:|
| main ↔ PR #14 | 201 | 0 main-only | 289 #14-only |
| main ↔ PR #20 | 197 | 4 main-only | 8 #20-only |
| PR #14 ↔ PR #20 | 199 | 291 #14-only | 6 #20-only |
| PR #20 ↔ PR #23 | 203 | 2 #20-only | 68 #23-only |

These are path-set comparisons, not semantic or content-equivalence checks. Branch ancestry is separately recorded in Batch 36.

### 2.1 PR #14 is the implementation-rich branch

At its current head, #14 contains 135 source Python files, 142 test files, 126 documentation files and 51 JSON files. It contains every path in the current main tree plus 289 additional paths.

This confirms that the earlier 135-source / 142-test inventory counts remain valid at the current #14 head. It does not prove that the 142 test files execute or pass.

### 2.2 PR #20 is the programme/acceptance branch, not a replacement implementation tree

At its current head, #20 contains 31 source Python files and 33 test files, versus 135 source Python files and 142 test files on #14. Its tree is close in size to main and primarily adds the programme, acceptance and documentation artifacts.

The current main tree contains four paths absent from the #20 tree:
- `config/master_continuation_acceptance.json`
- `docs/MASTER_CONTINUATION_EXECUTION_PROGRAM.md`
- `docs/WI_INSTITUTIONAL_GOVERNANCE_INTEGRATION.md`
- `src/wi/institutional_governance.py`

The #20 tree adds eight paths not present in current main:
- `config/legacy_control_to_capability_crosswalk.json`
- `config/wi_2_0_transformation_acceptance.json`
- `docs/FOUNDER_OWNED_AUTONOMOUS_WEALTH_ENGINE.md`
- `docs/LOCAL_VERIFICATION.md`
- `docs/WI_2_0_MASTER_TRANSFORMATION.md`
- `docs/WI_AI_BEHAVIORAL_SCIENCE_INSTITUTE_ADAPTATION.md`
- `scripts/verify_local.py`
- `tests/test_wi_2_0_transformation_acceptance.py`

The four main-only paths are consistent with the previously measured four-commit main-side divergence from merge base `3390553...`; they are not automatically deletions proposed by #20. The PR #20 branch must be reconciled with current main before any integration decision. Do not copy its tree wholesale over the implementation branch.

### 2.3 PR #23 is an audit-documentation layer on the #20 programme ancestor

At its current head, #23 contains the #20-scale source/test footprint (31 source files, 33 test files) plus a larger documentation collection (136 docs Markdown files). It is not the #14 implementation branch and does not contain #14's 135-module source tree.

Two paths present in current #20 are absent from the current #23 tree:
- `config/legacy_control_to_capability_crosswalk.json`
- `docs/WI_AI_BEHAVIORAL_SCIENCE_INSTITUTE_ADAPTATION.md`

This is consistent with #23 being based on an older #20 ancestor. The audit documents cite and inspect the crosswalk by blob/evidence, but the actual JSON file is not present in the #23 branch tree. Any future transplant must preserve both current #20 paths and must not treat #23 as a complete snapshot of current #20.

## 3. Corrected baseline facts

1. Current main is confirmed as `bb51d49097b9f0c00734f32b4b05570a9b5349ec`.
2. PR #20's acceptance JSON still embeds the older `3390553...` baseline. The mismatch is confirmed and remains unresolved in source.
3. Current #14 has 135 source Python files, 142 Python test files, 126 `docs/*.md` files and 51 JSON files.
4. Current #20 has a smaller, distinct programme tree; it is not the code-complete implementation baseline.
5. Current #23 is an audit branch based on an older #20 commit; it is not a full mirror of current #20 or #14.
6. Tree inventory proves file presence only. It does not prove API reachability, runtime activation, semantic correctness, test execution or production readiness.

## 4. W0 task updates

| Task | Result |
|---|---|
| 1 — branch/PR inventory | **PARTIAL**: active PR graph is updated; full branch/closed history still open |
| 2 — exact HEAD/base snapshots | **PARTIAL**: current main and #14/#20/#23 trees pinned; all active PRs remain listed in Batch 36 |
| 3 — documentation inventory | **PARTIAL**: exact current docs counts for main/#14/#20/#23 now known |
| 9 — code inventory baseline | **UPDATED**: 135 source Python files on current #14, not 135 fully semantically reviewed modules |
| 10 — test inventory baseline | **UPDATED**: 142 test files on current #14; declared methods/execution still open |
| 12 — branch dependency/content risk | **UPDATED**: #20's four main-only paths and #23's two missing current #20 paths recorded |

## 5. Safety and verification

- All tree reads were against exact commit SHAs; all responses were complete (`truncated=false`).
- No repository file, branch or PR was modified by the inspection.
- No tests or CI workflows were executed.
- No merge, rebase, retarget, force-push, main write or PR closure.
- No Whetzy repository access or changes; no external provider, wallet, bank or production connection.

**Result:** exact tree inventories and content-set differences are now evidenced. W0 remains IN_PROGRESS / NOT ACCEPTED.
