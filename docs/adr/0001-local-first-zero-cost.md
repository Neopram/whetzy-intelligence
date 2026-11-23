# ADR-0001: Local-first, zero-cost-first
Status: Accepted as initial constraint. Date: 2026-11-24.

Context: limited hardware, no authorized operating budget and no confirmed recurring revenue. Free inference/tiers may be rate-limited or change.

Decision: use existing local tools/models first. Remote models only when explicitly free at time of use and compatible with data policies. Paid fallback prohibited. Start modular monolith with SQLite and bounded concurrency.

Consequences: no required recurring spend and lower complexity; throughput may be limited and work may queue during outages. Local backup/recovery matters. Revisit only after measured bottlenecks or actual collected cash justify a documented change and owner approval.