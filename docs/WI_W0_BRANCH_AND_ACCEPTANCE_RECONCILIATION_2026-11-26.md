# WI W0 — Branch Graph & Acceptance Reconciliation
**Snapshot:** 2026-11-26  
**Repository:** `Neopram/whetzy-intelligence`  
**Scope:** read-only topology and acceptance reconciliation; no runtime source edits.

## Executive decision

The current PR graph is **not safe for automatic consolidation**. PR #23 is 22 commits behind the current PR #20 head and has diverged; PR #19 and #20 also diverge by two commits, with an overlapping master-transformation document and a conflicting W8/W9 ordering in the #19 wave registry. Preserve all branches and their histories. No rebase, retarget, merge, force-push or PR close is performed.

PR #20 is the current **canonical candidate** for the 12-wave / 18-capability acceptance model, not an accepted production baseline. Its acceptance file still points to an older main commit and must be refreshed only after W0 completes a reproducible repository snapshot.

## 1. Pinned PR snapshot

| PR | Branch | Head SHA | Base branch / SHA | State |
|---|---|---|---|---|
| #14 | `feature/master-continuation-execution-program` | `7fcddc1e44982c465640d137125a5c16dd96548f` | `feature/ten-leap-institutional-platform` / `36840f7c4444cb814cc1e42e609728094c32ce6c` | Open, Draft |
| #19 | `feature/wi-2.0-master-transformation` | `e5c8bfc98592e27dc6ebddb1e4d7e0bb7c77ccb6` | `main` / `bb51d49097b9f0c00734f32b4b05570a9b5349ec` | Open, Draft |
| #20 | `program/wi-2.0-master-transformation` | `916a6c7e887b3d1601d18f81725763cade89d07d` | `main` / `bb51d49097b9f0c00734f32b4b05570a9b5349ec` | Open, Draft |
| #23 | `audit/wi-code-reality-and-closure-plan` | `a11fbe70685864f17d7ed86eb29ed3ffb140bf23` | `program/wi-2.0-master-transformation` / `7977412a1ddf4e96fea48ff9f205f5a9598a6889` | Open, Draft |

These are immutable snapshot identifiers, not a claim that the branches cannot move afterward.

## 2. Compare results and integration consequences

### PR #23 against PR #20

The compare result is `diverged`: #23 is 127 commits ahead of its base and 22 commits behind the current #20 branch; 54 changed paths are reported on the #23 side. The #23 changed-file inventory contains documentation paths only. Its base SHA is an old #20 ancestor (`7977412...`), not current head `916a6c7...`.

**Decision:** keep #23 as the audit evidence branch. Do not merge it into #20 or retarget it. A future integration must use a controlled content transplant or a newly created reconciliation branch after file-by-file overlap, ancestry and stale-evidence review. No audit history is disposable.

### PR #19 against PR #20

The compare result is `diverged`; the #20 side is 108 commits ahead and #19 has two unique commits. #19 changes two files: `docs/WI_2_0_MASTER_TRANSFORMATION.md` and `config/wi_2_0_transformation_waves.json`. #20 changes nine files, including its own version of the master document, the 18-capability acceptance registry and the legacy-control crosswalk.

The wave registry in #19 reverses the order used in #20:
- #19: W8 Token ecosystem readiness; W9 Financial operations.
- #20: W8 Financial Operations; W9 Token readiness.

The current #20 acceptance record and the established master sequencing use W8 finance and W9 token readiness. Treat that as the canonical candidate ordering. Do not copy #19's wave registry unchanged. Reconcile all unique wording from #19's master document before treating the #20 document as final.

### PR #14 against PR #20

The branches are also `diverged`; the compare returned 108 commits on the #20 side and 2,165 commits on the #14 side, with the nine #20-specific files visible in that comparison. PR #14 is the implementation stack; PR #20 is the new programme/acceptance layer. They are not interchangeable histories and must not be joined by an automatic merge.

PRs #15/#16 and their descendants remain based on older #14 ancestors, as recorded in the deep audit. Their unique work and shared-file conflicts still require a separate stacked-branch map.

## 3. Canonical acceptance interpretation

