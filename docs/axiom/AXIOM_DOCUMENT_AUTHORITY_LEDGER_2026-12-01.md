# AXIOM — Document Authority and Supersession Ledger (initial pass)

**Date:** 2026-12-01  
**Source baseline:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`  
**Corpus manifest:** [AXIOM_DOCUMENT_CORPUS_2026-12-01.json](AXIOM_DOCUMENT_CORPUS_2026-12-01.json)  
**Status:** FIRST PASS — NOT A COMPLETE DOCUMENT-BY-DOCUMENT REVIEW

## 1. Purpose

This ledger distinguishes current facts, live operating guidance, approved scope, target architecture, implementation proposals and historical snapshots. It prevents a plan, draft PR, old handoff or aspirational architecture from being treated as proof of the current runtime.

The pinned source tree contains **347 Markdown files**. The complete path/blob-SHA list is captured in the corpus manifest. Only the documents listed below have had substantive content inspected in this pass; all other manifest entries remain PENDING.

## 2. AXIOM authority model

For each claim, apply authority by question rather than by document prestige:

1. **Founder approval / explicit decision:** determines intent, permitted scope and irreversible authorization. It does not prove software behavior.
2. **Exact current source and reproducible artifacts:** strongest evidence for what is present in the pinned repository. Runtime behavior still needs execution evidence.
3. **Exact-SHA test and runtime evidence:** determines what has actually executed and passed. The result applies only to the exact SHA/environment/run recorded.
4. **Current operational reconciliation:** interprets source, branches, CI and blockers. It must identify a baseline SHA; stale snapshots are historical until refreshed.
5. **Canonical roadmap / approved requirements:** establishes intended capabilities and sequencing; it does not prove implementation.
6. **Architecture and domain specifications:** establish target contracts, assumptions and proposed boundaries.
7. **Draft PRs, feature branches, handoffs and historical reports:** candidate evidence only. They are not merged/current merely because they exist or have extensive documentation.
8. **Indexes and catalogues:** navigation aids. An index does not override the underlying source or evidence.

A document may be authoritative for one question and non-authoritative for another. Every usage must state the claim it supports.

## 3. Substantive first-pass register

| Document | Pinned blob SHA | Role / stated status | AXIOM ruling |
|---|---|---|---|
| [README.md](https://github.com/Neopram/whetzy-intelligence/blob/main/README.md) | `4717255f4706d1f5b76eaaaac050a525d246e89a` | High-level product status: executable core and governed runtime in development, not production-verified; host PREPARED_NOT_STARTED; workers/providers dormant; exact-SHA, browser E2E and operational proof remain open. | **Current summary authority** for broad project status, but every technical claim must be traced to source and current evidence. |
| [docs/INDEX.md](https://github.com/Neopram/whetzy-intelligence/blob/main/docs/INDEX.md) | `4f9b1a6b6b83daa43d58889980c81cb2fa58c898` | Explicitly says it is a navigation aid, not an authority override; separates live operational guidance, architecture, domain specs and history. Lists W0 reconciliation as current snapshot. | **Index only.** Follow links to source documents and verify their baselines. Its "current operational authority" label does not make an older handoff current. |
| [WI W0 live-main reconciliation](https://github.com/Neopram/whetzy-intelligence/blob/main/docs/WI_W0_LIVE_MAIN_RECONCILIATION_2026-11-30.md) | `f00c3e58efdfc23c8d1a18a8eda7bb2a8ee5e63e` | Snapshot date 2026-11-30; records main at `fb911f835606c5fb243af73c59e73a2acfe83dab`; latest text reports no successful exact-HEAD tests and preserves historical denominators. | **Latest reconciliation candidate, but exact-SHA label needs refresh.** Current main is one commit ahead at `d9b7c076...`. The one-commit comparison reports five changed paths in Hours, snapshot JSON and documentation/setup records, with no application source path in the diff. This is a documentation/config-snapshot delta, not evidence that the source code suddenly changed. |
| [WI Roadmap](https://github.com/Neopram/whetzy-intelligence/blob/main/docs/ROADMAP.md) | `f3d532e3247a31906e088f6f81874287da2655ef` | Calls itself the canonical institutional roadmap; contains phases 00–20 and additive overlays. Its continuation sections still quote older PR #25 snapshots. | **Scope and sequencing authority**, not live branch/CI authority. Keep all taxonomies separate; do not aggregate their denominators. Refresh implementation status from current source. |
| [WI 2.0 Master Transformation](https://github.com/Neopram/whetzy-intelligence/blob/main/docs/WI_2_0_MASTER_TRANSFORMATION.md) | `942c8f2228af689b362097f010c8a0c5e62617f2` | Wave 0 audit/consolidation; historical baseline 2026-11-24, old main SHA and PR #20 acceptance candidate. | **Historical programme specification.** Reuse requirements only after reconciling against the newer roadmap and current code. Do not treat PR #20 registries or old SHA as current. |
| [WI 3.0 Master Activation and Evolution](https://github.com/Neopram/whetzy-intelligence/blob/main/docs/WI_3_0_MASTER_ACTIVATION_AND_EVOLUTION_PLAN_2026-11-29.md) | `79409346e6da306c4fdde6cfca7345a29f957c57` | Programme describes integration/evolution of existing services; its header names PR #25 as canonical line and explicitly does not activate runtime, providers, external channels, VMs, workers or deployment. | **Target programme and architecture sequencing.** Reconcile each work package with current code; PR #25 is not presumed current. |
| [WI OS Engineering Constitution](https://github.com/Neopram/whetzy-intelligence/blob/main/docs/WI_OS_MASTER_ARCHITECTURE_AND_ENGINEERING_CONSTITUTION_1_0_2026-11-29.md) | `08926476f0d67cee6c81c4e92b11bdf480398b96` | Target constitution, eight planes and 40 capability families; explicitly not a claim that the complete OS is implemented, verified or deployed. | **Target architecture authority**, not implementation evidence. Map the 40 families onto existing owners and code rather than creating 40 new projects. |
| [WI-AOS reconciliation](https://github.com/Neopram/whetzy-intelligence/blob/main/docs/WI_AGENT_OPERATING_SYSTEM_MASTER_RECONCILIATION_2026-11-29.md) | `5818511d51567a32dacd85e392bc9c1480c51e65` | Source reconciliation references PR #25 and an earlier inspected evolution branch/head; differentiates current foundations from proposed 16 capabilities. | **Candidate source analysis with an older baseline.** Re-run its call paths against `d9b7c076...` before accepting a current fact. |
| [WI Collective Intelligence Fabric](https://github.com/Neopram/whetzy-intelligence/blob/main/docs/WI_COLLECTIVE_INTELLIGENCE_FABRIC_2026-11-29.md) | `992b3a1c6bbefea69847908ea48bcc1cdd4d8c92` | States architecture proposal; one evidence-envelope contract is implemented, but CIF is not RuntimeHost-integrated or activated. Requires reuse of canonical WI identity, scheduler, budget, memory, EventLedger and approval authorities. | **Proposal with a bounded implemented component.** Do not instantiate competing identity, permission, task, budget or audit systems. |
| [WI Autonomous Business Intelligence Institution](https://github.com/Neopram/whetzy-intelligence/blob/main/docs/WI_AUTONOMOUS_BUSINESS_INTELLIGENCE_INSTITUTION.md) | `a16c1eba3dee6fd97a3524f58b840b2b387e3e6d` | Defines WI's mission and three permanent outcomes: Whetzy acceleration, revenue discovery, and institutional improvement. | **Institutional mission statement.** Use as a scope anchor, not proof of any division's operational readiness. |
| [WI Virtual Infrastructure Layer](https://github.com/Neopram/whetzy-intelligence/blob/main/docs/WI_VIRTUAL_INFRASTRUCTURE_LAYER_ARCHITECTURE_2026-11-29.md) | `b207df64cc3695929178d9c40ebc8a24ced156d0` | Design/contract only; no VM, cluster, cloud host or infrastructure API provisioned. It explicitly distinguishes process supervisors from a VM/cluster manager. | **Future design.** Current capability must not be overstated as a virtual infrastructure manager. |
| [Institutional Structure and Business Ventures & Revenue](https://github.com/Neopram/whetzy-intelligence/blob/main/docs/WI_INSTITUTIONAL_STRUCTURE_AND_BUSINESS_VENTURES_REVENUE.md) | `98da1a870dc9f8cddddb0b62c2490f068e9f4aba` | Approved target operating model for architecture planning; not legal-entity creation or operational activation. | **Approved planning model only.** Separate institutional, venture and portfolio-business authority. |
| [Founder-Owned Wealth & Revenue Engine](https://github.com/Neopram/whetzy-intelligence/blob/main/docs/FOUNDER_OWNED_AUTONOMOUS_WEALTH_ENGINE.md) | `d873835272d2f4246db82103141ff0d4294bbd80` | Program status IN_PROGRESS — integrated specification; not an operational revenue engine. | **Target specification.** Revenue, customer, payment and profit claims require independent ledger and external evidence. |
| [Expansion Portfolio](https://github.com/Neopram/whetzy-intelligence/blob/main/docs/EXPANSION_PORTFOLIO_AND_FUTURE_DIVISIONS.md) | `2493288ea97fc67c76f844cc11d2ee42541e8885` | Candidate divisions are described as incubators, not automatic commitments. | **Opportunity catalogue.** No staffing, budget, legal entity or runtime activation is implied. |
| [Current continuation handoff 2026-11-29](https://github.com/Neopram/whetzy-intelligence/blob/main/docs/WI_CURRENT_CONTINUATION_HANDOFF_2026-11-29.md) | `6c52eabf866d57046a4f5a1480d1edd7d0577099` | Very large chronological handoff; references PR #25, older main base `bb51d490...`, and candidate branches with many later updates. | **Historical/candidate execution record.** Useful for provenance and test intent; not a current-main snapshot. Reconcile individual claims to commits and source. |

## 4. Verified chronology and baseline discrepancy

The current default branch resolves to:

`main@d9b7c076606086d26bfb819629fb058b9ece387a`

The W0 reconciliation's last embedded source baseline is:

`fb911f835606c5fb243af73c59e73a2acfe83dab`

GitHub comparison confirms:

- current main is **one commit ahead** of the W0 embedded baseline;
- the one-commit delta changes five paths: `Horas/trabajo.md`, `config/wi_current_main_snapshot_2026-11-30.json`, the W0 reconciliation, and two Whetzy connector/setup records;
- the compare response lists no application source file in this delta.

Therefore the W0 report is a near-current source snapshot, but it does not carry the exact current commit identity. AXIOM records the distinction instead of silently treating the two SHAs as identical.

## 5. Initial contradictions and stale references

1. **Index versus handoff:** the index lists the 2026-11-29 continuation as the current operational handoff, but that handoff is tied to PR #25 and a much older base SHA. It is not authoritative for current main or the later PR #62 candidate.
2. **Roadmap versus operational snapshot:** the roadmap is canonical for scope, but embedded PR #25 status snapshots have become historical. The roadmap must not be used to claim current implementation or CI state.
3. **Programme proliferation:** WI 2.0, WI 3.0, WI-AOS, WI OS, WI-CIF, GDI, W0–W11 and phases 00–20 are distinct overlays/taxonomies. Their counters must not be added into one artificial completion percentage.
4. **Target versus delivered:** WI OS's 40 capability families, WI-AOS capabilities, CIF mechanisms and VIL are architecture/target catalogs. Each family needs its own source and evidence trace.
5. **Commercial ambition versus actual operation:** business-venture, wealth-engine and portfolio documents explicitly describe planning/specification/incubation states. They do not prove a legal entity, live revenue, customers, payments or trading.

## 6. Provisional authority decisions

Until the complete corpus review is finished:

- Use exact current main source and exact-SHA evidence for implementation claims.
- Use README only as a high-level status summary.
- Use INDEX only to navigate.
- Use the W0 reconciliation as the newest near-current operational snapshot, but refresh its SHA before using it as exact-main evidence.
- Use ROADMAP for institutional scope and sequencing, not live technical facts.
- Treat WI 2.0 / WI 3.0 / AOS / WI OS / CIF / VIL as different specification and programme layers, each requiring crosswalks into one current implementation.
- Treat PRs and old handoffs as candidate/history evidence; inspect each commit and path before deciding what survives.

These are provisional classifications for the inspected subset, not a declaration that all 347 Markdown documents have been reconciled.

## 7. Remaining work in this session

- Review remaining indexed documents and markdown files not covered in the first pass.
- Identify duplicate/overlapping requirements and supersession edges.
- Resolve source-of-truth conflicts for the 214-control registry, 18 capability domains, phases 00–20, W0–W11, WI 2.0 waves, AOS-0–11, WI 3.0 stages and WI OS programmes.
- Produce a normalized requirement register with stable IDs and links to authoritative sources.
- Mark all unreviewed manifest entries explicitly; no silent inference from filenames.

**Next technical step after documentary authority:** Session 003 will freeze the full file/hash inventory and begin source/module ownership mapping.

## 8. Index coverage and unindexed document families

A path-level comparison was performed between the full pinned Markdown tree and the Markdown links in `docs/INDEX.md`:

- Markdown files under `docs/`: **322**.
- Unique existing Markdown targets linked by the index: **131**.
- Index coverage by unique Markdown target: **40.7%**.
- Documents under `docs/` not linked by the index: **191**.
- All 131 unique Markdown targets resolved to existing paths; no broken Markdown target was found in this comparison.
- The index has 154 total link entries; this includes non-Markdown targets and repeated links.

The unlinked group includes:
- 65 paths whose filenames match a `BATCH_nn` pattern;
- 68 paths whose filenames match audit/reality/reconciliation/inventory terms;
- 10 implementation-scope closure / technical closure files;
- 14 security/authorization/boundary-related files;
- 37 agent/mission/runtime-related files;
- 21 finance/commercial/venture-related files.

These categories overlap and are based on filenames, not semantic classification. The index is explicitly a navigation aid, so the 191 unlinked files are not automatically defects. However, the unindexed population is large enough that an index-only review would miss a substantial amount of audit history and scope evidence.

## 9. Additional unindexed audit documents inspected

| Document | Pinned blob SHA | Baseline / status found | AXIOM disposition |
|---|---|---|---|
| `WI_CODEBASE_AND_DOCUMENTATION_REALITY_INVENTORY_2026-11-26.md` | `a0de5900893a6ebfaed8040ab11089e28883c5cc` | Read-only inventory on PR #14 / older branch lineage; explicitly says tree inventory is not semantic implementation proof and needs revalidation. | HISTORICAL_INVENTORY; retain as provenance, do not reuse old counts. |
| `WI_REALITY_GAP_AND_CONFLICT_REGISTER_2026-11-26.md` | `edc0f2d4151cb0f399b2bee141d96e310aa454a2` | Open register on older PR #14 / PR #20 state; requires exact branch/commit, tests and evidence before closure. | HISTORICAL_GAP_LEDGER; revalidate each surviving item at current source. |
| `WI_DOCUMENTATION_REALITY_DEEP_AUDIT_BATCH_02.md` | `fd6a35f4b4627d30d072e99912b42dc984aec2fe` | Explicitly states it did not semantically audit every document, did not accept W1–W10 operationally and did not execute tests. | HISTORICAL_AUDIT; valuable constraints, not proof of present code. |
| `WI_REPOSITORY_DOCUMENTATION_TEST_CONFIG_CATALOG_2026-11-26.md` | `6f3d5841e35eb012bf2b786a7c800fa7780f9841` | Catalogue was for PR #14 SHA `045544...`: 125 docs, 142 tests, 51 configuration/schema files; calls for semantic review of every entry. | SUPERSEDED_FOR_COUNTS; retain as historical catalogue and methodology. |
| `WI_SOURCE_TO_TEST_CROSSWALK_2026-11-26.md` | `6e8431d091fb26aa0054333b39532b7fbe470145` | PR #14 baseline; FILE_LEVEL_MAPPING=PARTIAL, METHOD_TO_REQUIREMENT_MAPPING=NOT_COMPLETED, TEST_EXECUTION=NOT_PERFORMED, VERIFIED_MODULES=0. | HISTORICAL_CROSSWALK; do not imply module coverage from filename matches. Rebuild at current SHA. |
| `WI_TEST_SUITE_REALITY_CATALOG_2026-11-26.md` | `4a6331a1b37eb7872b824014dfb1be7973dbf327` | PR #14 static test-method inventory; test names and counts do not prove execution. | HISTORICAL_TEST_INVENTORY; regenerate and connect methods to requirements. |
| `WI_VERIFICATION_RECOVERY_AND_BASELINE_2026-11-26.md` | `34114401077ce8d9334856fe288f50a6311096e2` | Old PR #14 baseline blocked before code-level test execution. | HISTORICAL_CI_DIAGNOSIS; not current candidate's test status. Later PR #62 run actually executed and failed. |
| `WI_MISSION_CONTROL_198_ROUTE_CONTRACT_MATRIX_2026-11-26.md` | `c0202e56482aa841475cb9d8e88c3466902db8bf` | Old PR #14 SHA; all 198 route patterns mapped in that cycle, but authorization, response, persistence, browser integration and test coverage remained open. Tests not executed. | HISTORICAL_ROUTE_MATRIX; route count and behavior must be regenerated at current SHA. |
| `WI_MISSION_CONTROL_ROUTE_INVENTORY_2026-11-26.md` | `cc48ddef7ec904ccfca26e1da2bc87564f31d3c2` | PR #14 baseline with later PR #25 addenda. It explicitly supersedes earlier unauthenticated-GET claims for the inspected PR #14 head and says addenda do not re-count the full route surface. | CHRONOLOGICAL_SECURITY_EVIDENCE; only revalidated claims survive, never repeat stale findings without current reproduction. |
| `WI_EXHAUSTIVE_TECHNICAL_CLOSURE_PLAN.md` | `1e47178264ee2f892fc16e402b76fe624330c6e8` | Large WI 2.0 closure plan with old PR #14 / PR #20 implementation evidence and many proposed closure items. | HISTORICAL_TARGET_PLAN; reconcile work package by work package before using as current backlog. |
| `W1_IMPLEMENTATION_SCOPE_CLOSURE.md` | `4c6b5dcf0b293b95b3d64e80098916c17997ff68` | W1 marked closed for sequencing, but its ten acceptance controls remained IN_PROGRESS and tests were NOT EXECUTED. | SEQUENCING_CLOSURE_ONLY; must not be read as operational or test acceptance. |
| `WI_W0_DOCUMENTATION_INVENTORY_AND_DUPLICATE_SCAN_BATCH_37_2026-11-26.md` | `a9b688469f4d294f73ca674238c87e64d4a22642` | Fingerprinted a bounded 67-document PR #23 changed-file set; explicitly says repository-wide semantic review remained open. Errata revalidated a PR #14 tree, not current main. | HISTORICAL_BOUNDED_SCAN; useful procedure and prior evidence, not a full corpus closure. |

## 10. Refined interpretation

The unindexed audit records are not automatically obsolete. Their own statements often contain exact supersession rules, branch provenance and limitations. The correct operation is a **finding-level reconciliation**:

`old claim → source SHA → superseding check (if any) → current source symbol → current test → exact-SHA result → disposition`

A later document supersedes only the precise finding it rechecks. It does not erase every other finding in the older document. This is especially important for route authorization, Whetzy boundaries, runtime readiness and wave-closure records.

## 11. Session 002 continuation

Session 002 remains OPEN. Its remaining work is not to read files merely to increase a counter; it must resolve requirement authority, exact supersession edges and the distinct acceptance denominators across the remaining corpus.


## 12. Acceptance registries and denominator integrity — verified source data

The JSON acceptance and capability records were fetched directly from pinned `main@d9b7c076...`. These are distinct registers, not one universal completion denominator.

### 12.1 Master continuation controls

`config/master_continuation_acceptance.json`  
Blob SHA: `7bee3d2f02afa3d89f6d3b8abdb9e04a08ff9a82`

- 214 records and 214 unique control IDs.
- Embedded baseline date: 2026-11-24.
- Embedded branch: `feature/master-continuation-execution-program`.
- Statuses: 141 IN_PROGRESS, 4 PASS, 67 NOT_STARTED, 2 BLOCKED.
- Item-level `last_verified` dates include 2026-11-24, 2026-11-25 and 2026-11-28.

AXIOM disposition: the file is in current main, but its recorded baseline is an older branch and date. Its statuses are registry data, not proof that each control was revalidated against current main or an exact-SHA passing test. The four PASS labels are not promoted or inherited as current AXIOM acceptance.

### 12.2 Legacy-to-CAP crosswalk

`config/legacy_control_to_capability_crosswalk.json`  
Blob SHA: `d2cd8ee81800fb3874fb3c73867a68e2b9a1346a`

- Status: `PROPOSED_CROSSWALK_NOT_ACCEPTED`.
- 205 crosswalk rows, 204 unique control IDs.
- Source metadata says 205 source items / 204 unique IDs and one duplicate collision: `G6-16`.
- Both `G6-16` rows have been preserved with different `legacy_record_key` values and `duplicate_id_collision=true`; one maps venture/product governance to CAP-06, the other external provider identity to CAP-07.
- Every crosswalk row remains `PROPOSED_NOT_INDEPENDENTLY_ACCEPTED`.
- Comparing its IDs with the current 214-entry master registry finds ten current registry IDs absent from the crosswalk:

| Missing from crosswalk | Current master status | Requirement group |
|---|---|---|
| G1-11 | IN_PROGRESS | model orchestration / routing |
| G1-12 | IN_PROGRESS | multi-provider fallback |
| G1-13 | IN_PROGRESS | durable quota enforcement |
| G1-14 | IN_PROGRESS | emergency inference reserve and scheduling |
| G1-15 | IN_PROGRESS | inference usage ledger |
| G1-16 | BLOCKED | provider vault, health and Mission Control usage |
| G1-17 | BLOCKED | provider E2E, restart, concurrency and security validation |
| G1-18 | NOT_STARTED | browser E2E for provider management |
| G6-20 | IN_PROGRESS | external provider identity and capability dossiers |
| GOV-13 | IN_PROGRESS | time-valid and revocable FGT ratification proofs |

AXIOM disposition: **P1 registry-integrity gap**. The crosswalk covers an earlier 205-row source snapshot, not all 214 records now present in the current master file. It must not be used as an exhaustive 214-control mapping. Do not silently add ten guessed mappings or remove/rename the intentional G6-16 collision. Session 003 must reconstruct provenance and create a reviewed migration/crosswalk proposal without changing the source registries until the mapping has been verified.

### 12.3 WI 2.0 capability and wave acceptance

`config/wi_2_0_transformation_acceptance.json`  
Blob SHA: `66e3d5b51fbe5c620f0ac7b58ab0a7862413823e`

- 18 capabilities; `accepted_capabilities=0`.
- 12 waves: 11 IN_PROGRESS, 1 BLOCKED.
- Capability statuses: 16 IN_PROGRESS, 1 NOT_STARTED (CAP-07), 1 BLOCKED (CAP-14).
- Embedded baseline is `main@3390553a993cfed5b0e81482a9c477b0021bdc23`, audited 2026-11-24.
- The policy retains Owner approval, no-main-write, no-Whetzy access, no live trading, no token issuance, no money movement and no production deployment defaults.

AXIOM disposition: a separate WI 2.0 programme register and old baseline. Its 18 CAPs and 12 waves are not the same denominator as the 214 master controls or 205-row crosswalk.

### 12.4 Global technical capability matrix

`docs/WI_GLOBAL_CAPABILITY_MATRIX_2026-11-29.json`  
Blob SHA: `4aaf473abc39b8b4b476f832c61db368e48a6b63`

- Reviewed date: 2026-11-29.
- 25 technical capability rows.
- Correct field is `state` (not `status`).
- States: 15 INTEGRATED, 4 IMPLEMENTED, 5 DOCUMENTED_ONLY, 1 BLOCKED.
- Policy says source/wiring inspection can support IMPLEMENTED/INTEGRATED, but no tranche becomes TESTED without tests being executed; OPERATIONAL/RESILIENT require runtime and recovery evidence.

AXIOM disposition: a technical integration snapshot, not the 18-capability acceptance model. Its gaps are important: provider execution dormant; graph/DecisionJournal not RuntimeHost-wired; worker activation disabled; browser E2E/real-data projection validation pending; Global Data Intelligence remains documented-only with rights, provider and data-archive blockers.

### 12.5 Open-source technology scorecard

`docs/WI_TECHNOLOGY_SCORECARD_2026-11-29.json`  
Blob SHA: `992c22f850d8ea0cde63f6d902009856c6a55c47`

- 25 candidate external repositories.
- Every candidate is marked `INSUFFICIENT_EVIDENCE_FOR_NUMERIC_SCORE`.
- All weighted scores are null; no total is calculated because source pinning, SBOM/security, license scope, operational benchmark and adapter-spike evidence remain insufficient.

AXIOM disposition: no defensible ranked technology score exists yet. Null means unknown/insufficient evidence, not zero or poor quality.

### 12.6 Denominator separation rule

The current observed registers contain at least these distinct sets:

| Register | Current record count | Meaning | Authority status |
|---|---:|---|---|
| Master continuation acceptance | 214 | legacy/master controls | Current file, embedded historical branch/date; not revalidated as a whole |
| Legacy-to-CAP crosswalk | 205 rows / 204 unique IDs | proposed mappings | Explicitly NOT ACCEPTED |
| WI 2.0 acceptance | 18 CAPs and 12 waves | transformation acceptance | Separate programme register; old baseline; 0 accepted CAPs |
| Global technical capability matrix | 25 capability rows | implementation/integration observations | Reviewed 2026-11-29; no TESTED claim from this matrix |
| Technology scorecard | 25 candidates | external tech discovery and evaluation | Numeric scoring intentionally withheld |

Other overlays such as canonical phases 00–20, AOS-0–11, WI 3.0 stages, WI OS-00–12 and its 40 capability families remain additional separate taxonomies. They must not be summed or averaged into a cosmetic global percentage.

**Session 003 is now required** for registry integrity, provenance and requirement-ID reconciliation before any attempt to generate a canonical completion percentage or a full missing-code list.


## 13. Looping, E2E, configuration and route-audit documents

Additional source documents reviewed:

| Document | Pinned blob SHA | Baseline / status | AXIOM disposition |
|---|---|---|---|
| `WI_E2E_COVERAGE_AND_LOOP_AUDIT_2026-11-28.md` | `4f3bb328ad812e636acd080e1241b849f7b3c1a8` | PR #24 Draft branch `wi/engineering-engine-bootstrap-2026-11-26`, source SHA `6f72ddea...`; no test execution in that audit. | HISTORICAL_RUNTIME_ANALYSIS; its distinction between specified institutional loop, controlled evolution workflow and dormant implemented runtime loops is useful, but it must be revalidated against current main. |
| `WI_AUTONOMOUS_GPT_PROMPT_LOOP_PROTOCOL.md` | `dda6965f36cc5ef543afea68daf9ec852af2b6e1` | Defines a bounded engineering prompt workflow, with max three repair iterations and stop conditions. It explicitly says the 36-phase protocol does not prove a durable prompt registry, prompt queue, manifest validator, stateful loop controller, budget enforcement, automatic child orchestration or cross-session evidence store. | DOCUMENTED_PROCESS; it is a useful operating method, not an operational autonomous coding controller. |
| `WI_AUTONOMOUS_PROMPT_MANIFEST_AND_LOOP_SCHEMA.md` | `c3229a46a4f6ba17cd68a263902e4e99ff9c1f73` | Explicitly a proposed engineering contract / documentation only. Says a manifest is not an authorization token and the system is not operational until controller, validator, durable queue and evidence store exist in code. | PROPOSED_LOOP_CONTRACT; no self-authorizing execution. AXIOM uses its bounded loop principles but does not claim the prompt platform exists. |
| `WI_CONFIG_AND_SCHEMA_REALITY_AUDIT_BATCH_04.md` | `50ae82b8a9fa8876e01c9da959a7c634d31eb0d7` | PR #14 old source SHA `045544...`; static audit of 51 config JSON files. Identified department-control registry mismatch (22 departments vs 15 controls), 8 missing controls and orphan `aqil`; JSON syntax was checked, not schema/referential validation. | HISTORICAL_CONFIG_FINDING; re-check the current 73 config JSON files, not assume the old mismatch persists. |
| `WI_INSTITUTE_CONFIGURATION_AND_SCHEMA_AUDIT_BATCH_21.md` | `654d87b46084d9dedeee86c6fff039d0d280f052` | PR #14 branch, static review, no validation/test execution. Notes disabled Institutional Pulse, 39 unassigned runtime versions, presentation-only office layout, schema coverage gaps and incomplete config-consumer/default/env/secret matrix. | HISTORICAL_CONFIG_FINDING; preserve as hypotheses/checklist for Session 008, not current facts. |
| `WI_COMMUNICATION_AND_SYNCHRONIZATION.md` | `7b0d16fe34b4c35d7f9a2a8194709ad7aacba870` | Defines EventLedger as historical source of truth; projections are views, messages carry provenance/idempotency metadata, synchronization uses offsets/versions/timestamps, and delivery is at-least-once with idempotent consumers. | CONTRACT_REFERENCE; must map each rule to current event producers, consumers and tests before claiming synchronization is implemented. |
| `WI_TEST_AND_CI_REALITY_AUDIT_BATCH_03.md` | `70b1bc614e6eadb8d8fc2d46c2a780fac60fc865` | PR #14 old source SHA `045544...`; 142 test files / 1,015 method names statically inventoried, none executed in that audit; identified browser E2E and environment limitations. | HISTORICAL_TEST_BASELINE; replace all counts with current-main inventory and exact-SHA runs. |
| `WI_INSTITUTE_MISSION_CONTROL_ROUTE_CROSSWALK_BATCH_22.md` | `518bfc922e355dcc01fa940ebcd459092da2d5da` | PR #14 old baseline; 198 method/path pairs (113 GET/85 POST), 154 UI endpoint literals, 83 route patterns without matching literal path in old tests. It says literal overlap does not prove behavior and tests were not run. | HISTORICAL_ROUTE_SNAPSHOT; Session 006 must regenerate route inventory from current source, not inherit 198. |
| `WI_MISSION_CONTROL_AUTHORIZATION_AUDIT_ERRATA_2026-11-26.md` | `777ad682e1e1e5e59b60f5be55ae55d344f02e00` | Corrects Batch 17 unauthenticated-GET claims for a specific older PR #14 SHA; implementation was present, tests authored but not executed. | FINDING_LEVEL_SUPERSESSION; preserve original false-positive finding but do not repeat it for any later SHA without fresh proof. |
| `WI_MISSION_CONTROL_AUTHORIZATION_ERROR_MAPPING_BATCH_34.md` | `704b2693fe3e030228d3a21ecbfa03b84c2a41bc` | PR #14 implementation snapshot; source claims 56 combined permission/validation handlers split, but tests were not executed. | HISTORICAL_IMPLEMENTATION_CLAIM; revalidate current exact code and error semantics. |
| `WI_MISSION_CONTROL_READ_API_AUTHORIZATION_HARDENING_BATCH_28.md` | `86b152f659ee512f32248637658bba2eda5b3ee9` | PR #14 implementation SHA `5b860ce...`; Owner-only GET gate and browser client changes with authored tests, explicitly not executed. | HISTORICAL_SECURITY_INCREMENT; current source gate and UI behavior still need direct tests. |
| `WI_MISSION_CONTROL_INTERNAL_ERROR_SANITIZATION_BATCH_35.md` | `a54cdf0d5f1958dcd7fde115e7bbb52d027189d5` | PR #14 head `7fcddc1...`; sanitized seven RuntimeError responses and added one regression, not executed. | HISTORICAL_SECURITY_INCREMENT; inspect present exceptions and response schemas. |

### 13.1 What the existing looping documents actually establish

The old E2E/loop audit differentiates:

- an **11-stage institutional business/learning loop**, which is specified but not demonstrated end-to-end;
- a **capability-evolution governance process**, which is specified and not unrestricted self-modification;
- bounded runtime service loops such as operations, mailbox and worker supervisors, described as implemented in source but dormant by default; and
- a bounded Owner-invoked runtime tick, which is not an always-running loop.

The autonomous GPT prompt documents similarly specify a safe workflow: one scoped package, exact SHA, preflight, limited iterations, stop conditions, tests, independent review and handoff. Their own text explicitly denies that the 36 phases are proof of an operational prompt controller.

**AXIOM decision:** use bounded looping as the engineering method; do not claim that WI already has a fully persistent autonomous software-engineering loop or that an AI can safely complete the entire institution in one hour. The actual work controller remains the present tool/session workflow until source evidence establishes a durable controller and validator.

### 13.2 Stale security assertions

The Mission Control history contains deliberate corrections to earlier unauthenticated-GET findings for specific source SHAs. This is a textbook case for AXIOM's finding-level supersession law: the old assertion is not silently deleted, but only the exact finding and SHA it rechecked is superseded. Current authorization behavior still needs re-verification against `main@d9b7c076...`.

### 13.3 Configuration and synchronization remain open

The old configuration audits are useful discovery guides but cannot be treated as current configuration truth. The generic communication/synchronization document is a target contract. Session 008 must trace every config writer, reader, schema, environment override, runtime builder and UI surface; Session 007/009 must map event offset, version, idempotency, outbox/inbox and projection reconciliation into real producers/consumers and tests.


## 14. Acceptance policy and historical crosswalk source documents

| Document | Pinned blob SHA | Authority / baseline | AXIOM disposition |
|---|---|---|---|
| `WI_ACCEPTANCE.md` | `c22bbec7b5274c7afcc756a4ef1aabc9a5b8e88b` | Root-level concise acceptance/evidence policy: requirement IDs, exact test results, static checks, security review, independent audit and rollback. Statuses are VERIFIED, PARTIALLY_VERIFIED, UNVERIFIED, BLOCKED, FAILED; author cannot be sole auditor. | **ACCEPTANCE_POLICY_REFERENCE**. This policy supports evidence-based closure; detailed current registries still need reconciliation. |
| `WI_ROADMAP.md` | `454385c736b450de3da2a0327497c0dabead4ef4` | Explicitly superseded on 2026-11-28 by `docs/ROADMAP.md`; retained for backward compatibility. | **SUPERSEDED_POINTER**. Do not use for progress, scope or phase totals. |
| `docs/MASTER_CONTINUATION_EXECUTION_PROGRAM.md` | `4886b87ed7731b1ec4ff62061b3ecc46cedfa68a` | Header explicitly says baseline 2026-11-24, requirements/roadmap artifact, not live implementation status; tail still reports 213 controls and 12 waves under that older snapshot. | **HISTORICAL_REQUIREMENTS_BASELINE**. Retain requirements and rules selectively; all live counts/statuses are stale. |
| `docs/WI_LEGACY_CONTROL_TO_CAP_WAVE_RECONCILIATION_BATCH_23.md` | `9c3a83677aa6c19776dd2fd8281796bfab3e9b59` | PR #14 old source and PR #20 target branch. Explicitly states 205 records, 204 unique IDs, duplicate G6-16 with two different requirement texts; all 205 mappings provisional and not independently accepted. | **HISTORICAL_CROSSWALK_METHODOLOGY**. Confirms why the duplicate was preserved. Its 205-row source snapshot is now out of sync with current main's 214 unique controls. |
| `docs/WI_W0_BRANCH_AND_ACCEPTANCE_RECONCILIATION_2026-11-26.md` | `7f8fb4b942eac90f8e1e3c7b82f2d5b5d9067ca6` | PR #14/#19/#20/#23 branch snapshot; correctly distinguishes candidate branch, historical controls and canonical candidate CAP register, but all SHAs are pre-consolidation. | **HISTORICAL_BRANCH_RECONCILIATION**. Use for lineage/method; re-fetch all current branches and exact SHAs before integration decisions. |

### 14.1 Crosswalk provenance refined

The Git history provides a more exact explanation of the current mismatch:

- Parent of consolidation commit `ffbced1d6db16d7710dcaa1a494373f60f2d2c52` is `9365ade014114d50c90f57c3048faf9779199f9d`.
- At that parent, `config/master_continuation_acceptance.json` had 118 records / 118 unique IDs (blob `73f8adac228554ba182cc57fb50887c5bfeb6a7b`).
- At the consolidation commit, that file had 214 records / 214 unique IDs (blob `7bee3d2f02afa3d89f6d3b8abdb9e04a08ff9a82`): a net increase of 96 new IDs relative to the parent.
- The same consolidation commit added `config/legacy_control_to_capability_crosswalk.json`, with 205 rows / 204 unique IDs and metadata still describing a 205-item source.

All ten exact-ID omissions from the crosswalk are newly present relative to the consolidation parent. Of those ten, the second duplicate `G6-16#2` has the same title and requirement wording as current master control `G6-20`. This is a strong candidate for a stale-ID/migration issue; the other nine (`G1-11`–`G1-18`, `GOV-13`) have no text-matched crosswalk row in the reviewed data.

The crosswalk's own old Batch 23 explanation says the duplicate G6-16 was preserved because two distinct source records shared that identifier and required an Owner-approved migration. AXIOM therefore does not re-key it automatically. The proposed repair must preserve historical `G6-16#2` provenance and use an explicit alias/migration mapping to `G6-20` only after review.

This is not merely an expected difference between two taxonomies. It is an **identity/provenance mismatch between a source registry and a crosswalk that claims to map that source**. The full machine-readable evidence is in [AXIOM_ACCEPTANCE_REGISTRY_RECONCILIATION_2026-12-01.json](AXIOM_ACCEPTANCE_REGISTRY_RECONCILIATION_2026-12-01.json).
