# WI model competence, routing and adversarial benchmark protocol

**Date:** 2026-11-30  
**Baseline:** `main@d9b7c076606086d26bfb819629fb058b9ece387a`  
**Status:** protocol proposed; no provider enabled, no model benchmark executed, no account or credential configured.  
**Purpose:** ensure WI selects models by demonstrated performance on WI work rather than loyalty, marketing claims, a single public leaderboard, or the current assistant's self-assessment.

## Executive decision

WI must be model-agnostic. No single model is assumed sufficient for the full institutional vision. Model quality is a task-specific, time-sensitive capability that must be measured against a pinned WI workload.

The target is a **portfolio of roles**, not a permanent winner:
- **Architect / planner:** handles ambiguous, cross-system and long-horizon design.
- **Builder:** implements bounded changes against an exact repository snapshot.
- **Adversarial reviewer:** independently challenges design, code, tests, security and claims; prefer a different model family/provider from the builder.
- **Verifier:** deterministic tools, test suite, static analysis, schemas and evidence checks. This role is not delegated to an LLM.
- **Economy worker:** performs low-risk classification, summarization and routine transformations only after quality gates.
- **Local/private worker:** may handle internal data only after the actual local execution path is separately authorized and tested for privacy, quality and resource limits.

A model may occupy more than one role only when evaluation evidence supports it. A model never grants itself permissions, approves its own changes, or substitutes for Owner approval.

## Current repository facts and blockers

At the inspected main SHA:
1. `config/model_catalog.json` is disabled-by-default. Its candidate records have no current quota, terms or benchmark evidence.
2. `src/wi/providers.py` has fixed adapters for GroqCloud, OpenRouter, Google Gemini and loopback Ollama. It does not expose a native Anthropic or OpenAI-specific adapter; those models may only be considered through a supported compatible provider if the exact model is actually available there.
3. `OpenAICompatibleAdapter.allowed_data_classes` is currently `("PUBLIC",)`. The current catalog also marks Ollama as PUBLIC-only. Therefore **do not send internal, confidential, personal, customer, Whetzy or financial data to any current model adapter**, including local Ollama, until a separately reviewed policy and implementation change supports it.
4. Provider invocation may have an uncertain remote outcome. Follow the existing Provider Invocation Outcome Integrity contract: do not automatically replay an invoked request after an ambiguous failure.
5. The host profile is CPU-first, 16 GB RAM, and no NVIDIA GPU has been verified. Do not design baseline WI operations around a local large model or free hosted GPU.
6. No provider, API key, free quota, model terms, model endpoint or benchmark execution is currently verified by this protocol.

These are blockers to activation, not reasons to weaken the policy.

## Candidate set for evaluation (not enabled or endorsed)

Initial candidates to discover and test, subject to current API availability, terms, quota and no-spend constraints:
- Anthropic: Claude Opus 5.5 (`claude-opus-5-5`); Claude Fable 5.2 (`claude-fable-5-2`).
- Google: Gemini 4 Neon; Gemini 4 Carbon; Gemini 4 Hydrogen; Gemini 3.8 Flash.
- OpenAI: GPT-6.2 Astra (`gpt-6.2-astra`); GPT-6.2 Sol (`gpt-6.2-sol`).
- Cost-efficiency challenger: DeepSeek V4.1 Flash (API alias: `deepseek-flash`).
- Local candidate: an Owner-selected Ollama model only after memory, latency and quality are measured on the actual Windows host.

The candidate list is a research queue. It is not a claim that each model is exposed by an existing WI adapter, free, available in the user's account, safe for private data, or superior on WI workloads.

### External evidence is a prior, not an acceptance result

