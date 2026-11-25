# W5 baseline audit — Opportunity & Revenue Intelligence

**Date:** 2026-11-25  
**Branch:** feature/master-continuation-execution-program  
**PR:** #14 — draft, open, unmerged  
**Audit mode:** GitHub source inspection only; no tests, provider calls, buyer contact, payment, service activation or runtime execution.

## Canonical acceptance scope

W5 maps to the existing G3 controls in config/master_continuation_acceptance.json. G3-01..G3-12 are not W3 memory controls; W3 uses MEM-01..MEM-10. Current G3 baseline:

- G3-01..03: opportunity discovery schedule, jurisdiction/eligibility matrix and explicit bug-bounty authorization — NOT_STARTED.
- G3-04..06: unit economics, buyer/WTP evidence and experiment governance — IN_PROGRESS with material evidence/review gaps.
- G3-07: isolated prototype delivery — NOT_STARTED.
- G3-08..09: consented buyer pipeline, contract/invoice/collection/refund states and distinct revenue measures — IN_PROGRESS with quote and bank/accounting reconciliation gaps.
- G3-10..11: Owner-approved low-cost pilot, lawful evidence/consent/provenance/data minimization/stop criteria — NOT_STARTED.
- G3-12: append-only decision-to-implementation and post-implementation linkage — NOT_STARTED.

## Existing foundations confirmed in source

| Capability | Existing source | Verified boundary |
|---|---|---|
| Commercial experiment and buyer evidence | src/wi/commercial_evidence.py | Immutable evidence and buyer records, zero-budget experiment ceiling, Owner-gated experiment approval and financial/contractual evidence; caller identity is currently a low-level actor string, not a session-bound public service boundary |
| Venture lifecycle | src/wi/venture.py | Evidence dossier → validation design → sandbox prototype → independent review → Owner decision → approved pilot; no customer contact, spend or deployment |
| Venture-to-asset intake | src/wi/venture_asset_intake.py | Owner-session authenticated, registers PROPOSED assets only after approved-pilot/prototype/audit evidence |
| Asset development/lifecycle | src/wi/asset_development.py, src/wi/asset_lifecycle.py | Owner-gated plans and version lifecycle; planning does not execute or publish |
| Independent asset review | src/wi/asset_review.py | Reviewer and authorship authorities required; functional/technical/security/license decisions bound to immutable artifact version |
| Founder release gate | src/wi/release_readiness.py | Owner approval record only; does not publish or deploy |
| Commercial offer catalogue | src/wi/commercial_catalog.py | Versioned offer/entitlement definitions gated by release readiness |
| Orders and provider events | src/wi/commercial_orders.py | Provider verifier is injectable and absent by default; records verified events and settlement evidence; no charge/refund execution |
| Revenue assurance | src/wi/revenue_assurance.py | Read-only order/cost projection; recorded settlement evidence is explicitly not independently verified |
| Double-entry accounting | src/wi/accounting.py | Immutable balanced journal and integer minor units; not connected to independently reconciled bank/provider statements or professional tax/accounting review |
| Reconciliation | src/wi/reconciliation.py | Records Owner decisions about uncertain runtime actions; does not replay or execute |
| Customer success/subscriptions | src/wi/customer_success.py, src/wi/subscription_operations.py | Pseudonymous support and injected provider-event foundations; no customer channel, provider verifier, entitlement grant or money movement activated |
| Decision governance | src/wi/institutional_governance.py and W2 decision journal | Canonical Owner ratification/dissent exists; W5 still needs explicit linkage from venture decisions to execution tasks and post-implementation outcomes |

## Defect found and corrected during this audit

src/wi/revenue_assurance.py contained a literal backslash-n token in a dictionary expression, making the module syntactically invalid. Its existing tests also asserted verified_settlement=True, which contradicted the service's stated evidence boundary: a stored settlement reference is not independent bank verification.

The source has now been rewritten to:
- validate bounded integer minor-unit amounts and reject booleans/overflow;
- validate currency and evidence references;
- verify settlement gross minus provider fee equals net;
- reject cost aggregation overflow;
- distinguish settlement_recorded from verified_settlement (always false in this service);
- label provisional contribution before tax and preserve explicit bank/tax/accounting limitations.

Regression cases were updated/authored. They are **NOT EXECUTED**.

## Material gaps and risks

