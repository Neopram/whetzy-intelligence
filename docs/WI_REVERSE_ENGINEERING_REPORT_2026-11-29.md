# WI External Project Reverse-Engineering Report — 2026-11-29

## Scope and status
This is a scoped first-pass report. Repository metadata, canonical identity/default branch/archive state and selected top-level LICENSE files were inspected for nine candidate repositories. It is not a full code-level reverse engineering report and does not claim that their tests, runtime, recovery, dependency graph or security controls were validated.

## Findings by architecture family

### Stateful agent orchestration — LangGraph
Repository: https://github.com/langchain-ai/langgraph  
License observed: MIT.  
Architectural lesson: explicit graph state, checkpointing and resumable execution can be useful patterns for multi-step agent work.  
WI decision: REFERENCE only. WI already has MissionStore, TaskScheduler, MissionPlanDispatcher, AgentRuntime and EventLedger. Introducing a second orchestration authority would fragment task state and approvals. A later adapter spike must compare recovery semantics using synthetic tasks.

### Typed agent boundaries — Pydantic AI
Repository: https://github.com/pydantic/pydantic-ai  
License observed: MIT.  
Architectural lesson: typed inputs/outputs and validation at tool/model boundaries.  
WI decision: ADAPT patterns only after mapping current Python contracts. No framework-wide adoption.

### Temporal graph memory — Graphiti
Repository: https://github.com/getzep/graphiti  
License observed: Apache-2.0.  
Architectural lesson: temporal entity/relationship history can improve institutional context and correction handling.  
WI decision: EXPERIMENT against synthetic facts and source provenance. The graph must remain a rebuildable projection, not the EventLedger or approved-memory source of truth.

### Graph construction/memory — Cognee
Repository: https://github.com/topoteretes/cognee  
License observed: Apache-2.0.  
Architectural lesson: ingestion and knowledge graph pipelines may simplify entity-to-context extraction.  
WI decision: EXPERIMENT as an alternative to Graphiti, not an additional mandatory layer. Compare recall, provenance, correction, deletion/retention, and resource footprint.

### Agent observability — Langfuse
Repository: https://github.com/langfuse/langfuse  
License observed: MIT base tree with separately licensed EE paths and third-party components.  
Architectural lesson: traceable model/tool calls and evaluations are important for debugging and model comparisons.  
WI decision: ADAPT telemetry schema concepts; review the full license tree and data retention/privacy boundaries before any self-hosting or integration.

### Durable execution — Temporal
Repository: https://github.com/temporalio/temporal  
License observed: MIT.  
Architectural lesson: durable workflow history and recovery are strong reference patterns.  
WI decision: REFERENCE. Do not add a cluster/service until measurable durability requirements exceed the current SQLite runtime's viable scope.

### Durable execution — Restate
Repository: https://github.com/restatedev/restate  
License observed: BUSL-1.1 with additional-use grant.  
Architectural lesson: durable service execution and stateful handlers.  
WI decision: LEGAL_REVIEW_REQUIRED; no integration or commercial-use conclusion.

### Analytical SQL — DuckDB
Repository: https://github.com/duckdb/duckdb  
License observed: MIT.  
Architectural lesson: local analytical queries over columnar files can complement SQLite transactional records.  
WI decision: ADAPT for offline analytics only. Never use as authority for sessions, budgets, tasks or EventLedger.

### Financial research platform — OpenBB
Repository: https://github.com/openbb-org/OpenBB  
License observed: Apache-2.0.  
Architectural lesson: modular financial data/research interfaces and provider adapters.  
WI decision: ADAPT selected interfaces behind a provider-neutral adapter. Open-source code does not grant market-data rights or redistribution rights.

## Common integration lessons
- Separate orchestration from authority; agent frameworks must never decide permissions.
- Separate memory projections from canonical event history.
- Record model/tool traces with provenance and privacy-aware retention.
- Durable retries require idempotency and reconciliation; framework retry defaults are not automatically safe for WI.
- Data providers and financial endpoints have independent contractual rights, rate limits and data quality limitations.
- Keep one identity, task, approval, budget and ledger control plane.

## Required next reverse-engineering pass
For every shortlisted candidate: pin a release and commit; map entry points, persistence, schemas, API, worker lifecycle, retry/replay, auth, telemetry, tests, security advisories, SBOM, dependency licenses and operational footprint. Run only in a disposable sandbox with synthetic data after static review. No external code was executed during this report.


## Wave B architecture references
- **A2A / MCP:** useful inter-agent and tool interoperability boundaries. They do not provide WI's identity, C0–C5 clearance, approval or audit guarantees.
- **OpenTelemetry:** a neutral trace context standard can correlate mission, agent, tool, artifact and ledger references. Adopt the schema/propagation pattern before selecting a backend.
- **Inspect AI / Promptfoo:** evaluation harnesses can support model, prompt and tool regression; build synthetic, deterministic tests and preserve failure cases.
- **OPA:** useful policy evaluation engine, but WI's constitutional policy and Owner authority must remain canonical.
- **OpenBao:** reference for secrets management; key rotation uncertainty and owner reconciliation remain WI-specific requirements.
- **Polars / Qlib / LEAN:** potential local quant/data stack components; require reproducible datasets and leakage controls, not blind import.
- **Foundry:** contract build/test tools; sandbox-only, no signing or mainnet credentials.
- **Blockscout:** blockchain explorer reference, but custom licence v1.1 is a legal blocker pending review.
- **Freqtrade / ERPNext / n8n:** feature-rich reference systems with GPL or Sustainable Use restrictions; do not wholesale adopt them into WI.