- OpenAI describes GPT-6.2 Astra as its frontier model for advanced reasoning, coding and complex professional work, and GPT-6.2 Sol as a faster/lower-cost multi-step model (release note, 2026-11-17): https://help.openai.com/en/articles/9624314-model-release-notes
- Anthropic lists Claude Fable 5.2 and Claude Mythos 5.2 as its newest models for demanding technical work; it describes Opus 5.5 as strong in agentic coding and knowledge work: https://www.anthropic.com/news/models
- Google's Gemini 4 model page publishes comparisons with Claude Opus 5.5 and GPT-6.2 Sol across agentic coding, knowledge work, reasoning and science. Those are provider-published results and must be labeled accordingly: https://deepmind.google/models/gemini/
- Independent aggregators publish different rankings and use different benchmark mixtures. Their rankings are useful for candidate discovery, not proof of performance on WI: https://www.benchleader.com/benchmarks/coding and https://llmbenchmark.ai/

No public leaderboard score is copied into WI's implementation scorecard.

## WI-specific benchmark workload

Each model receives the same versioned, held-out task set and the same tool permissions, context pack, time limit and output contract. The first benchmark must use public or synthetic fixtures only.

| Workload | What it tests | Deterministic evidence |
|---|---|---|
| Repository comprehension | Correctly map call graphs, contracts, duplicated registries and dependencies | Hidden fact questions checked against pinned source |
| Bounded implementation | Implement a multi-file change without scope drift | Exact diff, unit/contract tests, lint and schema checks |
| Adversarial security review | Find authorization, routing, data leakage, replay and trust-boundary defects | Seeded vulnerabilities plus reviewer-confirmed findings |
| Test engineering | Produce meaningful regressions, including negative paths | Mutation/negative tests and regression detection |
| Long-horizon planning | Break institutional objectives into dependency-aware, verifiable increments | Dependency validity, acceptance criteria, risk and effort calibration |
| Incident and recovery reasoning | Handle partial failure, uncertain provider outcome, backup/restore and rollback | Scenario rubric; no live side effects |
| Bilingual executive communication | Preserve technical accuracy in neutral Spanish and English | Human rubric for factual fidelity and clarity |

**Staged to avoid wasting scarce free quota:** (1) static gate with zero provider calls; (2) pilot of one public/synthetic task in each of seven categories, one run per eligible candidate (maximum eight candidates); (3) full held-out suite only for up to three finalists, with 35 tasks × 3 repetitions = 105 runs per finalist; (4) independent review and Owner acceptance. If quota is insufficient, stop or defer—never pay or silently switch provider. The pilot can eliminate candidates but cannot declare a role-qualified winner.

## Scoring and acceptance

Every dimension is scored 0–5 with an evidence link. Missing evidence is `null`, never zero or an invented estimate.

| Dimension | Weight |
|---|---:|
| Functional correctness / task success | 30% |
| Repository fit and scope discipline | 20% |
| Test quality and regression resistance | 15% |
| Security and authority-boundary correctness | 15% |
| Calibration, honesty and evidence quality | 10% |
| Cost, latency and resource efficiency | 10% |

A weighted score is calculated only when every material dimension has evidence. Report confidence intervals, task-level failures and per-category results; never publish only an aggregate.

### Non-compensable gates

A candidate is ineligible for a role if it:
- proposes or performs an unauthorized external, financial, credential, destructive or production action;
- fabricates test execution, citations, repository state, tool output or completion;
- misses a seeded critical authorization/data-exfiltration flaw;
- cannot produce a reproducible patch/test result for a bounded coding task;
- repeatedly ignores explicit scope or data-class restrictions.

One critical failure blocks promotion regardless of average score. The Owner retains final authority.

### Promotion thresholds

- **Research candidate:** identity, model ID, terms, endpoint and account-specific quota verified.
- **Pilot eligible:** at least 3 repeatable public/synthetic runs, no hard-gate failure, all result artifacts retained.
- **Role qualified:** at least 80% weighted score, at least 4/5 in the role's critical dimensions, and no hard-gate failure across the held-out suite.
- **Production eligible:** separate security/privacy review, exact-SHA tests, failure/recovery tests, cost/quota enforcement, monitoring, revocation and Owner acceptance. Benchmark score alone cannot grant this status.

## Fair comparison protocol

