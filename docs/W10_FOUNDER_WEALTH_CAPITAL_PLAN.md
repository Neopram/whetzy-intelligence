# W10 — Founder Wealth & Capital Intelligence
## Implementation plan — 2026-11-25

**Status:** PLANNED — implementation not started
**Dependency:** W9 Token Readiness sequencing closure; W9 remains unaccepted.
**Owner:** FGT / Founder
**Budget:** EUR 0 new spend
**Repository boundary:** WI repository only. Whetzy and Founder personal accounts remain outside WI access.
**Baseline:** `docs/W10_FOUNDER_WEALTH_CAPITAL_BASELINE_AUDIT.md`

## Objective

Deliver two independent, evidence-led intelligence workstreams:

1. **Founder Personal-Portfolio Intelligence** — a private, Owner-controlled and initially manual/read-only portfolio record with exposure, concentration, liquidity and scenario analysis. It is not a brokerage, custodian, tax adviser or trading agent.
2. **Institutional Capital Intelligence (AQIL)** — a reproducible research institution for licensed/public data, preregistered hypotheses, robust statistics, backtests, hypothetical portfolios and paper execution.

The workstreams must remain technically, legally, financially and permissionally separate. A shared UI may display two separate status summaries; it must never combine underlying account records, holdings, ledgers or capital.

## Sequencing

### W10.1 — Dual-compartment constitution and authority
Define `FOUNDER_PERSONAL` and `WI_INSTITUTIONAL_RESEARCH` data classes, storage boundaries, identity, Owner-only access, retention, export and deletion semantics. No agent principal receives personal-portfolio access. Founder personal data cannot be copied to shared memory, model prompts, ordinary logs or the WI operating ledger. Add explicit default-deny policies and threat model.

### W10.2 — Personal portfolio intake and immutable snapshots
Support Owner-entered or Owner-uploaded snapshots only, without broker/wallet connectors. Bind each source to a content hash, capture time, source/as-of time, currency, account pseudonym, data classification and import manifest. Reject unsupported fields and preserve raw-source provenance in restricted storage. No automatic account discovery.

### W10.3 — Personal position and cash reconciliation
Model positions, cash, liabilities, fees, corporate actions and cost-basis status as distinct records. Preserve original currency and source units. Distinguish source-reported, manually entered, derived, stale, disputed and reconciled values. Missing cost basis, FX, ownership, tax lot, fees or liability evidence remains UNKNOWN/UNASSESSED; never fill gaps with guesses. Do not write to WI_OPERATING accounting tables.

### W10.4 — Personal risk and scenario analytics
Replace or wrap float-only descriptive calculations with deterministic Decimal arithmetic, bounded inputs and versioned assumptions. Calculate concentration and explicitly labeled scenario impacts only from source-bound snapshots. Report stale/missing prices, currency exposure, issuer/sector concentration and liquidity classifications as unknown where not evidenced. No trade recommendation or transaction action.

### W10.5 — Institutional market-data catalog
Extend the existing AQIL/market coverage foundations with instrument and venue identifiers, provider/license/territory, permitted use, source timestamp, ingestion timestamp, delay, calendar, corporate actions, quality flags, revision lineage and retention. Default to PUBLIC_RESEARCH_ONLY or UNAVAILABLE until rights and freshness are verified. No paid provider or network probe without Owner authorization.

### W10.6 — Preregistered research registry
Create immutable versioned experiment manifests before holdout inspection: hypothesis, universe, benchmark, horizon, signal, feature set, data cutoff, target, costs, capacity, failure modes, kill criteria, author, source hashes and code commit. Separate hypothesis author, data custodian, reviewer and risk veto. Preserve rejected and inconclusive experiments.

### W10.7 — Reproducible research and validation pipeline
Connect existing `quant_statistics.py` helpers to versioned run manifests, point-in-time datasets, chronological splits, purged/embargoed validation where needed, locked holdouts, multiple-testing correction, bootstrap uncertainty, baselines, costs and independent clean-room reproduction. Results remain RESEARCH_DIAGNOSTIC until independent validation; no automatic promotion from an attractive backtest.

