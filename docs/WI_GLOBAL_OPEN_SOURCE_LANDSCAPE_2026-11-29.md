# WI Global Open-Source Technology Landscape
**Review date:** 2026-11-29  
**Repository baseline:** PR #25, branch `integration/wi-single-release-2026-11-28`, reviewed HEAD `88415e72a9aa4b17d4007f07ff1c4fd535a2fe17`  
**Status:** discovery dossier; no external dependency approved or installed.  
**Authority:** FGT. **Budget:** EUR 0 default.

## Executive decision
WI should remain a modular monolith with its own institutional identity, policy, approvals, EventLedger, runtime, scheduler, memory contracts and Mission Control. External projects are capability references or future adapters—not replacement cores. The strongest immediate opportunity is to improve the seams: durable workflow semantics, multi-agent evaluation, temporal knowledge, telemetry, data lineage and reproducible research.

This is a first verified shortlist, not a claim that every domain in the global mandate has been exhaustively researched. Repository existence/default branch/archive state and selected license files were checked through GitHub on the review date. Exact release pins, full dependency trees, CVEs, contributor health, optional-component licenses and complete test quality remain open unless explicitly stated.

## WI baseline to preserve
PR #25 contains an authenticated runtime, scheduler, MissionPlanDispatcher, EventLedger, budget ledger/reconciliation, Owner session controls, ContextRegistry, AgentMemory, AgentMailbox, governance, Mission Control, AQIL/paper research, venture templates, token-readiness/paper components and Virtual Headquarters. The candidate is not production-verified. Existing docs explicitly state dormant-by-default activation, zero-budget-first, no live trading/custody and Whetzy isolation. Preserve these as primary contracts.

## Candidate landscape