1. No durable scheduled discovery pipeline for grants, credits, affiliates, bounties and demand sources.
2. No jurisdiction/eligibility decision record spanning country/entity, terms, IP/licensing, tax, deadlines and evidence expiry.
3. No bug-bounty authorization registry binding each action to exact program, scope, target, safe-harbor terms and expiry.
4. Unit economics still lacks VAT/tax, FX, customer-level allocation, fully burdened support and professional review.
5. Buyer evidence can be stored, but independent verification, interview quality and real willingness-to-pay evidence remain absent.
6. Experiment definitions and stop rules exist, but controlled execution, cohort measurement and independent result review are not complete.
7. Prototype isolation and artifact provenance need a dedicated W5 contract that prohibits production/customer data and external side effects.
8. Pipeline has signed/invoiced/collected/refunded distinctions, but quote workflow, provider event verification, bank payout reconciliation and accounting posting are not end-to-end connected.
9. Forecast, signed, invoiced, collected, refunded, fees, tax, costs, settlement, accounting profit and distributable cash must remain separate states and metrics.
10. No real commercial pilot is approved or run. Initial budget remains EUR 0.
11. External outreach, publishing, contracts, invoices, charges, refunds, provider activation, bank/exchange connection and Whetzy changes remain disabled.
12. Tests/CI/local validation are deferred until all implementation waves are complete.

## Required W5 sequence

1. Establish session-bound CommercialEvidenceService façade; low-level actor-string APIs must not be exposed as an authenticated Owner/agent interface.
2. Add evidence-backed opportunity discovery records and explicit source freshness/expiry.
3. Add eligibility/jurisdiction and program-scope decision matrices with default-deny unknowns.
4. Harden unit economics and forecast-vs-actual projections using integer minor units and separate tax/FX/settlement states.
5. Add buyer evidence verification/review and quality provenance; no direct identifiers.
6. Add experiment lifecycle, cohort measurement, stop-rule evaluation and append-only outcomes.
7. Add isolated prototype manifests and evidence linking; no execution or customer data.
8. Connect quote/contract/invoice/payment/refund evidence to provider-verification and settlement reconciliation without enabling payments.
9. Link Owner decisions, governance dockets, implementation tasks and post-implementation outcomes.
10. Update G3 evidence, regression tests and W5 closure record. Tests remain NOT EXECUTED.

## Non-negotiable limits

- FGT remains sole final authority.
- EUR 0 initial spend; no paid API/provider, paid distribution or paid runner.
- No buyer outreach, external publication, contracting, invoicing, charging, refunding or payment execution.
- No bank, exchange, custody, wallet, signing, transfer, trading or token operation.
- No Whetzy repository access or changes; Whetzy IP, customer data and revenue remain separate.
- Forecasts are never reported as collected income; recorded provider evidence is never called bank-verified without independent reconciliation.
- Tests/CI/merge/deployment remain deferred until all waves are complete.


## Implementation update — 2026-11-25

- W5.1 session-bound CommercialEvidenceService is implemented and attached to RuntimeHost; low-level caller-supplied actor strings are not exposed through the host service map.
- W5.2/W5.3 source-hashed opportunity records, expiry, creator-scoped access and Owner-only default-deny eligibility reviews are implemented. Bounty authorization/scope/target allowlist fields are mandatory for eligibility, while active testing remains disabled.
- RevenueAssurance defect and its evidence-truth mismatch are corrected with authored regression cases.
- Tests remain NOT EXECUTED. No source polling, buyer contact, bounty testing, provider activation, payment, bank connection or external action has occurred.


### W5.4 unit-economics update

CommercialEvidenceLedger now rejects signed-64-bit aggregation overflow, reports total documented costs and compares them with the approved experiment cost ceiling. Zero-budget overrun evidence is surfaced explicitly; refunds exceeding collections are separately flagged. Regression assertions are authored and NOT EXECUTED.


### W5.5 buyer-evidence review update

The existing commercial evidence ledger now stores append-only, reviewer-bound provenance assessments. Reviewers require authenticated research/review competencies and cannot review their own records. Review status never implies external-source verification; buyer interview/WTP truth and independent buyer confirmation remain open. Regression tests are authored and NOT EXECUTED.

### W5.6 — Governed experiments and deterministic stop rules

- Added `src/wi/experiment_governance.py` as an extension of the canonical CommercialEvidenceLedger database; no parallel commercial ledger was introduced.
- FGT must define an immutable structured sample plan and stop rule with a zero minor-unit budget ceiling before the authenticated commercial service will approve or activate an experiment.
- Research-agent measurements derive identity from a verified runtime session, require approved research department/competency, use monotonically increasing cumulative sample sizes and must cite existing immutable evidence references for the same experiment.
- FGT-only evaluation persists an immutable snapshot. Missing measurements remain UNKNOWN; deterministic states are CONTINUE, STOP_RECOMMENDED and COMPLETE_RECOMMENDED. Recorded cost above the zero budget ceiling yields STOP_RECOMMENDED even if no sample measurement exists.
- FGT alone records the final outcome. STOP/COMPLETE outcomes must match the latest evaluation and update the canonical experiment lifecycle in the same database transaction. Evaluation itself never automatically starts, stops or completes an experiment.
- Added `tests/test_experiment_governance.py` and updated `tests/test_commercial_service.py` to cover the governed plan requirement and core stop-rule boundaries. Tests are **NOT EXECUTED**.
- No experiment has been activated by this implementation; no buyer contact, polling, spend, external action, provider call or deployment occurred. Independent result review and final integrated verification remain open.

