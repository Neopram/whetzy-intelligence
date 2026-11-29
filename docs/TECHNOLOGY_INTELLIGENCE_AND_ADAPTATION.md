# WI Technology Intelligence & Adaptation Doctrine

**Status:** proposed engineering doctrine  
**Owner:** WI Core Architecture Council  
**Scope:** all divisions, with AQIL as the first deep implementation  
**Budget:** zero recurring spend until a separate owner-approved business case  
**Principle:** adopt proven primitives; adapt workflows to WI's controls; build only defensible differentiators.

## 1. Objective

WI will continuously benchmark the strongest relevant technology across quantitative finance, market data, AI/agents, scientific computing, security, workflow orchestration, product experience, observability and enterprise operations.

The objective is not to accumulate fashionable dependencies. It is to convert verified external capabilities into a coherent, lower-cost, auditable institutional system.

## 2. Technology acquisition lifecycle

Every candidate passes the following sequence:

1. **Discover:** identify the capability gap and candidate tools/papers/platforms.
2. **Verify:** inspect primary documentation, source, release activity, security advisories, benchmarks and maintainer health.
3. **License:** record exact component, version, SPDX identifier, transitive dependencies, data rights, patents and redistribution obligations.
4. **Benchmark:** compare against a simple in-house baseline on representative WI workloads.
5. **Threat-model:** assess data exfiltration, prompt injection, supply-chain, privilege, availability and vendor lock-in.
6. **Sandbox:** run offline or against synthetic fixtures; no production credentials or real accounts.
7. **Decide:** classify as ADOPT, ADAPT, BUILD, WATCH or REJECT with named reviewer and expiry date.
8. **Integrate:** behind a typed adapter, feature flag and kill switch; preserve export paths and provider independence.
9. **Observe:** track correctness, latency, cost, failure modes, drift and operator burden.
10. **Reassess:** re-run the benchmark and license/security review on major upgrades.

No package is installed merely because it is popular. No external code is copied without license and provenance review.

## 3. Initial technology radar

These are candidates for evaluation, not approved dependencies or current integrations.

| Capability | Candidate technology | WI adaptation | Decision |
|---|---|---|---|
| Local analytical SQL | DuckDB | Reproducible, zero-server research and data-quality checks | ADAPT candidate |
| Columnar interchange | Apache Arrow / Parquet | Immutable, versioned point-in-time market snapshots | ADAPT candidate |
| High-volume analytics | ClickHouse | Event, quote, feature and observability analytics if scale warrants it | WATCH until volume proves need |
| Experiment tracking | MLflow | Model versions, metrics, artifacts, traces and reproducibility | ADAPT candidate |
| Numerical acceleration | JAX | Vectorized simulation, optimization and differentiable research when benchmarked | WATCH |
| Deep learning | PyTorch | Only where simpler statistical baselines are beaten out-of-sample | WATCH |
| Agent/workflow durability | Temporal or Dagster | Durable research jobs, retries, approvals and recovery | WATCH until runtime requirements are measured |
| Event observability | OpenTelemetry | Correlated traces across agent, data and model workflows | ADAPT candidate |
| Policy enforcement | OPA / typed ABAC adapters | Default-deny decisions with evidence and explicit scopes | ADAPT candidate |
| Market data | Licensed direct providers | Provider-neutral adapters, timestamp and entitlement enforcement | RESEARCH only; no provider enabled |
| Quant terminal | Custom WI UI | Unified evidence, uncertainty, dissent and audit provenance | BUILD |
| Forecast ledger | WI event-sourced design | Pre-outcome seals, settlement events and immutable chain verification | BUILD |

DuckDB documents its MIT-licensed open-source core; MLflow documents Apache 2.0 licensing and experiment/evaluation/observability capabilities; ClickHouse publishes an Apache 2.0 license for its core repository; JAX documents CPU/GPU/TPU execution options. These facts are not a substitute for checking the exact version, optional modules, connectors, hosted services and transitive dependencies before adoption.

Primary references:
- DuckDB FAQ and license: https://duckdb.org/faq
- MLflow platform and license: https://mlflow.org/
- ClickHouse license: https://github.com/ClickHouse/ClickHouse/blob/master/LICENSE
- JAX installation and accelerator matrix: https://docs.jax.dev/en/latest/installation.html
- Apache license guidance: https://www.apache.org/licenses/

## 4. AQIL reference architecture

### A. Data plane

- Provider-neutral adapters with explicit data entitlements.
- Separate underlying spot, futures, perpetual and provider-specific CFD instruments.
- Event-time and receive-time timestamps; UTC canonicalization.
- Immutable raw snapshots with SHA-256 digest, source, license, retrieval time and schema version.
- Point-in-time joins; no forward-filled future observations.
- Gap, duplicate, stale quote, crossed market and outlier detection.
- Corporate actions, contract rolls and provider corrections represented as explicit events.
- Data-quality score and hard suppression when critical provenance is absent.