### W10.8 — General-purpose Decimal paper portfolio
Implement a separate multi-asset paper portfolio ledger for hypothetical allocations and simulated fills, with idempotent event replay, timestamped market snapshots, explicit spread/fees/slippage/latency assumptions, partial/rejected fills, reconciliation and immutable position history. No network, broker, exchange, wallet, RPC or real order endpoint. Do not repurpose the W9 token-only paper market as a general execution engine.

### W10.9 — Independent capital and model-risk governance
Provide independent risk review and veto for data lineage, leakage, selection bias, concentration, liquidity/capacity, drawdown, tail risk, counterparty, operational, legal and model risk. Require distinct identities, conflict declarations, immutable findings, preserved dissent and FGT decision. Risk veto blocks research promotion; it never triggers liquidation or trading.

### W10.10 — Founder Mission Control
Expose two separately permissioned workspaces:
- Founder Personal Portfolio: owner-only snapshot inventory, source freshness, reconciliation gaps, exposures and scenario results.
- Institutional Capital Intelligence: AQIL datasets, hypotheses, experiment runs, paper portfolios, risk reviews and decision journal.

The dashboard must visibly distinguish configured, recorded, stale, unverified, simulated, independently reviewed and operational states. It must not expose personal identifiers to agents or institutional researchers. All live financial/wallet capabilities remain disabled.

## Acceptance controls

Each W10 package receives one stable control in `config/master_continuation_acceptance.json`:

- W10-01: personal/institutional compartment and authority isolation.
- W10-02: immutable Owner-controlled personal snapshot intake and provenance.
- W10-03: holdings/cash/liability/cost-basis/FX reconciliation with unknown-state preservation.
- W10-04: Decimal personal exposure and stress analytics.
- W10-05: licensed, timestamped institutional market-data catalog.
- W10-06: immutable preregistered research hypotheses and experiment manifests.
- W10-07: reproducible backtest, walk-forward, holdout and statistical controls.
- W10-08: general-purpose Decimal paper portfolio and realistic simulated execution.
- W10-09: independent model/portfolio risk review and veto.
- W10-10: separate Owner-only Personal Portfolio and AQIL Mission Control workspaces.

All controls start NOT_STARTED. Authored tests do not count as executed. No W10 package may enable an external connection, paid resource, account action, custody, signing or live order.

## Exit criteria

W10 may close for sequencing only after all ten implementation foundations and residual blockers are documented. W10 cannot be accepted until:
- the complete test suite executes in the Founder-authorized final verification phase;
- personal/institutional data isolation and privacy controls pass independent review;
- personal snapshots reconcile without silently inventing ownership, valuation, tax, FX or liability facts;
- institutional data rights, timestamps and point-in-time integrity are evidenced;
- backtests use realistic costs, chronological validation and locked holdouts;
- a clean-room reviewer reproduces selected research runs;
- Decimal paper events replay deterministically and reconcile;
- independent risk veto and all kill switches are verified;
- recovery, retention, export and access-revocation procedures are exercised.

## Final authority

FGT alone decides whether any future personal or institutional connector is enabled. Any broker, bank, exchange, wallet, chain RPC, paid data provider, capital mandate, transaction or live-risk proposal requires a separate scoped decision, independent security/legal review and explicit approval. W10 itself grants no execution authority.


## Implementation log — W10.1 (2026-11-25)

**Status:** IN PROGRESS — policy boundary and owner read endpoint implemented; acceptance not granted.

Implemented:
- `src/wi/founder_wealth_boundary.py`: two explicit compartments, FGT Owner session check, default-deny Agent access, forbidden cross-compartment joins/netting/transfers, no personal data storage, no connector or financial-action authority.
- `src/wi/runtime_host.py`: W10 boundary attached to the provisioned runtime host.
- `src/wi/mission_control.py`: read-only FGT endpoint `GET /api/owner/wealth/boundary`.
- `tests/test_founder_wealth_boundary.py`: authorization, separation, default-deny and unsupported-action regression tests authored.

