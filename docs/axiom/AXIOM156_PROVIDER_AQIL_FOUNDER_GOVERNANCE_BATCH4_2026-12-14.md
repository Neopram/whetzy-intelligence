# AXIOM-156 — AQIL, Founder-Personal and provider governance attribution, batch 4

Date: 2026-12-14
Repository: Neopram/whetzy-intelligence
Branch: execution/wi-code-config-closure-2026-12-04
Reviewed HEAD: e186fc4c224405dc6e29d120102f35361a2274cc
Scanner evidence: workflow 49333256187, artifact 16778336903.

## Scope and candidate reconciliation

Ten modules reviewed: AQIL experiment registry, research pipeline, paper portfolio and risk governance; Founder portfolio snapshots and reconciliation; ExternalProviderRegistry; Whetzy GitHub reader; provider adapters; and provider readiness.

| Candidate family | Candidates | Manual disposition |
|---|---:|---|
| SQLite connection callsites | 7 | Service constructors/factories; not runtime connection count |
| SQL write tokens | 34 | Seven UPDATE tokens belong to trigger DDL; 27 actual domain mutations |
| Schema/DDL | 10 | Domain tables and immutability triggers |
| Transaction boundaries | 14 | Reviewed against service-level authorization and local events |
| Filesystem mutation tokens | 25 | Three real directory creations; 22 string/date normalization false positives |
| SQLite ATTACH/DETACH | 1 | Founder-Personal attaches WI-OPS authority |
| Thread construction | 1 | Provider cancellation watcher; start is confirmed manually in source |

The scanner parsed 174 Python files and scanned nine PowerShell files with zero parse errors. Counts are static candidates, not unique logical operations or evidence that a task/process is installed or running.

## AQIL governance and simulation

All four services use the AQIL main database and transaction-bound WI-OPS authority. Their local event/receipt tables are append-only but are not EventLedger.

- Experiment registry: preregistration creates a hashed immutable manifest with status PREREGISTERED_NOT_EXECUTED, holdout NOT_ACCESSED, data rights NOT_INDEPENDENTLY_VERIFIED and research execution DISABLED.
- Research pipeline: run plans are BLOCKED_NOT_EXECUTED_DATA_RIGHTS_UNVERIFIED. The plan records walk-forward folds, purge/embargo, source cutoff and statistical controls, but execute_run returns executed=false and execution_enabled=false. Holdout access remains NOT_ACCESSED.
- Paper portfolio: portfolio is PAPER_ONLY; market snapshots are UNVERIFIED_SIMULATION_INPUT; simulated orders/fills are paper records; live execution and wallet custody remain disabled.
- Risk governance: independent internal reviewers must hold qualified QA/security/model-risk/research departments. Legal-rights review is explicitly prohibited for internal agents. Owner decisions can stop, defer, remediate or recommend external review, but cannot override a risk veto. External legal clearance and external security audit remain NOT_PROVIDED; promotion is NOT_AUTHORIZED.

These are governance and simulation records, not evidence of live research, data rights, market access, trading or investment execution.

## Founder-Personal stores

RuntimeHost creates a separate Founder-Personal database at founder_personal/founder_personal.sqlite3 and a dedicated artifact root at founder_personal/artifacts. The services attach WI-OPS as wi_owner_auth for Owner verification while keeping personal data in the Founder database. They reject database identity mismatch and use the same Owner authority instance.

Snapshot and reconciliation artifacts are encrypted through the personal vault. If vault protection is not ready, the services return DISABLED_NO_APPROVED_ENCRYPTION_PROVIDER and forbid plaintext fallback. Snapshot rows and reconciliation receipts use local immutable event tables; the encrypted artifact vault also records its own EventLedger artifact events. The receipt-to-ledger crosswalk should be documented.

Snapshot data is bounded, pseudonymizes account identifiers, uses a restricted data class and denies agent access. Reconciliation preserves UNKNOWN and DISPUTED values, reports ownership/valuation/tax/FX as unverified or unassessed, and labels independent reconciliation NOT_PERFORMED. No personal portfolio data was read or written.

## ExternalProviderRegistry

Provider dossiers and capability changes are stored in WI-OPS with a local append-only external_provider_events stream. Owner registration, qualified independent review and Owner approval are separate transactions. Reviewer identity must come from an internal runtime session in a qualified department; conflicted reviewers cannot approve.

Even after Owner approval, the state is OWNER_APPROVED_NOT_AUTHORIZED. Provider activation remains DISABLED; runtime access, job authority and payment rights remain DENIED. The registry does not instantiate an external adapter or perform provider work. This local event stream is not EventLedger's hash chain; the authoritative event crosswalk should be explicit.

## Whetzy GitHub read adapter

