# WI Roadmap
A phase completes only after acceptance tests and independent audit.

| Phase | Scope | Exit condition |
|---|---|---|
| P00 | Read-only preflight | Verified machine, paths, repo separation, resources |
| P01 | Project conventions/ADRs | Architecture baseline and test strategy |
| P02 | Contracts/schemas | Mission, Task, Agent, Event, Evidence, Approval, Connector |
| P03 | Persistence | SQLite migrations, append-only events, backup/restore |
| P04 | Policy engine | Deny-by-default and negative tests |
| P05 | Mission engine | DAG, lifecycle, retry, cancellation, checkpoints |
| P06 | Model gateway | Free catalog verification, existing Ollama fallback, cost guard |
| P07 | Core agents | WI Director, Orchestrator, Auditor, Evolution Engineer, Security Guardian |
| P08 | Skills/evaluations | Versioned skills and reproducible evaluator |
| P09 | Connector framework | Mocks, scopes, timeouts, rate limits, redaction |
| P10 | GitHub read-only | Verified access and repo isolation |
| P11 | Railway/Cloudflare read-only | Service health/logs with minimum scopes |
| P12 | Mission Control | Owner Desk, agents, missions, real event stream, health |
| P13 | Whetzy Intelligence | Product, engineering, learning science, content, support |
| P14 | Growth/Creative | Research and campaigns prepared for approval |
| P15 | Finance/Capital | Cash/cost/reinvestment reports; no payments |
| P16 | Financial Research/Paper | Backtests and paper simulation with deterministic risk |
| P17 | Agent Society | Skills tree, academy, competitions, councils, elections |
| P18 | Agent Foundry | Propose, sandbox, evaluate, audit and approve agents |
| P19 | Operational hardening | Backups, recovery, incident drills, security tests |
| P20 | Expansion decision | Evidence-based case for hardware/workers/paid providers |

Gate: baseline tests → plan → bounded diff → executed tests → security/resource review → independent audit → evidence package → rollback plan → owner decision for external/high-risk actions. Independent docs/deterministic tests may parallelize; LLM concurrency stays within measured hardware/provider quotas.