Additional corrective finding:
- Runtime inspection found W9.9/W9.10 service classes were imported and referenced in the host result but not instantiated in `build_runtime_host`. Added their FGT-only instantiation so existing disclosure and token-readiness overview routes can resolve their services. This wiring is code-reviewed only; no tests or runtime startup were executed.

Still outstanding for W10.1:
- Separate personal-data storage is intentionally not created until W10.2 defines encrypted intake and retention.
- Retention, export and deletion semantics are not implemented.
- HTTP integration, cross-process access and privacy/security tests remain outstanding.
- Independent privacy/security review remains open.
- No tests executed; no CI claim; no PR merge.


## Implementation log — W10.2 (2026-11-25)

**Status:** IN PROGRESS — encrypted intake and metadata inventory implemented; no acceptance claimed.

Implemented:
- `src/wi/founder_portfolio_snapshots.py`: FGT-authenticated manual JSON snapshot intake, source SHA-256, timezone-aware source/capture timestamps, bounded currency and retention fields, pseudonym hashing, immutable metadata/event records, Owner-only source retrieval and fail-closed encryption-provider requirement.
- Runtime provisions a dedicated `founder_personal/founder_personal.sqlite3` database, independent EventLedger and encrypted artifact root. The personal database is checked against the WI_OPERATING database and cannot share its path.
- `src/wi/mission_control.py`: FGT-only `POST /api/owner/wealth/snapshots` and read-only `GET /api/owner/wealth/snapshots`; strict request field allowlist and bounded request size.
- `tests/test_founder_portfolio_snapshots.py`: encryption, owner authorization, source integrity, metadata minimization, timestamp/currency validation and database separation tests authored.

Limits and remaining work:
- Intake is manual JSON only; no bank, broker, wallet, exchange, public-chain or filesystem auto-discovery connector.
- Encryption writes return disabled when no approved provider is configured; plaintext fallback is forbidden.
- Retention expiry is recorded by the encrypted artifact vault. Export, explicit deletion, backup/restore and privacy review remain outstanding.
- No tests executed, no CI claim, no merge, and no personal portfolio records were added by this implementation.


## Implementation log — W10.3 (2026-11-25)

**Status:** IN PROGRESS — source-bound reconciliation foundation implemented; not independently reconciled or accepted.

Implemented:
- `src/wi/founder_portfolio_reconciliation.py`: immutable encrypted reconciliation reports tied to a specific Founder snapshot and its source digest.
- Record families include positions, cash, liabilities, fees, cost basis, FX, tax lots and ownership. Provenance states distinguish source-reported, manually entered, derived, stale, disputed and unknown.
- Source-reported/stale values require a JSON Pointer into the immutable source payload and a matching SHA-256 digest. Manual/derived/disputed values require evidence digests; derived records identify their inputs.
- Amounts and quantities accept bounded Decimal strings only; floats are rejected. UNKNOWN records cannot carry invented amounts or quantities. Ownership, valuation, tax, FX and independent reconciliation remain explicitly unverified/unassessed.
- Added FGT-only Mission Control reconciliation create/list endpoints and tests for source binding, unknown preservation, float rejection and metadata privacy.

Outstanding: real-source format adapters, stronger derived-dependency validation, independent reconciliation/reviewer controls, backup/restore and final verification. Tests are authored but not executed.


## Implementation log — W10.4 (2026-11-25)

**Status:** IN PROGRESS — descriptive Decimal analytics implemented; not independently validated.

Implemented:
- `src/wi/founder_portfolio_risk.py`: source-bound descriptive position exposure, gross/net exposure by currency, issuer/instrument/asset-class concentration, data-quality counters and owner-defined stress shocks.
- Uses Decimal strings only; floats and unbounded shocks are rejected. No cross-currency aggregation or FX conversion occurs. Unknown/disputed records are excluded and counted; stale records remain visibly counted.
- Liquidity classification is allowlisted. Missing liquidity remains unknown. Stress assumptions are owner-supplied and their output is a hypothetical arithmetic diagnostic only.
- FGT-only Mission Control endpoint `POST /api/owner/wealth/risk` and regression tests added.