### WI 2.0 programme registry — PR #20

File: `config/wi_2_0_transformation_acceptance.json`  
Blob: `66e3d5b51fbe5c620f0ac7b58ab0a7862413823e`

- 12 waves: W0–W11.
- 18 capabilities: CAP-01–CAP-18.
- `accepted_capabilities = 0`.
- W0–W10 are `IN_PROGRESS`; W11 is `BLOCKED`.
- CAP-07 is `NOT_STARTED`; CAP-14 is `BLOCKED`; the remaining capability records are `IN_PROGRESS`.
- This registry is a scope and acceptance contract, not evidence that the underlying capabilities are operational.

Its embedded baseline still says main commit `3390553a993cfed5b0e81482a9c477b0021bdc23`, dated 2026-11-24. PR #19/#20 metadata currently identifies main base `bb51d49097b9f0c00734f32b4b05570a9b5349ec`. Refresh the embedded baseline during W0 from a fresh default-branch fetch; do not infer that the old SHA is the current main.

### Legacy implementation controls — PR #14

File: `config/master_continuation_acceptance.json`  
Blob: `f381e980a57c8fa21f13fdc285e22c4fc179b608`

The checked-in file has 205 items: 3 `PASS`, 130 `IN_PROGRESS`, and 72 `NOT_STARTED`. These are **legacy control-level labels**, not the 18-capability acceptance totals. Even its three PASS entries require revalidation against exact current implementation and executed evidence before any promotion or inheritance.

### Legacy-to-capability crosswalk — PR #20

File: `config/legacy_control_to_capability_crosswalk.json`  
Blob: `d2cd8ee81800fb3874fb3c73867a68e2b9a1346a`

The file has 205 mapped records, 204 unique legacy IDs and one duplicate-ID collision. Every record has review state `PROPOSED_NOT_INDEPENDENTLY_ACCEPTED`; the summary is `ALL_PROPOSED`. The collision must remain explicit and traceable; do not silently deduplicate it. Primary-wave distribution is: W0 24, W1 25, W2 17, W3 20, W4 20, W5 14, W6 11, W7 7, W8 26, W9 10, W10 20, W11 11. These counts describe mapping, not completion.

**Rule:** never add 205 legacy controls to 18 capabilities as one denominator, and never convert legacy PASS labels into CAP acceptance.

## 4. Audit corrections carried forward

The #23 route inventory and deep report already supersede the earlier Batch 17 claim that the sensitive Mission Control GET routes were unauthenticated on the inspected PR #14 head. The current source has Owner-only GET guards for the reviewed paths, an authored 23-path anonymous/Agent/Owner test, a limited public-local `/api/health` projection, and required same-origin POST Origin validation. The test was not executed, Origin is not authentication, and the 198-route contract matrix remains open.

The PR #23 description still contains the historical broad unauthenticated-GET claim. It is not a current finding; its text must be explicitly marked superseded so that readers do not rely on the stale summary.

## 5. Reviews and verification evidence

At this snapshot PR #23 has zero submitted reviews and zero inline review threads. Earlier review queries for #14/#20 also returned none at the recorded audit point. No independent review is established by authorship or by this reconciliation note.

The prior combined-status endpoint returned 403; the workflow-run query exposed no run for the queried SHA under its PR-only / first-page behavior. That absence is not a PASS and does not prove that no run exists. **No tests were executed in this cycle.** Do not promote any status based on authored tests, static inspection or mergeable metadata.

## 6. W0 exit actions still open

1. Re-fetch main and every active PR head/base SHA immediately before integration.
2. Build the complete dependency graph including #8 and #10–#18; collect exclusive commits, overlapping files, migrations, tests, reviews and CI runs.
3. Semantically reconcile the two #19/#20 master documents and normalize the wave registry to W8 finance / W9 token readiness.
4. Refresh the #20 baseline metadata against a pinned main snapshot.
5. Produce a safe transplant order for the 54 documentation paths on #23 and verify that no audit evidence is lost or duplicated.
6. Obtain independent review and execute the zero-cost verification suite on a pinned, clean checkout; preserve raw logs and exit codes.
7. Only then present an integration/merge sequence for explicit Founder approval.

