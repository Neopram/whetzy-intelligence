# WI Architecture

Owner → WI Director/Owner Desk → Mission API → Orchestrator → bounded Agent Runtime. Orchestrator dispatches to Whetzy Council, Financial Council, Independent Auditor and Evolution Engine. Policy Engine, Approval Service, Resource Guard and Kill Switch constrain operations. Model Gateway selects eligible free OpenCode model or existing Ollama model. Connector Gateway exposes approved integrations. SQLite, knowledge store, append-only events and evidence store persist state. Mission Control renders records.

## Boundaries
- Core: config, IDs, clocks, lifecycle, errors; no external actions.
- Mission Engine: schemas, DAGs, state transitions, outcomes.
- Orchestrator: planning/delegation; bounded input/output/tools/time/resources.
- Agent Runtime: role manifests and skills; policy decides tool access.
- Model Gateway: capability routing; never paid fallback.
- Connector Gateway: scopes, timeouts, retries, mocks, audit events.
- Memory: provenance, source time, confidence, approval and freshness.
- Event Store: append-only; corrections reference prior events.
- Evidence Store: artifacts, hashes, task refs, test command, exit code, reviewer.
- Policy Engine: deterministic authorization.
- Approval Service: approval binds to exact payload; changed payload invalidates.
- Audit Service: read-only review and severity-ranked findings.
- Evolution Service: sandbox proposals only.

## Failures
Model unavailable: queue/local fallback, never paid. Connector unavailable: mark stale. Policy unavailable: deny writes. Approval unavailable: pause risky action. DB unavailable: stop new missions. Kill switch: stop dispatch and connector writes. Resource pressure: pause inference and alert.

Start modular monolith; split only for measured need.