### W5.7 — Isolated prototype dossier foundation

- Added `src/wi/prototype_dossier.py` as an extension of the canonical VentureFoundry lifecycle, not a second venture or asset registry.
- A dossier can be recorded only for a venture already in `SANDBOX_PROTOTYPE`, with a zero-EUR ceiling and an artifact SHA-256 exactly matching the prototype reference recorded by VentureFoundry.
- The immutable, versioned manifest binds the full source commit SHA, artifact digest, dependency/version/license/package digests, license evidence refs, test/evaluation refs, isolation evidence refs and PUBLIC/INTERNAL data classification.
- Isolation attestation is fail-closed: `isolated_sandbox=true`; production/customer data, secrets, outbound network, paid services, production credentials, deployment and WI-executed code are all required to be false.
- Every evidence family is explicitly labelled `RECORDED_NOT_INDEPENDENTLY_VERIFIED`. The dossier service records metadata only; it does not execute code, connect to external systems or deploy.
- RuntimeHost exposes the service only with trusted FGT Owner and runtime session authorities. Added `tests/test_prototype_dossier.py`; tests are **NOT EXECUTED**.
- G3-07 remains IN_PROGRESS pending independent supply-chain/security review and actual sandbox-isolation verification. No production/customer data, secrets, network access, paid service, deployment or spend is enabled.

### W5.8 — Commercial settlement evidence and accounting bridge

- FGT session is now required for commercial order creation, payout-evidence recording and fulfillment-intent preparation. RuntimeHost injects canonical OwnerSessionAuthority.
- Provider payment-event intake remains disabled/fail-closed because no provider verifier is configured.
- Added `src/wi/commercial_reconciliation.py` for immutable bank statement line metadata, source SHA-256, pseudonymous account reference, external payout reference, currency, integer amount and timezone-aware booking time.
- A separate qualified runtime reviewer records an immutable review; the evidence author cannot review their own record. FGT approves only exact payout-reference/currency/net-amount matches.
- Match status explicitly says `OWNER_MATCHED_TO_REVIEWED_REFERENCE_NOT_BANK_VERIFIED`. Hashes/reviewer metadata do not authenticate the source as a bank statement.
- Added FGT-only accounting draft/post bridge over canonical DoubleEntryBook. It transfers the payout net from provider-clearing asset to bank asset, with separate Owner posting approval. It does not recognize revenue or classify fees/VAT/tax.
- RevenueAssurance now exposes bank-match, review and accounting-transfer fields independently; bank_verified and verified_settlement remain false.
- Added `tests/test_commercial_reconciliation.py`; extended `tests/test_commercial_orders.py` and `tests/test_revenue_assurance.py`. Tests are **NOT EXECUTED**.
- G3-08/G3-09 remain IN_PROGRESS. Quote/contract/invoice workflow, provider verifier, authentic bank statement ingestion, VAT/tax/FX treatment and independent operational review remain open.

- W5.8 quote workflow: immutable, expiring quotes bind approved offer revision, pseudonymous buyer hash, currency/amount and source evidence digest. FGT approval is `OWNER_APPROVED_NOT_SENT`; orders must match an approved unexpired quote exactly. No buyer contact or quote delivery occurs.
- Existing evidence ledger retains proposal, signed-contract and invoice-issued milestones. Document generation/delivery and statutory invoicing remain open.
- Hardening: quote linkage is mandatory for every commercial order; unapproved, expired, buyer-mismatched or offer/currency/amount-mismatched quotes fail closed.
- Bank statement lines are also bound at intake to an existing active Bank ASSET account; journal preparation cannot select a different bank ledger account later.

### W5.9 — Decision & implementation follow-through

- Reused the existing InstitutionalGovernanceEngine and append-only governance_decision_journal; no duplicate decision or task registry.
- FGT-only implementation links require a ratified decision/context, an FGT-approved canonical MissionStore task, exact immutable ProductLifecycle version/artifact digest and four-category AssetReviewService approval.
- Post-implementation review is appended by a registered audit/research agent with quality competency, after task terminal state, excluding all relevant authors and prior artifact reviewers.
- FGT outcome recording is blocked until every linked task has a post-implementation review and is explicitly referenced in the outcome.
- Added regression tests in tests/test_institutional_governance.py; NOT EXECUTED. G3-12/GOV-08 remain IN_PROGRESS pending integrated verification and independent acceptance.