| Domain | Candidate | Verified repository/license observation | WI disposition |
|---|---|---|---|
| Stateful agent orchestration | [LangGraph](https://github.com/langchain-ai/langgraph) | Public, active, main; LICENSE is MIT | REFERENCE / EXPERIMENT adapter spike only |
| Typed agent/tool contracts | [Pydantic AI](https://github.com/pydantic/pydantic-ai) | Public, active, main; LICENSE is MIT | ADAPT ideas for typed boundary validation |
| Temporal knowledge graph | [Graphiti](https://github.com/getzep/graphiti) | Public, active, main; LICENSE is Apache-2.0 | EXPERIMENT behind Knowledge adapter |
| Knowledge graph pipelines | [Cognee](https://github.com/topoteretes/cognee) | Public, active, main; LICENSE is Apache-2.0 | EXPERIMENT; compare against current Knowledge Engine |
| Agent tracing/evaluation | [Langfuse](https://github.com/langfuse/langfuse) | Public, active, main; base tree MIT with separately licensed EE directories and third-party components | ADAPT observability concepts; license-scope review required |
| Durable execution | [Temporal](https://github.com/temporalio/temporal) | Public, active, main; LICENSE is MIT | REFERENCE / EXPERIMENT; likely operationally heavy for current local-first scale |
| Durable execution alternative | [Restate](https://github.com/restatedev/restate) | Public, active, main; LICENSE is BSL 1.1 with additional-use grant and change date/terms to verify | LEGAL_REVIEW_REQUIRED; no adoption decision |
| Local analytical database | [DuckDB](https://github.com/duckdb/duckdb) | Public, active, main; LICENSE is MIT | ADAPT candidate for offline analytical workloads; not OLTP/EventLedger replacement |
| Financial data/research platform | [OpenBB](https://github.com/openbb-org/OpenBB) | Canonical repository resolves to openbb-org/OpenBB, default branch develop; LICENSE is Apache-2.0 | ADAPT selected data connectors/UI concepts; provider/data licenses separate |
| Multi-agent successor framework | Microsoft Agent Framework | Exact repository `microsoft/agent-framework` returned 404 in this GitHub check | UNKNOWN; verify canonical repo/ownership before scoring |
| Role-based agent teams | CrewAI | Candidate from landscape; repo/release/license not yet directly audited in this pass | MONITOR |
| Model gateway | LiteLLM | Not yet source-audited in this pass | MONITOR |
| Agent memory | Mem0 | Not yet source-audited in this pass | MONITOR |
| Agent security/evals | Inspect AI, Promptfoo, DeepEval | Not yet source-audited in this pass | MONITOR |
| Financial research | Qlib, vectorbt, NautilusTrader, QuantLib, Riskfolio-Lib | Not yet source-audited in this pass | MONITOR |
| Data/lineage | Polars, Arrow, Parquet, dbt, OpenMetadata | Not yet source-audited in this pass | MONITOR |
| Blockchain intelligence | Blockscout, Subsquid, Ponder, Foundry, Slither | Not yet source-audited in this pass | MONITOR |
| Security/supply chain | OPA, Cedar, OpenBao, Sigstore, Syft, Grype, Trivy | Not yet source-audited in this pass | MONITOR |

## Key engineering conclusions
1. **Do not import an orchestrator yet.** WI already has a durable task runtime, queue, scheduler, mission dispatcher, Owner approval and recovery model. A framework adoption would duplicate control planes and create competing sources of truth. Extract adapter lessons from LangGraph/Pydantic AI, then benchmark only a narrowly scoped spike.
2. **Temporal knowledge is the strongest candidate for a future memory experiment.** Graphiti's time-aware graph model can complement provenance-first memory, but it must not replace the append-only EventLedger or approved-memory lifecycle. Cognee is a competing graph pipeline, not automatically a second required layer.
3. **Observability is a genuine gap candidate.** Langfuse offers a useful trace/evaluation reference, but the EE subtree license split and data-export implications must be reviewed. Prefer an OpenTelemetry-compatible internal event schema before selecting a backend.
4. **Durability must not create duplicate truth.** Temporal is a reference for durable orchestration and replay semantics; current SQLite/EventLedger contracts remain canonical until a measured scale/reliability case justifies a new engine.
5. **DuckDB is analytical, not transactional.** Use only for read-only analytical snapshots/Parquet workflows if measured workloads justify it. Never place authoritative Owner sessions, task leases, budgets or ledgers in DuckDB.
6. **Financial data access is not equivalent to open source.** OpenBB code license does not grant market-data redistribution rights or guarantee free endpoints. Provider terms, rate limits, point-in-time quality and retention must be assessed separately.
7. **BSL and mixed-license projects require component-level review.** Restate is not treated as permissive MIT/Apache; Langfuse base LICENSE does not mean every enterprise path has the same license.

## Hidden architectural opportunity
The highest-value differentiation is not a new swarm framework. It is an evidence-carrying institutional decision system: every important proposal has a typed claim set, source provenance, uncertainty, independent counter-review, policy decision, exact approval digest, execution receipt and post-outcome evaluation. WI's existing ledger, governance and artifact foundations make this more defensible than a generic agent crew.

## Not yet researched to completion
The full request's financial, blockchain, ERP/CRM, computer-use, UI, local inference and supply-chain domains still need primary-source inspection. No rankings are assigned to unverified candidates. Do not treat this shortlist as a full global market survey.

## Primary sources
- https://github.com/langchain-ai/langgraph
- https://github.com/pydantic/pydantic-ai
- https://github.com/getzep/graphiti
- https://github.com/topoteretes/cognee
- https://github.com/langfuse/langfuse
- https://github.com/temporalio/temporal
- https://github.com/restatedev/restate
- https://github.com/duckdb/duckdb
- https://github.com/openbb-org/OpenBB
- https://gravity.fast/blog/open-source-ai-agent-frameworks/
- https://langfuse.com/blog/2025-03-19-ai-agent-comparison

## Evidence limitations
This document records repository metadata and license-file excerpts inspected on 2026-11-29. It does not claim complete code-level reverse engineering, security audit, release compatibility, dependency SBOM, runtime benchmark or legal advice. Every adoption requires a pinned commit, full license/dependency scan, threat model, synthetic benchmark and FGT-approved integration plan.


## Discovery wave B — 2026-11-29
A second source-check wave added A2A, MCP Python SDK, OpenTelemetry Python, Inspect AI, Promptfoo, OPA, OpenBao, Polars, Blockscout, Foundry, Freqtrade, Qlib, LEAN, ERPNext and n8n. See `WI_GLOBAL_OPEN_SOURCE_DISCOVERY_WAVE_B_2026-11-29.md`.

Critical license observations: Blockscout uses a custom licence effective 2026-11-20; n8n uses a Sustainable Use License with separately licensed EE paths; Freqtrade and ERPNext use GPL-3.0; OpenBao uses MPL-2.0; Foundry publishes MIT and Apache-2.0 license files. These are not treated as permissive blanket approvals. Google A2A license remains UNKNOWN because the exact license file could not be retrieved. No candidate is installed or approved for production.
