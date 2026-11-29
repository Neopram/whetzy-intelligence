# WI External Project Security Review — 2026-11-29

## Status
No candidate has passed a full security audit. The current pass is repository identity/license discovery only. No external source was executed, installed or granted credentials.

## Required threat model
- Malicious README, issue, workflow, prompt, dataset or model output (prompt injection and instruction smuggling).
- Supply-chain compromise, typosquatting, maintainer account compromise, dependency confusion and release-tag movement.
- Arbitrary code execution through tools, plugins, browser/computer-use and workflow expressions.
- Secret exfiltration via logs, telemetry, traces, crash dumps, model prompts or remote APIs.
- Cross-compartment leakage between Founder Personal, WI Institutional and Whetzy.
- Unsafe retry/replay, duplicate side effects, race conditions, stale authorization and split-brain control planes.
- Data poisoning, retrieval poisoning, compromised memory and correlated model hallucinations.
- Resource exhaustion, cost escalation, unbounded recursion and queue starvation.

## Minimum controls before any experiment
1. Exact source SHA and release pin; verify signatures/provenance where available.
2. Full SBOM, dependency/license scan, vulnerability/advisory review and static source inspection.
3. Disposable isolated environment, no secrets, synthetic data, deny-by-default egress and resource/time limits.
4. Explicit tool registry, capability-scoped tokens, file/network allowlists and approval gates.
5. Trace redaction and retention policy; do not export sensitive prompts by default.
6. Test replay, revocation races, malformed payloads, prompt injection, timeout ambiguity and process interruption.
7. Adapter boundary with schema validation, kill switch, rollback and evidence ledger.
8. Independent reviewer and FGT approval before shadow or live integration.

## Candidate-specific cautions
- LangGraph/Temporal: retries and resumable workflows must not replay non-idempotent external actions.
- Pydantic AI: typed schemas validate structure, not truth, authorization or provenance.
- Graphiti/Cognee: graph ingestion can persist malicious or false claims; memory approval and source lineage remain WI-controlled.
- Langfuse: traces may capture secrets or confidential prompts; review EE license and retention.
- Restate: source-available license requires legal review in addition to security review.
- DuckDB: extension loading and file access must be constrained; analytics database is not an authorization boundary.
- OpenBB: connectors may transmit queries to third-party providers; provider terms, credentials and data retention require separate approval.

## Decision
All candidates remain non-installed. The first recommended experiment is offline/synthetic only. No project is cleared for production, live financial use, custody, Whetzy access or automatic agent tool execution.


## Wave B candidate-specific security notes
- A2A/MCP: protocol messages are untrusted; authenticate each peer and tool call using WI principals and compartments. Protocol conformance does not confer authority.
- OpenTelemetry: redact tokens, private context and customer data before exporting traces; bound retention and access.
- Inspect AI/Promptfoo: evaluation fixtures and prompt payloads can contain adversarial instructions; run offline with synthetic data.
- OPA: policy bundle integrity and fail-closed behavior matter; OPA cannot become a second source of WI permissions.
- OpenBao: secret access must be short-lived and scoped; never place raw secret material in model context or traces.
- Polars/Qlib/LEAN: research pipelines require dataset lineage, point-in-time controls, leakage tests and resource bounds.
- Foundry: run compiler/test tools in disposable sandboxes; never expose signing keys or production RPC credentials.
- Blockscout: custom license is a legal gate; remote RPC/indexer data remains untrusted and may be incomplete.
- Freqtrade/ERPNext/n8n: license restrictions are separate from security; avoid executing their workflow/plugin ecosystems with broad credentials.