### B. Research plane

- Deterministic baselines before complex models.
- Feature definitions versioned with source columns, lookback, availability timestamp and transformation code.
- Preregistered hypotheses and primary metrics.
- Purged chronological walk-forward evaluation and embargo for overlapping labels.
- Locked holdout not used for model selection.
- Multiple-testing correction across the full declared hypothesis family.
- Net-of-cost evaluation, capacity/liquidity constraints and stress scenarios.
- Independent reproduction from pinned data, code and environment.
- Model cards: intended domain, failure modes, sample coverage, drift and expiry.

### C. Model plane

Use a hierarchy, not a single super-model:

1. Statistical baselines: driftless, historical mean, EWMA, AR and simple regime baselines.
2. Classical econometrics: ARIMA-family, GARCH-family, state-space and cointegration where assumptions fit.
3. Cross-sectional and factor models where the instrument universe supports them.
4. Tree ensembles and regularized ML for nonlinear interactions.
5. Deep learning only after data scale, stationarity and out-of-sample value are demonstrated.
6. Bayesian model averaging or ensembles only with calibrated combination rules and disagreement reporting.

A more complex model must beat the simplest viable baseline after costs, temporal validation and selection-bias controls.

### D. Risk and assurance plane

- Independent model-risk reviewer and risk veto.
- Data, model, execution-simulation and operational kill switches.
- Tail, gap, liquidity, counterparty and financing stress tests.
- No strategy may approve itself.
- No model may promote itself from research to paper observation.
- No paper result may authorize live execution.
- A separate legal/compliance review is required for every market, instrument and distribution model.

### E. Agent plane

Agents receive narrow task capabilities, not ambient credentials. Each task carries:
- objective and acceptance criteria;
- permitted data compartments and tools;
- time, token, compute and call budgets;
- evidence and citation requirements;
- prohibited actions;
- reviewer identity and escalation path.

Agents may challenge one another, but disagreements remain visible in the decision record. Reputation, RPG rank and XP never grant permissions.

## 5. AQIL scientific operating standard

Every proposed strategy must produce a dossier:

1. Hypothesis and economic mechanism.
2. Instrument universe and point-in-time inclusion rules.
3. Data provenance and licensing.
4. Feature availability and leakage audit.
5. Preregistered primary/secondary metrics.
6. Baseline comparisons.
7. Purged walk-forward and locked holdout.
8. Multiple-testing and researcher-degrees-of-freedom disclosure.
9. Gross and net-of-cost results.
10. Capacity, spread, slippage, financing and basis assumptions.
11. Regime, tail, drawdown and failure analysis.
12. Independent reproduction.
13. Model limitations, kill criteria and expiry.
14. Decision: reject, continue research, paper-observe or retire.

No result is promoted on headline return alone. A beautiful backtest without clean data, realistic costs, selection-bias control and independent reproduction is a failed research artifact.

## 6. Build versus buy versus adapt

**Adopt** commodity capabilities when mature, well-maintained and license-compatible.

**Adapt** proven components behind WI interfaces when the external tool is sound but its workflow, governance or user experience is not.

**Build** proprietary capabilities where WI can create defensible differentiation: evidence lineage, forecast competition, cross-agent falsification, institutional memory, risk governance and the integrated research terminal.

**Watch** expensive or operationally heavy systems until a measured bottleneck justifies them.

**Reject** opaque signal sellers, unverifiable performance claims, unlicensed datasets, unsafe autonomous execution, black-box dependencies with no export path and technology whose maintenance cost exceeds its demonstrated value.

## 7. Cost discipline

- Local-first and CPU-first.
- No paid market data, GPU, cloud database or broker connectivity without explicit owner approval.
- Every workflow has a resource budget and stop condition.
- Record cost per validated experiment and cost per useful research artifact.
- Prefer small, composable modules to a large infrastructure rewrite.
- Reuse the current Python standard-library foundation until benchmarks show a real need for additional dependencies.

## 8. Roadmap gates

| Gate | Deliverable | Exit condition |
|---|---|---|
| T0 | Technology inventory and license register | Every candidate has owner, version, source and license status |
| T1 | Point-in-time data substrate | Deterministic snapshots, source lineage and no-look-ahead tests |
| T2 | Research experiment registry | Preregistered hypotheses and immutable artifacts |
| T3 | Validation workbench | Purged walk-forward, locked holdout and multiple-testing controls |
| T4 | Model-risk and cost engine | Independent risk review and realistic net-of-cost scenarios |
| T5 | Agent research workflow | Narrow tool scopes, budget controls, durable tasks and audit trail |
| T6 | Interactive AQIL terminal | Every visualization traces to source data, model version and reviewer |
| T7 | Paper observation | Shadow-only forecasts reconciled against actual provider quotes |
| T8 | Independent assurance | Security, legal, data-rights and model-risk sign-off |

