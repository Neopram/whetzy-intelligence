# ADR 0008: Institutional intelligence as evidence-backed core services

Status: Accepted for incremental implementation.

## Context
WI's institutional graph, decision journal, succession, digital twin, opportunity radar and model routing must accumulate durable evidence without depending on paid cloud services or one model provider.

## Decision
- Use the append-only event ledger as historical audit source and SQLite as the local query projection.
- Give each subsystem explicit schemas and provenance references.
- Require pre-outcome forecasts before calibration scores are computed.
- Keep opportunity approval separate from execution.
- Keep succession readiness separate from role appointment and runtime permissions.
- Make model routing zero-cost-first, data-class-aware and evidence-benchmarked; no paid fallback.
- Keep the Director planner separate from policy authorization and task execution.

## Consequences
WI can begin accumulating institutional evidence locally. The services are primitives, not yet a complete autonomous runtime, external research scanner, graph UI or production decision-support system. All future connectors must preserve these boundaries.