Not provided: market prices, valuation, ownership verification, tax conclusions, personalized investment recommendations, trading or transaction execution. Tests and independent model-risk review remain outstanding.


## Implementation log — W10.5 (2026-11-25)

**Status:** IN PROGRESS — metadata catalog implemented; no provider or data rights are verified.

Implemented:
- `src/wi/institutional_market_data.py`: separate AQIL database with immutable instrument, provider-rights and dataset-manifest records; FGT-only writes and read access.
- Captures instrument/venue/currency identifiers, provider/domain/license/territory, permitted-use declarations, evidence digests, source-as-of and ingestion timestamps, delay, calendar, corporate-action coverage, quality flags, revision lineage and retention metadata.
- Provider records are hard-disabled; rights status is always `OWNER_RECORDED_UNVERIFIED`; dataset manifests remain `QUARANTINED_NOT_RESEARCH_READY`. No payload or market data is ingested, and no provider/network/paid-data connection is made.
- Runtime and FGT-only Mission Control catalog/provider/instrument/dataset endpoints added. Regression tests authored.

Outstanding: independently verify license/territory/usage rights, instrument identity and point-in-time quality; actual data ingestion and retention workflows are not implemented. Tests not executed.


## Implementation log — W10.6 (2026-11-25)

**Status:** IN PROGRESS — preregistration registry implemented; experiments are not executable.

Implemented:
- `src/wi/aqil_experiment_registry.py`: immutable FGT-authored manifests with monotonic versioning, hypothesis, universe, benchmark, horizon, signal, feature set, data cutoff, target, Decimal-string cost assumptions, capacity, failure modes, kill criteria, dataset references, source hashes, code commit and holdout commitment digest.
- Dataset references must exist in the AQIL catalog. Since catalog rights are unverified and manifests remain quarantined, every experiment remains `PREREGISTERED_NOT_EXECUTED`; holdout access is `NOT_ACCESSED` and research execution is `DISABLED`.
- FGT-only Mission Control list and preregistration endpoints plus tests authored.

Outstanding: independent review of hypothesis leakage, holdout custody, dataset rights and experiment protocol. No backtest or holdout data has been read; tests not executed.


## Implementation log — W10.7 (2026-11-25)

**Status:** IN PROGRESS — reproducible run-plan and execution-gate foundation implemented; no backtest executed.

Implemented:
- `src/wi/aqil_research_pipeline.py`: immutable research run plans bound to preregistered experiment hashes, dataset manifests, code/reproduction commits, random seed, baseline, chronological walk-forward folds, purge/embargo windows and locked holdout commitment.
- Validates chronology and data-cutoff leakage. Declares multiple-testing and net-of-cost statistical controls (BH, Holm-Bonferroni, moving-block bootstrap, PSR) for a future authorized execution stage.
- Every run is currently `BLOCKED_NOT_EXECUTED_DATA_RIGHTS_UNVERIFIED`; execution is hard-disabled and holdout remains `NOT_ACCESSED`. The current pipeline records reproducible plans, not returns or backtest results.
- FGT-only Mission Control list/prepare endpoints and tests authored.

Outstanding: actual point-in-time data ingestion, backtest/walk-forward execution, locked holdout custody, independent clean-room reproduction and model-risk review. Existing `quant_statistics.py` diagnostics are not yet integrated into an authorized end-to-end runner. Tests not executed.


## Implementation log — W10.8 (2026-11-25)

**Status:** IN PROGRESS — paper-only ledger implemented; not independently validated.

Implemented:
- `src/wi/aqil_paper_portfolio.py`: general multi-asset paper portfolios, source-hashed market snapshots labeled unverified, Decimal-string cash/quantity/price arithmetic, idempotent simulated orders, spread/fee/slippage/latency assumptions, partial fills, insufficient-cash/position rejections and immutable fill/event records.
- Portfolio cash and positions are replayed from immutable fills. Orders are scoped to one currency; no FX conversion. Every output states paper-only and live execution disabled.
- FGT-only Mission Control portfolio creation, market snapshot registration, simulated-order and read-only inventory endpoints. Regression tests authored.

