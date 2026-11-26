# WI Owner Activation Runbook

This repository is prepared for a staged local-first activation. No secret or provider is enabled by this document.

## 1. Configure the Founder Direct Line
Generate a random token locally:
```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```
Set it only in the machine/session that runs WI:
```powershell
$env:WI_OWNER_ACCESS_TOKEN = "<paste-generated-token>"
$env:WI_OWNER_ID = "FGT"
$env:PYTHONPATH = "src"
python -m wi.mission_control --host 127.0.0.1 --port 8765
```
Open `http://127.0.0.1:8765`. Paste the token into Founder Direct Line. The UI keeps it only in page memory and clears the password field after authentication. Restarting the server requires a new browser authentication.

FGT is the canonical default Owner identity. An explicit WI_OWNER_ID override is retained for controlled migration/compatibility only; do not use a different value in a new installation. Historical ledger actor IDs are immutable evidence and are not rewritten by this change.\n\nThe token must be at least 32 characters. Do not put it in Git, issue comments, screenshots, task payloads, browser storage or chat transcripts. This first release only queues messages to registered profiles. Agent replies and active worker sessions are not enabled until the authenticated agent inbox/runtime host is integrated.

## 2. Optional free model provider
- Gemini API: create an AI Studio key, review free-tier data use, set `WI_GEMINI_API_KEY`. Google's current free-tier terms state submitted content may be used to improve products. Public data only.
- Ollama: install locally, pull a model, run its default loopback service. WI adapter uses only `127.0.0.1:11434`; no key or cloud provider required.
- GroqCloud / OpenRouter: configure only if the account's free quota, privacy and terms are verified.

No model candidate is enabled automatically. Update the model catalog only after confirming exact model ID, quota, privacy/terms and WI benchmark results. Never enable paid fallback.

## 3. Public web research
Tavily currently advertises 1,000 free credits/month with no credit card required. Create an account, review current terms, then set `WI_TAVILY_API_KEY` in the local host environment. The adapter only accepts public queries, limits results and applies a bounded in-process daily request ceiling. The API credential is never committed.

Research provider catalog status must remain disabled until you verify your account quota and explicitly enable it. Do not send personal, customer, financial-account, private Whetzy or confidential WI data.

## 4. Local data and privacy
- Mission Control binds to loopback only.
- No external connector is enabled merely by setting a key.
- Research source allowlist remains empty until terms, robots, license and security checks are complete.
- Do not put secrets into mission/task payloads.
- Keep the SQLite data directory backed up and access-controlled.

## 5. Wallet and trading
No wallet is connected. Never enter a seed phrase or private key into WI. Wallet connectivity is planned as read-only and non-custodial; owner signs each transaction. Live execution, HFT and automated trading remain disabled pending separate security, regulatory and scientific validation.

## 6. CI and final integration
All PRs remain open. The owner should not merge until the full test suite runs on a functioning runner, dependency order is verified, all PR diffs are reviewed, security issues are resolved and backups/restore are tested. Do not bypass CI.

## 7. Explicit agent runtime (not started by Mission Control)
1. Generate a separate runtime signing secret: `python -c "import secrets; print(secrets.token_hex(32))"`.
2. Set `WI_RUNTIME_SESSION_SECRET` in the local process environment. Do not reuse the Owner access token.
3. Initialize the roster into the local database with `bootstrap_agents(database, ledger)` from `wi.bootstrap` if profiles have not yet been registered. Populate `config/runtime_principals.json` only after an independent Academy assessment is recorded for every granted skill (score at least 0.80, sample size at least 3, evaluator different from learner).
4. Each principal must match a registered profile's assigned runtime version and department. Add only known skills and departments. Include a traceable Owner approval reference for the grant.
5. Enable only a small pilot group first. The host factory refuses an empty manifest, missing credentials, missing assessment evidence or missing free model adapter.
6. Run `build_runtime_host` from an explicitly started local host. The factory returns `PREPARED_NOT_STARTED`; it does not launch worker loops. For continuous operation, pass the returned trusted-host `session_issuer` to `WorkerSupervisor` so each task receives a fresh short-lived session; do not reuse the static `session_tokens` indefinitely. Start the WorkerSupervisor only after separate review of provider, task and tool permissions.

Example preparation call:
```python
from wi.runtime_host import build_runtime_host
host = build_runtime_host(root='.', database='.wi-data/wi.sqlite3')
print(host['status'], host['agent_ids'], host['model_adapters'])
```

The manifest is intentionally empty. Registered profiles are not active agents. The worker supervisor is a separate primitive and must be started by the operator.