The GitHub App token provider is explicit and lazy: it does not request an installation token until get_read_only_credential is called. It is restricted to the Whetzy repository, a single repository installation token, contents:read and metadata:read permissions, a short-lived cached credential and no redirects.

The read adapter requires an explicit governance authorization, full commit SHA, narrow source path prefixes and bounded file size. It scans returned content for secrets and personal data. It appends a Whetzy source-read event to EventLedger; if audit cannot be committed, content is withheld. Returned content is marked untrusted, license/prompt-injection status not assessed, and model_ingestion_allowed=false.

RuntimeHost constructs the reader only when both the governance gateway and GitHub client exist. The GitHub App configuration remains disabled and NOT_CONFIGURED; no token or network request was made.

## Provider adapters and actual runtime quota path

The OpenAI-compatible adapters use fixed provider endpoints, PUBLIC-only data, prohibited redirects, bounded response sizes and a cancellation watcher that is stopped and joined in finally. Tavily is also PUBLIC-only and has a per-instance in-memory daily counter; that counter resets on adapter recreation/restart. The research provider catalog remains disabled. Provider readiness is configuration-only and performs no network, connectivity, quota, price or benchmark probe.

The model catalog currently contains three disabled/unavailable entries: OpenRouter/NVIDIA and Google Gemini have zero free quota and terms not verified; Ollama Local is disabled/unavailable with no positive verified quota. The research provider catalog lists Tavily as DISABLED_UNTIL_OWNER_SETUP. RuntimeHost builds adapters only for explicitly enabled, available, zero-priced, terms-verified entries with positive free quota. Agent execution readiness requires a nonempty adapter map. The reviewed configuration does not activate model providers.

The tracked runtime path is AgentRuntime, not UniversalModelOrchestrator. AgentRuntime reserves ResourceBudgetLedger units and increments a persistent provider_daily_usage counter before adapter invocation; preflight failures attempt to release the budget and decrement the counter. Provider invocation is treated conservatively if the outcome is uncertain.

UniversalModelOrchestrator, QuotaManager and InferenceUsageLedger have no tracked constructor/composition path. They are not active runtime quota controls. Actual daily request enforcement is implemented in AgentRuntime; per-token invoice/cost metering is not demonstrated by this source path.

### W01-F067 — HIGH, conditional on provider activation — Runtime-session check is not the final operation before model invocation

In AgentRuntime, after budget and daily-quota reservation, the code calls _validate_task_skill_evidence (which verifies the runtime session), then _revalidate_context_records and _make_context_manifest, and then invokes adapter.generate. There is no additional sessions.verify between context/manifest work and provider invocation.

If the Owner revokes the runtime session while context revalidation or manifest construction is in progress, the provider call could still occur under the earlier verification. This is a source-order finding, not a runtime-confirmed exploit. The model catalog is currently disabled and no provider adapter is configured, so the path is dormant under the reviewed configuration.

The intended fix is a final live-session verification immediately after context/manifest revalidation and immediately before adapter.generate, while preserving the existing post-call revocation checks. This audit tranche does not modify application code.

## Event-stream and metering crosswalk

AQIL domain events, Founder-Personal receipt events and ExternalProviderRegistry events use their own append-only local tables rather than a single EventLedger chain. These are not automatically defects, but the Owner governance model must identify which stream is authoritative, how it is cross-referenced and how each physical database is exported and backed up.

Provider daily request counts and ResourceBudgetLedger units are current controls. Per-token usage, provider invoice reconciliation and external cost evidence remain separate open requirements. The uncomposed InferenceUsageLedger must not be reported as active metering.

## Deferred regressions and safety

Eleven static source-contract tests were added in tests/test_provider_aqil_founder_governance_batch4_contract.py. All eleven are AUTHORED / NOT_RUN. No application source changed. No provider, GitHub token, network request, model call, experiment, paper order, Founder snapshot, backup or external-provider execution occurred.

## Mandatory continuation

1. Owner review W01-F067 and add a final runtime-session verification at the true provider-call boundary.
2. Define evidence crosswalks for AQIL, Founder-Personal and ExternalProviderRegistry local event streams, including their separate physical DBs and export/backup roots.
3. Decide whether UniversalModelOrchestrator is retired or composed; do not treat QuotaManager/InferenceUsageLedger as active until a tracked constructor path exists.
4. Add per-token/provider invoice metering only after a real provider path is approved; preserve ResourceBudgetLedger and provider_daily_usage as separate current controls.
5. Keep all model/research/provider/GitHub App catalogs disabled until Owner setup, zero-budget checks and fresh terms/quota evidence are complete.

Registry remains PARTIAL_STATIC_DISCOVERY, complete=false, quiescence_implementation_present=false, activation_allowed=false, execution_performed=false.
