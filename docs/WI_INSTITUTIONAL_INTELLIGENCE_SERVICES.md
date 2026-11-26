# WI Institutional Intelligence Services — implementation contract

## Implemented foundations

### Institutional Intelligence Graph
Module: src/wi/institutional.py — InstitutionalGraph.

- Typed nodes and edges with stable IDs, compartment labels, source references, confidence and validity intervals.
- SQLite query projection; append-only ledger events record entity and relation creation.
- Neighbor queries return provenance-bearing relations.
- Corrections must be represented by new events/versions; do not overwrite the historical ledger.
- Graph projection is not yet a semantic search engine or an automated fact-reconciliation service.

### Decision Intelligence
Module: src/wi/institutional.py — DecisionJournal.

- Decisions retain options, evidence references and assumptions.
- Forecasts are timestamped and locked before an outcome exists.
- Outcomes require owner identity and evidence reference.
- Brier scores are calculated after resolution.
- Forecast scores are comparable only within appropriate decision classes and sample sizes; no universal agent-intelligence ranking is implied.

### Opportunity Radar
Module: src/wi/institutional.py — OpportunityRegistry.

- Records official source URL, capture timestamp, estimated direct cost, hidden costs, probability, risk, terms review and legal notes.
- Workflow: DISCOVERED → UNDER_REVIEW → OWNER_REVIEW → APPROVED / REJECTED / PARKED → VALIDATED.
- Only the configured owner can approve a proposal.
- Approval does not execute, submit, publish, register, purchase or contact anyone.
- No scanner or browser automation is included in this module.

### Corporate Digital Twin
Module: src/wi/digital_twin.py.

- Deterministic subscription unit-economics calculator with explicit assumptions and exclusions.
- Deterministic team-capacity calculator.
- No invented market data, hidden assumptions or stochastic forecasts.
- VAT, taxes, app-store cuts, acquisition costs and other excluded factors must be supplied separately before a scenario is treated as complete.

### Agent Succession Engine
Module: src/wi/succession.py.

- Critical roles, candidates, independent readiness evidence and owner-ratified succession.
- A candidate cannot assess their own readiness.
- Appointment never grants permissions; provisioning is a separate policy operation.

### JARVIS-inspired Director primitives
Module: src/wi/orchestration.py.

- Structured mission plans with dependency validation and deterministic topological ordering.
- Specialist routing requires verified skill evidence, runtime availability and a positive precheck from the deterministic policy engine.
- The router never grants permissions and does not call an LLM or execute tasks.

### Model Gateway
Module: src/wi/model_gateway.py; catalog: config/model_catalog.json.

- Provider-neutral candidate registry.
- Only enabled, available, terms-verified, quota-positive, zero-price models with adequate context, required capabilities and data-class permission are eligible.
- Benchmark quality/reliability dominate selection, with latency as a smaller tie-breaker.
- Empty catalog is intentional. WI must not assume a model has a free tier or silently fall back to paid use.
- Catalog facts are owner-maintained until a separately reviewed provider connector can verify current quota and terms.

## Tests
- tests/test_institutional.py
- tests/test_digital_twin.py
- tests/test_succession.py
- tests/test_model_gateway.py
- tests/test_orchestration.py

These tests are authored but must not be described as passing until CI has actually assigned a runner and completed the job.

## Remaining work
- Authentication and real policy-engine integration for every runtime and connector call.
- Durable scheduler, task execution adapters, retries, checkpoints, cancellation and crash recovery.
- Full event schemas and migration tests for graph, decisions, opportunities, scenarios, presence and succession.
- Temporal graph indexing, contradiction review, retention and privacy controls.
- Scenario distributions, sensitivity analysis and calibrated uncertainty.
- Provider-specific quota/terms verification without paid calls.
- Opportunity discovery connectors and isolated browsing sandbox.
- Agent runtime and authenticated presence events before movement is enabled.
- Owner Configuration Center with validated preview, audit history and rollback.
- Browser-level accessibility, visual regression and security tests.

### WI Merit & Achievement System
Module: src/wi/merit.py; rubric: config/merit_rubric.json.

- Independent, evidence-backed scoring across correctness, reproducibility, robustness, error detection, collaboration and efficiency.
- Self-assessment is prohibited; every dimension requires evidence and a sample size.
- Fabricated evidence, concealed failures, unauthorized actions or data tampering void recognition.
- Points and tiers are non-financial; they never grant clearance, permissions or authority.

### Autonomous Venture Foundry
Module: src/wi/venture.py.

- Problem thesis, evidence dossier, validation plan, sandbox prototype, independent review and owner decision.
- Initial pilot cost ceiling is strictly EUR 0.
- A prototype artifact is required before independent review; audit evidence is required before owner decision.
- Only the owner can approve a pilot. Approval does not incorporate a company, publish, contact customers, spend money or deploy.

### Durable Mission Task Scheduler
Module: src/wi/scheduler.py.

- Leases only tasks whose parent mission is QUEUED and has passed required approval.
- Atomic task claim, bounded lease, heartbeat, artifact-reference checkpoint, bounded retry, expired-lease recovery, independent acceptance and owner cancellation.
- Runtime generation is preserved in task events; secret-bearing payload keys are rejected.
- Scheduler is not an executor, authenticator or policy engine. Production workers must authenticate and pass deterministic policy checks before receiving task data or using tools.