## 9. Current truth

The existing AQIL work is a foundation, not a hedge fund, trading desk or live market intelligence platform. The signal engine is deterministic research code using supplied fixtures/data; there is no live provider adapter, calibrated forecast dataset, durable external forecast ledger, live agent runtime, paper feed or broker connection. CI has not yet executed the tests successfully because GitHub runner assignment failed before steps began.

The next engineering objective is to complete the time-safe data and forecast-validation substrate, establish reproducible tests, and only then add model breadth or an interactive terminal.


## 5. Global discovery extension — 2026-11-29
The first source-checked candidate dossier is maintained in:
- [Global open-source landscape](WI_GLOBAL_OPEN_SOURCE_LANDSCAPE_2026-11-29.md)
- [Machine-readable repository discovery catalog](WI_REPOSITORY_DISCOVERY_CATALOG_2026-11-29.json)
- [Non-destructive integration blueprint](WI_NON_DESTRUCTIVE_INTEGRATION_BLUEPRINT_2026-11-29.md)

The discovery pass directly verified repository metadata and selected top-level LICENSE files for LangGraph (MIT), Pydantic AI (MIT), Graphiti (Apache-2.0), Cognee (Apache-2.0), Langfuse (MIT base with separately licensed EE paths), Temporal (MIT), Restate (BUSL-1.1 with additional-use grant), DuckDB (MIT) and OpenBB (Apache-2.0). Microsoft Agent Framework's guessed canonical repository path returned 404 and remains UNKNOWN until canonical ownership is confirmed. These are source-presence/license observations, not complete security or legal approvals.

### 5.1 WI-CIF architecture proposal
[WI Collective Intelligence Fabric](WI_COLLECTIVE_INTELLIGENCE_FABRIC_2026-11-29.md) defines a governed multi-agent cognition layer over existing WI services. It adds dynamic team formation, independent council deliberation, adversarial challenge, evidence-carrying decision envelopes, temporal world-model projections, counterfactual analysis and an institutional learning tribunal.

This proposal does not authorize replacing AgentRuntime, MissionStore, TaskScheduler, MissionPlanDispatcher, EventLedger, OwnerSessionAuthority, ResourceBudgetLedger, ContextRegistry, AgentMemory or AgentMailbox. There must be exactly one authority for identity, task state, budgets, policy and audit.

### 5.2 Initial technology decisions
- LangGraph: REFERENCE; compare graph/checkpoint semantics, do not introduce a second orchestrator.
- Pydantic AI: ADAPT typed contract ideas, not a second runtime.
- Graphiti and Cognee: EXPERIMENT separately on synthetic data; do not install both or replace canonical memory/event history.
- Langfuse: ADAPT tracing/evaluation concepts; review EE license paths and sensitive-data handling.
- Temporal: REFERENCE; revisit only if measured durability/scale gaps exceed current scheduler's viable scope.
- Restate: LEGAL_REVIEW_REQUIRED because repository LICENSE is BUSL-1.1.
- DuckDB: ADAPT for offline analytics only, never authoritative transactional state.
- OpenBB: ADAPT selected data/research interfaces; data entitlements and connector terms remain separate.
- Microsoft Agent Framework: UNKNOWN until the exact canonical repository is verified.

### 5.3 Selection policy
The scorecard is deliberately not a popularity ranking. A candidate with unknown license, unverified security posture, unclear data rights or duplicate authority cannot be ADOPT. A component may be technically excellent yet rejected for this system due to operational complexity, license scope or overlap.


### 5.4 Evidence and gap artifacts
- `WI_TECHNOLOGY_SCORECARD_2026-11-29.json` deliberately leaves unverified dimensions null; it does not fabricate a numeric ranking.
- `WI_GLOBAL_CAPABILITY_MATRIX_2026-11-29.json` records implemented/integrated capabilities separately from documented-only WI-CIF proposals. Newly authored tests do not imply TESTED state.
- `WI_RESEARCH_EVIDENCE_LEDGER_2026-11-29.json` records the source observation and limitations for each initial repository candidate.
- `WI_REVERSE_ENGINEERING_REPORT_2026-11-29.md`, `WI_LICENSE_AND_DEPENDENCY_AUDIT_2026-11-29.md` and `WI_SECURITY_REVIEW_EXTERNAL_PROJECTS_2026-11-29.md` distinguish architectural lessons from completed source audits and legal/security approval.
