# WI Architecture

Start as a modular monolith, not microservices. Target local Windows and constrained hardware.

Layers: Mission Control UI; local application/API; mission orchestration; agent runtime; model/skill gateway; connector gateway; Whetzy and Financial bounded contexts; SQLite persistence; observability; security/policy.

Initial candidates: Python 3.12, SQLite/FTS5, Ollama, OpenCode, pytest. Add web framework/UI dependencies only after a small compatibility and resource spike. Record license, maintenance, resource cost and fallback.

Whetzy domain: product, engineering, learning science, content, UX, marketing, growth and operations. Financial domain: market research, experiments, backtests, paper portfolio and risk simulation. Shared infrastructure may provide generic orchestration, model routing, audit and UI; cross-domain access is purpose-limited.

Persist migrations from schema v1. Core records: agents/versions, roles, skills/assessments, missions/tasks/dependencies, events/tool calls/approvals, artifacts/sources/evaluations, connectors/grants, councils/proposals/votes, budgets/resource samples.

Mission lifecycle: DRAFT -> PLANNED -> AWAITING_APPROVAL -> QUEUED -> RUNNING -> BLOCKED/AWAITING_REVIEW -> COMPLETED/FAILED/CANCELLED. Events are append-only, timestamped UTC, correlated and redacted.

Agents request model capability classes, not vendors. Route by availability, cost, context, latency, quality and data sensitivity; fail closed when no permitted model exists. UI state comes from persisted events/health probes; progress derives from acceptance criteria.

Upgrade SQLite to PostgreSQL, local process to worker pool, or local UI to hosted only after measured need, security review and owner approval.
