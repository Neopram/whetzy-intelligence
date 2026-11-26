# WI W0 — CAP Acceptance Criteria & Evidence Path Traceability — Batch 40

**Observed:** 2026-11-26  
**Canonical registry:** PR #20, `config/wi_2_0_transformation_acceptance.json`, blob `66e3d5b51fbe5c620f0ac7b58ab0a7862413823e`  
**Implementation baseline:** PR #14 HEAD `5b8907227e884697a60d864754e4d059f3043b33`  
**Audit branch:** `audit/wi-code-reality-and-closure-plan`  
**Mode:** static registry parsing and file-path presence checks across exact Git trees. No acceptance status or source code changed.

## 1. Registry scale

The canonical acceptance JSON contains:
- 18 capability records;
- 230 individual acceptance criteria;
- 169 evidence-reference entries;
- 108 capability-to-file-path reference pairs;
- 55 unique explicit file paths across the registry.

Acceptance criteria by CAP:

| CAP | Criteria | Evidence entries | Explicit unique paths |
|---|---:|---:|---:|
| CAP-01 | 31 | 55 | 19 |
| CAP-02 | 20 | 23 | 13 |
| CAP-03 | 7 | 5 | 4 |
| CAP-04 | 10 | 5 | 4 |
| CAP-05 | 5 | 4 | 3 |
| CAP-06 | 3 | 1 | 0 |
| CAP-07 | 3 | 0 | 0 |
| CAP-08 | 3 | 1 | 0 |
| CAP-09 | 4 | 2 | 0 |
| CAP-10 | 3 | 2 | 0 |
| CAP-11 | 3 | 1 | 0 |
| CAP-12 | 3 | 4 | 3 |
| CAP-13 | 23 | 24 | 4 |
| CAP-14 | 10 | 11 | 6 |
| CAP-15 | 8 | 10 | 9 |
| CAP-16 | 34 | 10 | 4 |
| CAP-17 | 22 | 6 | 7 |
| CAP-18 | 38 | 5 | 4 |
| **Total** | **230** | **169** | **80 CAP/path pairs; 55 unique paths** |

The 80 CAP/path pairs include repeated file references across multiple CAPs. They are not 80 unique files.

## 2. File presence against pinned branch trees

The 55 unique explicit paths were checked against recursive Git trees at:
- main `bb51d49097b9f0c00734f32b4b05570a9b5349ec`;
- PR #14 `5b8907227e884697a60d864754e4d059f3043b33`;
- PR #16 `b2fd694a14425bb6a5825137161377cd956b5397`;
- PR #17 `59bcfec53f61f48c4d803015666955e6a06c44dd`;
- PR #18 `4c37ae8137927c4e051acc1f5615d59e723d46b7`;
- PR #20 `916a6c7e887b3d1601d18f81725763cade89d07d`;
- PR #23 `91358184c44884a2444c389d3859f59723ee35cd`.

All 55 unique path strings are present in at least one of these seven snapshots. Branch presence counts (a path may exist in multiple snapshots):

| Snapshot | Of 55 unique paths present |
|---|---:|
| main | 18 |
| PR #14 | 47 |
| PR #16 | 24 |
| PR #17 | 24 |
| PR #18 | 24 |
| PR #20 | 24 |
| PR #23 | 25 |

This is only path existence. It does not prove that the path is the version intended by a particular evidence statement, that the referenced commit contains the described change, or that the file's behavior satisfies an acceptance criterion.

### CAPs with no explicit file-level evidence

The following registry entries rely only on PR-level prose or have no evidence:

- **CAP-06:** 1 narrative evidence entry; no source, test or documentation path.
- **CAP-07:** 0 evidence entries and no file paths; status NOT_STARTED.
- **CAP-08:** 1 narrative PR #16 entry; no file paths.
- **CAP-09:** 2 narrative PR #17/#18 entries; no file paths.
- **CAP-10:** 2 narrative PR #14/#16 entries; no file paths.
- **CAP-11:** 1 narrative PR #16 entry; no file paths.

This does not prove that no code exists for these domains. It means the canonical acceptance registry does not currently point to exact file-level evidence for them. The next audit must resolve the PR references into exact source, test, configuration and documentation paths.

## 3. CAP evidence-path observations

- CAP-01 and CAP-02 have detailed source/test/UI path references, but their acceptance lists still contain many criteria that require method-level, route-level and execution evidence.
- CAP-03 and CAP-04 refer to a mixture of main-era paths and newer audit documentation; those documents must be aligned with the implementation branch and exact source SHA.
- CAP-12's three explicit paths are present in main and the later trees.
- CAP-13 includes security and route-audit documents; route authorization, session downgrade, transactionality and compartment behavior still require criterion-to-method/test mapping.
- CAP-14 references the local verification guide and script, plus audit reports; no successful test execution is implied by their presence.
- CAP-15 references both #14 implementation foundations and #16/#20 programme documents. `docs/FOUNDER_WEALTH_AGENT_ECONOMY.md` exists on #16, not on the main/#14/#20/#23 snapshots inspected. The registry's cross-branch evidence needs explicit commit/path provenance.
- CAP-16 and CAP-18 are broad cross-cutting domains with 34 and 38 criteria respectively. Their acceptance cannot be inferred from a single master document or from the presence of the audit reports.
- CAP-17 includes several commercial source/test/document paths on #14, but its 22 criteria require end-to-end lifecycle evidence and external-provider gates remain disabled.

## 4. Required traceability model

The existing registry's evidence list is not yet a complete traceability matrix. For each of the 230 acceptance criteria, the next audit needs a separate row containing:

1. CAP ID and criterion ID (stable identifier to be assigned without changing existing CAP IDs);
2. exact criterion text and version/blob of the acceptance JSON;
3. source repository branch and immutable SHA;
4. source file, symbol/method and relevant line range;
5. caller path(s), including runtime/API/UI/background job reachability;
6. configuration/schema fields and migration dependencies;
7. test file, test method, fixture/mock dependencies and negative assertions;
8. actual execution command, environment, exit code and retained raw output;
9. runtime integration and security/compartment constraints;
10. disposition: IMPLEMENTED_UNVERIFIED, PARTIAL, MISSING, BLOCKED, TESTED or independently VERIFIED;
11. independent reviewer and exact evidence reference;
12. wave exit and CAP acceptance effect.

A file-level match is only a starting point. A method, route or test must be reviewed semantically and executed where required.

## 5. W0 task updates

| Task | Result |
|---|---|
| 7 — review 18 CAPs | **PARTIAL**: 230 criteria counted and grouped; semantic criterion review remains |
| 9 — map code to requirements | **PARTIAL**: 55 unique explicit paths checked across seven branch snapshots; 6 CAPs lack file-level evidence |
| 10 — map tests to requirements | **PENDING**: exact test-method mapping and execution not done |
| 11 — record gaps | **UPDATED**: pathless CAP evidence is now a named documentation gap |
| 13 — revalidate docs | Pending final fetch of this report and audit index |

## 6. Safety and non-claims

- No acceptance criteria were edited, renumbered, marked complete or accepted.
- No source/test/config code changed.
- No tests or CI workflows were executed.
- No merge, rebase, retarget, force-push, main write or PR closure.
- No Whetzy repository access or external integration.
- Registry evidence remains branch-distributed; no single branch contains all referenced paths.

**Result:** the CAP registry is quantified and its file-level evidence gaps are exposed. W0 remains IN_PROGRESS / NOT ACCEPTED.
