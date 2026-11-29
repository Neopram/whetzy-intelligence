# WI Executive Activation Order — 2026-11-29

**Issuing authority:** Founder / Owner (FGT)  
**Repository:** `Neopram/whetzy-intelligence`  
**Canonical release vehicle:** PR #25 — `integration/wi-single-release-2026-11-28` → `main`  
**Scope:** Whetzy Intelligence only. Whetzy remains an independent business and security compartment.  
**Status:** ISSUED / AUTHORIZATION RECORDED / EXECUTION PARTIALLY BLOCKED BY TECHNICAL PREREQUISITES.

## 1. Executive direction

FGT has explicitly ordered WI to proceed toward integration, controlled runtime/worker activation, provider activation, financial-intelligence services, and a single release/deployment. The demonstrations are deferred until the end of the implementation and activation sequence.

This order supersedes earlier statements that FGT approval itself was still pending. It does **not** waive security, privacy, licensing, data-rights, reliability, deployment-topology, exact-target, or per-action financial safeguards. An authorization is not evidence that an unprovisioned service is operational.

## 2. Authorized execution scope

1. Continue all code, audit, integration and documentation work on the canonical PR #25 line. Preserve history and existing architecture; do not create a replacement WI.
2. Resolve integration divergence and prepare PR #25 for final merge. Merge only the reviewed, exact candidate; do not rewrite or force-push unrelated history.
3. Prepare one deployment of the canonical release to a private, durable, access-controlled target. No public exposure of the loopback-only Mission Control prototype.
4. Start bounded runtime workers and operations loops only after valid host provisioning, Owner authority, registered agent profiles, independent skill evidence, explicit runtime principal grants, a separate runtime signing secret, and verified model adapters are present.
5. Enable only providers whose exact terms, privacy/retention, quota, cost and data-class constraints have current evidence. Zero-cost-first remains in force; no paid fallback or surprise spend.
6. Activate financial intelligence for accounting, reconciliation, public-data research, backtesting, paper portfolios and simulations as their existing authorization contracts permit.
7. Preserve the separation between Whetzy, institutional operations and founder-personal financial data.

## 3. Actions that remain individually Owner-controlled

This order does not delegate or authorize autonomous execution of:
- payments, transfers, withdrawals or movement of funds;
- wallet custody, seed phrases, private-key storage or agent signing;
- live trading, position opening, token issuance, minting or smart-contract execution;
- external publication, customer contact, contracts or paid procurement;
- any action outside its exact approved department, data class, budget, risk and expiry scope.

The default remains research/paper-only. The Owner must approve each consequential financial or irreversible external action. A provider credential or service connection does not confer transaction authority.

## 4. Immediate prerequisites and fail-closed requirements

- **Runtime:** `config/runtime_principals.json` is empty. The host requires enabled principals matching registered profiles, assigned runtime versions, independent skill assessments (score ≥0.80, sample ≥3, evaluator different from learner), clearance/compartment grants, Owner approval references and `WI_RUNTIME_SESSION_SECRET`. No principal or secret may be fabricated.
- **Model providers:** the catalog candidates are disabled; quota, terms and benchmark evidence are absent or stale. Ollama requires installation and a pulled local model on the actual WI host. Cloud model credentials must be entered only into that host's secret manager. The read-only Owner status route now returns evidence/freshness blockers at GET /api/providers/status; it does not connect or activate a model.
- **Provider preflight:** GET /api/providers/status and GET /api/research/providers/status now report whether configuration and current evidence are sufficient for Owner activation review. They expose only credential presence, never secret values, and explicitly do not probe network or account connectivity. See docs/WI_PROVIDER_ACTIVATION_PREFLIGHT_2026-11-29.md.
- **Research provider:** Tavily remains disabled and requires `WI_TAVILY_API_KEY`, current account/quota/terms review and public-only use. The key must never be committed or pasted into chat.
- **Financial connectivity:** wallet manifest is disabled/read-only design only; no chain, token or account allowlists or live adapters are configured. Read-only research and paper simulation are distinct from custody or execution.
- **Deployment:** Mission Control enforces loopback binding. A remote deployment requires a documented private access topology, TLS, secure secret management, persistent SQLite storage/backup, trusted-origin and CSRF controls, rate limits, secure headers, monitoring, recovery and a reviewed threat model.
- **Target host:** Vercel currently has no WI project connected. Railway deployment/worker control requires the Railway workspace connection and project selection. No cloud target may be guessed or silently created under an unknown account/team.

## 5. Release controls

The prior release gates remain active: clean exact-SHA checkout and verifier, complete Python/Node tests, browser E2E, migration/concurrency/recovery/backup/restore checks, independent security/privacy/financial/research review, rollback plan, exact merged SHA and post-deployment checks. The user has supplied the explicit FGT authorization; the remaining technical and operational evidence is not waived by that approval.

The canonical PR remains Draft until those gates are evidenced. No production deploy may expose the current loopback application publicly.

## 6. Execution ledger — 2026-11-29

| Item | Observed state |
|---|---|
| FGT executive authorization | RECEIVED |
| PR/main divergence | RESOLVED by merge commit `843265b650a007be5cfaeb44578bb365d2a76cc1` with parents PR head `11203855ab9fe5565c55f5c45d7ffbad0109ff8a` and main `9365ade014114d50c90f57c3048faf9779199f9d` |
| PR #25 mergeability | GitHub reported `clean` / mergeable=true after ancestry sync |
| PR #25 merged into main | NO |
| Exact-head test / CI evidence | NOT AVAILABLE; no Actions workflow runs returned; local clone attempt blocked because this execution environment cannot resolve github.com |
| Workers / runtime principals | NOT STARTED; no enabled principals, local host process or runtime signing secret available |
| Model provider activation | NOT STARTED; all catalog entries disabled and terms/quota/benchmark evidence missing |
| Tavily activation | NOT STARTED; credential and current Owner verification absent |
| Wallet/live financial execution | DISABLED; research/paper mode only |
| Vercel deployment | NO PROJECT CONNECTED |
| Railway deployment | CONNECTION REQUIRED; account not yet connected |
| Public deployment | BLOCKED by loopback-only topology and absent private deployment design |
| Demonstrations | DEFERRED per FGT instruction |

## 7. Immediate next sequence

1. Continue code and documentation consolidation on PR #25; inspect and close only evidence-backed blockers.
2. Connect Railway to establish the actual project/team and persistent private runtime target; do not expose Mission Control publicly.
3. Provision the private host, persistent data volume, backup/restore and secrets through the Owner's own provider console/secret manager.
4. Read the Owner-only provider preflight endpoints; remediate every evidence blocker and verify terms, quota, benchmark and host credential/local-host evidence from the actual account/host.
5. Qualify a small agent pilot and a free/local model; then start only bounded worker scopes.
6. Enable public research only after provider terms/quota and secret prerequisites are satisfied.
7. Retain all financial activity in accounting/research/paper mode until separate live-execution review and per-action Owner approval.
8. Complete exact-SHA tests/security gates, then merge and perform one controlled deployment.
9. Conduct the requested demonstrations last, using the deployed SHA and auditable evidence.

**No activation is claimed merely because this order was issued.** The state ledger above is authoritative until updated with concrete provider/runtime/deployment evidence.