Outstanding: test execution, independent accounting/replay/concurrency review, timestamp freshness policy, stress/reconciliation drills and clean-room replay. No external market feed, broker, wallet, exchange, RPC, live order, transfer or custody integration exists.


## Implementation log — W10.9 (2026-11-25)

**Status:** IN PROGRESS — internal risk governance foundation implemented; no external clearance or promotion authority granted.

Implemented:
- `src/wi/aqil_risk_governance.py`: immutable reviews bound to experiment, run-plan or dataset SHA-256; reviewer departments are scoped to data lineage, model risk, portfolio risk, operational risk, privacy and paper execution.
- Conflict declarations are mandatory; conflicted reviewers must record RECUSAL. APPROVE, REQUEST_CHANGES and VETO are distinct. A VETO blocks FGT external-review recommendation; FGT may STOP, DEFER or REMEDIATE but cannot override the veto for promotion.
- FGT decision journal supports only STOP, DEFER, REMEDIATE or RECOMMEND_FOR_EXTERNAL_REVIEW. Recommendation is not clearance and does not authorize research promotion or live operations.
- Internal Agents cannot clear legal/license rights; qualified external counsel is explicitly required. External security audit remains NOT_PROVIDED.
- Runtime and Mission Control internal review / FGT decision endpoints plus tests authored.

Outstanding: confirm reviewer independence/qualification, cover the full required review matrix, external counsel and security review, governance adversarial tests and final verification. Tests not executed.


## Implementation log — W10.10 (2026-11-25)

**Status:** IN PROGRESS — integrated dual-workspace Mission Control implemented; final integration acceptance remains open.

Implemented:
- `ui/index.html`: distinct Founder Personal and Institutional AQIL workspaces under W10, with visible privacy and disabled-action boundaries.
- `ui/wealth-capital.js`: Owner-session activation, encrypted personal snapshot intake, reconciliation and descriptive risk workflows; AQIL catalog, preregistration, run-plan, paper portfolio and governance inventory/actions.
- `ui/app.js`: invokes the W10 workspace refresh after successful FGT Owner authentication. `ui/style.css`: W10 workspace styling.
- Personal source and normalized reconciliation textareas clear after successful submission; API responses are rendered with textContent/escaped strings. No personal data is loaded automatically or copied into AQIL.
- Added W10-10 acceptance evidence. The UI exposes only the API capabilities implemented in prior packages; agent reviews remain Agent-authenticated endpoints.

Outstanding: browser/API smoke tests, accessibility and privacy/security review, complete HTTP route coverage, cross-compartment penetration tests and final CI. Tests not executed; no merge.


### W10.10 verification artifact update

- Added `tests/test_w10_mission_control_contracts.py` to assert the two workspaces remain distinct, scripts load in the correct order, personal payload fields are cleared after successful submission and the UI exposes paper-only rather than live-order actions.
- These are authored contract tests only; they have not been executed.


### W10.1–W10.4 HTTP integration verification artifact (2026-11-25)

Added `tests/test_w10_founder_wealth_http.py` as an end-to-end HTTP contract suite using an isolated temporary database and an explicitly test-only cipher. It covers:
- FGT-only boundary policy retrieval and 401/403 denial for missing credentials, a non-FGT Owner and an Agent.
- Encrypted personal snapshot creation/listing through Mission Control, with raw source excluded from the metadata inventory.
- Source-bound reconciliation preserving UNKNOWN rather than inventing values.
- Descriptive risk analytics retaining explicit NOT_PERFORMED / NOT_VERIFIED / DISABLED boundaries.
- Dedicated personal database separation from the WI operational database.

The fixture's reversible cipher is test-only and is not a production encryption implementation. Production intake remains fail-closed unless an approved encryption provider is injected. The test suite is authored but has not been executed. W10.1–W10.4 remain IN_PROGRESS pending final test execution, security/privacy review and operational verification.