## 7. Cycle result and invariant

**Cycle 1 result:** branch topology and acceptance registries reconciled as a read-only evidence package. The canonical candidate interpretation is clearer, but W0 is **not closed** because branch consolidation, full dependency inventory, baseline refresh, CI diagnosis, executed verification and independent review remain open.

No source code, test, configuration, main-branch file or production setting was modified. No PR was merged, rebased, retargeted or closed. No external service, provider, payment, wallet, exchange, trading or token capability was activated.


---

## Addendum — W0 live revalidation (2026-11-26, exact-SHA refresh)

**Purpose:** correct the earlier snapshot with fresh GitHub metadata and compare each PR against its actual base. This addendum supersedes any earlier PR14/main comparison that was presented as a comparison against PR14's actual base.

### A. Fresh PR snapshot

| PR | State | Base branch / SHA | Head branch / SHA | GitHub mergeable |
|---|---|---|---|---|
| #14 | Open, Draft | `feature/ten-leap-institutional-platform` / `36840f7c4444cb814cc1e42e609728094c32ce6c` | `feature/master-continuation-execution-program` / `5b8907227e884697a60d864754e4d059f3043b33` | true |
| #20 | Open, Draft | `main` / `bb51d49097b9f0c00734f32b4b05570a9b5349ec` | `program/wi-2.0-master-transformation` / `916a6c7e887b3d1601d18f81725763cade89d07d` | true |
| #23 | Open, Draft | `program/wi-2.0-master-transformation` / `7977412a1ddf4e96fea48ff9f205f5a9598a6889` | `audit/wi-code-reality-and-closure-plan` / `8b68dfaea96da5a602e6afce30df371a6f90bc0f` | true |

GitHub's `mergeable=true` is a point-in-time conflict estimate only. It is not approval, independent review, test evidence, or permission to merge.

### B. Correct base-relative comparisons

- **PR #14 vs its actual base:** `ahead`, 2,019 commits ahead, 0 behind, 298 changed files. Its earlier comparison against `main` was not the PR's base-relative comparison and must not be used to describe PR #14 mergeability.
- **PR #20 vs current main:** `diverged`, 108 commits ahead and 4 behind; merge base `3390553a993cfed5b0e81482a9c477b0021bdc23`; 9 changed files. Despite GitHub's mergeable flag, four main commits are not ancestors of the PR #20 head. Do not update baseline metadata or integrate until their effect is reconciled.
- **PR #23 vs its declared base:** its base is the old PR #20 ancestor `7977412a...`; current PR #20 head is 22 commits beyond that base. PR #23 is 153 commits ahead and 22 behind current PR #20, with 66 changed paths. Its changed-file inventory is documentation-only.
- **PR #23 vs PR #20 changed-path inventory:** no identical changed file paths across the current 66 #23 files and 9 #20 files. This reduces direct path-conflict risk but does not prove semantic compatibility or safe transplant.
- **PR #14 vs PR #20 changed-path inventory:** exactly three shared paths: `README.md`, `docs/LOCAL_VERIFICATION.md`, `scripts/verify_local.py`. The two branches' verifier file has the same blob SHA `2f660778f3a6459b295f03021b069eedcaa41225`; local verification guide has the same blob SHA `1a5d8e00aa52af3c65dc23fa2b6637a6691e6827`. README still requires content-level review.
- **PR #14 vs PR #23 changed-path inventory:** no identical paths in the current inventories.

### C. The four commits between the acceptance baseline and current main

The PR #20 acceptance file is `config/wi_2_0_transformation_acceptance.json`, blob `66e3d5b51fbe5c620f0ac7b58ab0a7862413823e`. It still declares baseline `3390553a...`, while current main is `bb51d490...`.

The exact four commits after that baseline are:

