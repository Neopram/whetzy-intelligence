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