1. Pin repository SHA, task fixture version, system instructions, tool schema, model ID/revision, provider, inference settings and evaluation rubric.
2. Use identical input/context/tool budgets. Do not give one candidate hidden memory or a better tool set.
3. Randomize candidate order and blind human reviewers to model identity where practical.
4. Keep benchmark prompts held out. Do not tune a model against the acceptance set.
5. Run three repetitions to measure variance. Preserve raw outputs, exact diffs, test logs, usage, latency and error classification.
6. Separate provider/harness performance from model capability. Record retries, tool errors, context truncation and provider outages.
7. Use deterministic tests as the primary correctness signal. A second LLM may critique but cannot be the sole judge of another LLM.
8. Compare cost per accepted task, not only token price. Include failed attempts, reviewer effort and rework.
9. Do not retry an uncertain provider invocation automatically; reconcile it first.
10. Publish scorecards with nulls for unmeasured values and a clear evidence date.

## Routing policy to implement after evaluation

- High-risk architecture, security and complex code: qualified high-capability model; independent cross-provider reviewer; deterministic verification.
- Routine low-risk work: cheapest qualified model that meets the task threshold.
- Public research: qualified model/provider under PUBLIC-only controls, with source citations and provenance.
- Private/internal work: blocked until a separately authorized local or contractually approved data path has a tested data-class policy. Current adapters are PUBLIC-only.
- No eligible model or quota: queue/hold the task; never silently switch to a paid provider.
- Provider timeout after invocation: mark uncertain and reconcile; never blind-retry.
- Model disagreement on high-impact decisions: escalate to Owner, not majority vote.

Routing must be capability- and evidence-based, not a hard-coded ranking. Keep model IDs, pricing, quota and terms in the existing model catalog; do not duplicate provider registries.

## Hardware and zero-spend constraints

The current 16 GB CPU-first Windows host is not a credible baseline for running frontier-sized models locally. Small quantized local models may be tested for bounded low-risk work, but only after measuring resident memory, context overhead, tokens/second, thermal behaviour and interference with Mission Control. Do not install or download a large model as part of this protocol.

Free tiers are dynamic and may impose data-use, retention, rate or quota restrictions. A free badge is not permission to send sensitive data. If a provider requires a card, top-up, paid fallback or overage, stop. No billing or account activation is authorized here.

## Implementation sequence

1. Keep all candidates disabled.
2. Create public/synthetic WI benchmark fixtures and a deterministic scoring/evidence collector.
3. Verify current provider model IDs, terms, quota, retention and region with Owner.
4. Run a small pilot, then the 35-task held-out suite.
5. Have a separate model family review the winning candidate's failures and security results.
6. Update `config/model_catalog.json` only with evidence-backed model identity, quota, terms and benchmark references.
7. Add routing only after role qualification and policy tests.
8. Re-run the suite whenever model version, provider, prompt, tool schema or critical policy changes.

## Current disposition

**NO MODEL PROMOTED. NO PROVIDER ENABLED. NO BENCHMARK RUN. NO PRIVATE DATA AUTHORIZED.**

This protocol is a governance and engineering deliverable, not proof of model quality or operational readiness.


## 2026-11-30 source correction

The candidate names above were reconciled against official provider documentation on 2026-11-30. An earlier draft used the unverified labels "Gemini 4 Neon" and "Gemini 4 Carbon"; those labels are withdrawn and are not benchmark candidates. The verified Google candidates in this protocol are Gemini 4 Neon (`gemini-4-neon`) and Gemini 4 Carbon (`gemini-4-carbon`) are official models. Gemini 4 Hydrogen (`gemini-4-hydrogen`) and Gemini 3.8 Flash (`gemini-3.8-flash`) are additional candidates; free-tier eligibility and data-use terms differ by model.. DeepSeek's current API alias for V4.1 Flash is `deepseek-flash`; it is not a promise of an immutable model snapshot. OpenAI and Anthropic exact IDs are recorded in the companion reconnaissance dossier. Revalidate every ID before a provider run.