1. `aca402b7a1b42683798ab01ed8e6e1ee4e6f884a` — adds `config/master_continuation_acceptance.json`, a 1,781-line legacy control registry with unique governance control identifiers.
2. `158392d877036a9401217293d45e7771bb6b8156` — adds `docs/MASTER_CONTINUATION_EXECUTION_PROGRAM.md` (475 lines), correcting and documenting the legacy governance acceptance programme.
3. `97963554a8d3d9e6429fa47951acd15d2346efd6` — adds `src/wi/institutional_governance.py` (480 lines), an authenticated governance engine using trusted Owner/runtime session authorities, SQLite and EventLedger.
4. `bb51d49097b9f0c00734f32b4b05570a9b5349ec` — adds `docs/WI_INSTITUTIONAL_GOVERNANCE_INTEGRATION.md` (154 lines), documenting the first authenticated engine integration and explicitly stating end-to-end operation is NOT VERIFIED and tests are NOT EXECUTED.

These four commits are a meaningful governance implementation increment, not a harmless timestamp change. The old baseline remains a valid historical reference but is stale as a pointer to current main. Do not silently rewrite the historical audit baseline. Refresh the acceptance file only after the current-main snapshot and governance delta are formally recorded.

### D. Acceptance and execution contract

- PR #20 acceptance remains 12 waves W0–W11 and 18 capabilities CAP-01–CAP-18, with 0 accepted.
- W0–W10 remain IN_PROGRESS; W11 remains BLOCKED.
- Legacy control crosswalk is 205 records, 204 unique legacy IDs, one collision; records remain proposed and are not CAP acceptance.
- `pyproject.toml` declares Python `>=3.11`; the verification runner and CI standardize on Python 3.12, while CI uses Node.js 20. This is not yet evidence that Python 3.11 is incompatible. Use Python 3.12 + Node 20 as the reproducible canonical validation environment without changing the package's minimum Python version absent test evidence.
- `scripts/verify_local.py` and `docs/LOCAL_VERIFICATION.md` are identical by blob SHA across PR #14 and PR #20. The runner compiles Python, parses versioned JSON, checks `ui/app.js` syntax and runs the standard-library unittest suite. No local execution was performed in this revalidation.
- Historical CI failure remains `FAILURE — CAUSE NOT CONFIRMED`: no visible job steps and no recoverable logs. It is not a proven code-test failure.

### E. Updated 13-point outcome

| # | Check | Result |
|---:|---|---|
| 1 | Refresh PR #14 base/head | VERIFIED |
| 2 | Refresh PR #20 base/head | VERIFIED |
| 3 | Refresh PR #23 base/head | VERIFIED |
| 4 | Retrieve acceptance file and blob SHA | VERIFIED |
| 5 | Identify exact four-commit baseline delta | VERIFIED; baseline refresh still pending |
| 6 | Compare PR #14 against actual base | VERIFIED |
| 7 | Compare PR #20 against current main | VERIFIED; diverged by four main commits |
| 8 | Compare PR #23 against current PR #20 | VERIFIED; 22 commits behind |
| 9 | Reconcile changed-path overlaps | VERIFIED; 3 shared #14/#20 paths; none #23/#20 or #14/#23 |
| 10 | Inspect recovery/W1 commit chain metadata | VERIFIED at commit/tree metadata level; content/test proof remains incomplete |
| 11 | Reconcile verifier/runtime versions | VERIFIED as a contract distinction; no dependency minimum changed |
| 12 | Establish exact-SHA local verification procedure | DOCUMENTED; NOT EXECUTED |
| 13 | Update this evidence record | RECORDED on the audit branch by this commit |

### F. Decision

W0 remains **IN_PROGRESS — NOT ACCEPTED**. The branch graph and the exact baseline delta are now materially better reconciled, but the following are still exit blockers:

1. Complete dependency/stacked-PR inventory beyond #14/#20/#23, including #8 and #10–#18.
2. Full content-level semantic reconciliation of the three shared #14/#20 paths and any downstream dependencies.
3. Reproducible clean-checkout execution on pinned SHAs, with raw output and exit codes.
4. Independent review of the audit and recovery evidence.
5. Controlled decision on whether and how to transplant #23 documentation into a reconciled branch; no rebase, merge, retarget, force-push or close was performed.

**No tests were executed. No CI workflow was triggered. No main-branch file, runtime source, production setting, provider, wallet, payment, token, or external service was modified or activated.**
