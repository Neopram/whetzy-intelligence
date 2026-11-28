# WI W0 — Test Method Inventory: AQIL, Quant Research & Whetzy Reader — Batch 48

**Observed:** 2026-11-26  
**Implementation source:** PR #14 HEAD `5b8907227e884697a60d864754e4d059f3043b33`  
**Scope:** 13 test files covering AQIL experiment/research/paper portfolio, quantitative statistics/signals, forecast validation, Whetzy read-only GitHub reader/stewardship, marketplace deliverable assurance and business intelligence contracts. Declarations inventoried; none executed.

## 1. Inventory summary

- Files fetched: 13 / 13.
- Test method declarations: 80.
- Source lines: 1,129.

| Test file | Blob SHA | Lines | Methods | Main acceptance area |
|---|---|---:|---:|---|
| `tests/test_aqil_experiment_registry.py` | `07c8ca5ef9f7` | 56 | 4 | CAP-12/CAP-18 |
| `tests/test_aqil_paper_portfolio.py` | `7e30ee9a34d2` | 70 | 5 | CAP-12 |
| `tests/test_aqil_research_pipeline.py` | `44532ce2bdd0` | 55 | 3 | CAP-12 |
| `tests/test_aqil_risk_governance.py` | `e57d8e4ccb8f` | 67 | 5 | CAP-12/CAP-13 |
| `tests/test_portfolio_risk.py` | `b7b61bd5a5ed` | 14 | 3 | CAP-11/CAP-12 |
| `tests/test_quant_statistics.py` | `4d1e81b7570f` | 47 | 6 | CAP-12 |
| `tests/test_crypto_cfd_signals.py` | `db8b7b41613e` | 180 | 14 | CAP-12 |
| `tests/test_signals.py` | `67f3e7b552c0` | 74 | 4 | CAP-12/CAP-13 |
| `tests/test_forecast_validation.py` | `2c222e0036bd` | 83 | 7 | CAP-12 |
| `tests/test_whetzy_github_reader.py` | `5eb10cf3c059` | 286 | 16 | CAP-01/CAP-13/CAP-16 |
| `tests/test_whetzy_stewardship.py` | `5c1adb26662a` | 85 | 4 | CAP-16 |
| `tests/test_marketplace_deliverable_assurance.py` | `9050f789c04e` | 53 | 2 | CAP-07 |
| `tests/test_business_intelligence_contracts.py` | `f491fff4d1e3` | 59 | 7 | CAP-16/CAP-18 |
| **Total** |  | **1,129** | **80** | |

## 2. Test themes indicated by declarations

### AQIL and quantitative research
- experiment preregistration is immutable and non-executing;
- Decimal costs and dataset/Owner references are required;
- paper portfolio fills are deterministic, immutable and idempotent;
- research pipeline remains blocked where holdout access or walk-forward conditions are not met;
- independent scopes/reviewers, conflict recusal and risk veto are required;
- legal rights cannot be cleared by an internal agent;
- statistical tests cover multiple-comparison correction, deterministic block bootstrap, probability-of-backtest metrics and minimum sample size;
- price/signal research rejects future/stale/unsynchronized data, bad OHLC, invalid provider quotes and implicit cost assumptions;
- forecast validation seals forecasts, separates settlement, rejects tampering, duplicate IDs and broken event chains.

### Whetzy read-only reader and stewardship
- exact immutable repository/ref reads only;
- path traversal, sensitive paths, mutable refs, secret/personal data and oversized blobs are denied/quarantined;
- missing grant prevents the GitHub client from being called;
- content hash and audit append are required;
- token permissions, expiry, repository identity and redirect boundaries are checked before network;
- no client/credential is assumed by default;
- Whetzy stewardship remains Owner-gated and cannot release to production without approval.

### Marketplace/business contracts
- deliverable submission is blocked until a job is active;
- digest and dispute references are validated;
- division inventories are unique and registered;
- external-source perspective is not treated as truth;
- Whetzy integration remains disabled/read-only-first;
- Venture Foundry has stage gates and no agent custody;
- synchronization does not claim exactly-once semantics;
- autonomy defaults to deny.

## 3. Material limitations

1. **AQIL remains paper/research only.** No exchange, broker, wallet, live market order or custody is connected.
2. **Research performance is not established.** Statistical unit tests do not prove a profitable strategy, realistic execution, out-of-sample stability or professional HFT/MEV capability.
3. **Dataset rights remain a human/legal gate.** Internal review cannot clear legal ownership, licensing or issuer obligations.
4. **Whetzy is still not connected.** The reader requires an injected read-only token and exact immutable refs; tests confirm default no-client behavior. No Whetzy repository access or changes occurred in this audit.
5. **Marketplace is not active.** Deliverable assurance and job-contract tests do not prove external provider identity, capability sandboxing, dispute settlement or payments.
6. **No test execution.** All declarations remain unverified.

## 4. Verification status

| Layer | Result |
|---|---|
| Exact #14 test files fetched | 13 / 13 |
| Method declarations inventoried | 80 |
| Semantic assertion review | Partial |
| Source/caller and CAP criterion mapping | Pending |
| Execution | NOT EXECUTED |
| Live AQIL/market/Whetzy connection | None |
| CAP acceptance | No change; 0/18 accepted |

## 5. W0 task updates

- Task 10: **PARTIAL** — eighth tranche adds 80 declarations for AQIL, quant research and read-only boundary.
- Task 9: source symbol and caller trace remain open.
- Task 11: paper-only boundaries, no Whetzy client and no marketplace activation remain explicit.
- Task 13: post-commit verification pending.

## 6. Safety

No code, tests, configuration or policy was changed. No tests or CI workflows were executed. No exchange, broker, wallet, data provider, GitHub reader credential or Whetzy repository connection was enabled. No merge, rebase, retarget, force-push, main write or external action occurred.

**Result:** Batch 48 inventories AQIL and connector safeguards without claiming live research, investment execution or Whetzy integration.
