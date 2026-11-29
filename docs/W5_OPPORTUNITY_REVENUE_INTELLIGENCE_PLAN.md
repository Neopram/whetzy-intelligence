# W5 — Opportunity & Revenue Intelligence Plan

**Status:** W5.1–W5.10 implementation foundations recorded; G3-01..G3-12 remain subject to integrated verification and independent acceptance  
**Dependency:** W4 implementation scope closed for sequencing; ACA-01..ACA-10 remain IN_PROGRESS.  
**Authority:** FGT is the sole final authority.  
**Budget:** EUR 0 initial; local-first and existing infrastructure only.  
**Execution:** repository implementation only. No tests/CI until all implementation waves are complete.

## Objective

Build the evidence-to-opportunity-to-founder-owned-asset loop without pretending that a research lead is demand, a proposal is a sale, an invoice is cash, a provider event is a bank settlement, or accounting contribution is legally distributable profit.

W5 maps to G3-01..G3-12. It does not create a new master wave or duplicate the later Business Studio/Financial Operations/Founder Wealth scopes.

## Packages

1. **W5.1 — Authenticated commercial evidence boundary (G3 cross-cutting):**
   - Add a session-bound façade for CommercialEvidenceLedger.
   - Derive actor identity from verified FGT Owner or runtime agent sessions; never trust caller-supplied actor_id.
   - Keep the existing low-level ledger internal to RuntimeHost; expose only authenticated service methods.
   - Owner-only experiment approval/activation/stop and contractual/financial evidence remain non-delegable.
   - Preserve immutable records, digest provenance, pseudonymous buyers and consent refs.

2. **W5.2 — Opportunity discovery registry (G3-01):**
   - Durable source, opportunity, category, jurisdiction, discovered_at, expiry, eligibility status, evidence refs and reviewer state.
   - Categories include grants, credits, affiliates, bounties, partnerships and evidenced demand.
   - Source freshness and duplicate detection; no hidden web polling or paid feeds.
   - Discovery is research only; no applications or outreach.

3. **W5.3 — Eligibility and legal scope matrix (G3-02/G3-03):**
   - Country/residency, entity eligibility, terms, IP/license, tax, deadline, permitted activity, safe harbor, bounty scope and prohibited targets.
   - Unknown/expired/contradictory terms default to BLOCKED.
   - Bug-bounty work requires exact program authorization, in-scope target, expiry and explicit FGT approval; no active scanning or testing is enabled.

4. **W5.4 — Evidence-grade unit economics (G3-04):**
   - Integer minor units, currency and FX source/time kept distinct.
   - Acquisition, provider fees, hosting, support, refunds, VAT/tax, chargebacks, fixed/variable costs and reserves.
   - Show gross, refunds, net collected before costs, contribution before/after acquisition, contribution after fixed costs, tax estimate (unverified) and cash available (unavailable until reconciled).
   - Never label a projection as collected revenue or pre-tax contribution as profit.

5. **W5.5 — Buyer evidence and willingness-to-pay review (G3-05):**
   - Pseudonymous buyer reference, consent/legal-basis evidence, interview protocol, source hash, observed date, reviewer, confidence and quality state.
   - Separate self-report, independent verification and Owner decision.
   - No contact, interview scheduling or data enrichment.

6. **W5.6 — Governed experiments and stop rules (G3-06):**
   - Hypothesis, cohort, metric, sample plan, zero budget ceiling, stop rule, Owner approval, execution evidence and immutable outcome.
   - Evaluate stop conditions from recorded data; missing measurements remain UNKNOWN.
   - No experiment may start from a draft or bypass Owner approval.

7. **W5.7 — Isolated prototype dossier (G3-07):**
   - Immutable prototype manifest, source commit/artifact digest, dependency/license inventory, test/evaluation evidence, data classification and isolation proof.
   - Explicitly prohibit production data, customer data, secrets, outbound network, paid services and production credentials.
   - W5 can record/inspect a prototype dossier; it does not execute arbitrary candidate code or deploy.

8. **W5.8 — Commercial pipeline and settlement evidence (G3-08/G3-09):**
   - Quote, proposal, contract, invoice, payment event, refund, chargeback, payout and bank reconciliation remain distinct.
   - Provider event verifier is injected and disabled unless explicitly configured; no webhook secret or provider key is provisioned.
   - Reconciliation requires source statement reference, currency, amount, timestamps and independent review.
   - Connect orders to revenue assurance and accounting only through explicit evidence-backed reconciliation; no charge/refund execution.

9. **W5.9 — Decision and implementation follow-through (G3-12):**
   - Link canonical governance docket/resolution, FGT ratification, chosen venture, exact implementation task, artifact/version, independent review and post-implementation outcome.
   - Preserve dissent, alternatives and failed outcomes.
   - No silent rewrite or automatic release.

10. **W5.10 — Mission Control opportunity workspace and pilot gate (G3-10/G3-11):**
    - Owner-authenticated opportunity queue, eligibility blockers, experiment status, buyer evidence quality, unit economics and pipeline/revenue states.
    - A pilot dossier requires zero-cost budget, lawful basis/consent, scope, data minimization, stop criteria, independent review and explicit FGT approval.
    - Workspace is read-only until later release/commerce waves; no outreach, publication, charge or deployment.

## Required implementation sequence

1. Re-audit current source and PR head; preserve canonical services and avoid duplicate registries.
2. Implement authenticated commercial facade and Host wiring.
3. Implement opportunity/source and eligibility records.
4. Harden unit economics and evidence-state projections.
5. Add independent buyer evidence review and experiment outcome lifecycle.
6. Add prototype isolation manifests.
7. Link commercial order/payment/refund evidence to settlement reconciliation and accounting read models.
8. Link decisions to tasks and outcomes.
9. Add authenticated Mission Control projections and workspace.
10. Update G3-01..G3-12 evidence and author regressions; do not execute tests.

## Acceptance

- All G3 controls have implementation evidence and authored regression coverage.
- Every identity derives from a verified session at public service boundaries.
- Unknown legal/jurisdiction/program scope defaults to BLOCKED.
- Forecast, signed, invoiced, collected, refunded, settled, reconciled, accounted and distributable amounts are separate.
- No recorded settlement is called bank-verified without independent source reconciliation.
- All experiments and pilots are zero-budget and Owner-approved.
- No external contact, publication, payment/refund, provider activation, bank connection, production deployment or Whetzy modification.
- Tests authored but **NOT EXECUTED** until final integrated verification.


## Implementation progress — 2026-11-25

### W5.1 — Authenticated commercial evidence boundary

- Added src/wi/commercial_service.py as the authenticated façade over the existing CommercialEvidenceLedger. Public operations derive actor IDs from trusted FGT Owner or runtime sessions; caller-supplied actor_id is not accepted.
- Agent evidence intake requires both an approved research department and a research competency. Experiment creation/approval/activation/stop remain FGT-only; contractual and financial evidence remains Owner-only in the underlying ledger.
- RuntimeHost now exposes the façade only when the canonical FGT Owner authority is available; the low-level persistence ledger is not returned in the host service map.
- Regression tests cover actor spoofing, unqualified agents, Owner-only actions and exact-one-session requirements. Tests remain NOT EXECUTED.

### W5.2/W5.3 — Opportunity discovery and eligibility foundation

- Added src/wi/opportunity_registry.py, attached to RuntimeHost only with trusted FGT Owner and runtime session authorities.
- Discovery records are immutable, source-hash bound, time-bounded and visible to their creating agent or FGT only.
- Owner eligibility reviews are append-only. Missing/unknown country, entity, terms, IP/license, tax, deadline or activity-scope data defaults to BLOCKED. Expired opportunities are EXPIRED.
- Bounty records additionally require program authorization, scope evidence and a bounded target allowlist. Active testing remains disabled; this registry does not scan or contact targets.
- Regression tests cover creator isolation, unknown eligibility, complete eligibility, bounty gates, expiry precedence, malformed values and immutability. Tests remain NOT EXECUTED.

W5 remains active. Scheduled source discovery, independent legal/tax review, actual buyer confirmation, prototype isolation verification, bank-source authentication, decision-to-task integrated review, lawful pilot controls and an actual Owner-approved pilot remain open.


### W5.4 — Evidence-grade unit economics hardening

- CommercialEvidenceLedger.metrics now bounds each evidence aggregate and total documented costs to signed 64-bit integer minor units; it rejects overflow rather than silently producing an unbounded financial figure.
- It reports documented_total_costs_minor, budget_overrun_minor and budget_status against the experiment's recorded cost ceiling. A zero-budget experiment with positive cost evidence is explicitly labelled OVER_BUDGET_EVIDENCE_RECORDED; the record is not hidden or treated as authorized spend.
- Refunds exceeding recorded collections are separately labelled REFUNDS_EXCEED_COLLECTIONS.
- Regression assertions cover zero-budget overrun and revenue integrity status. Tests remain NOT EXECUTED.


### W5.5 — Independent buyer-evidence review foundation

- Added immutable evidence-review records to the existing CommercialEvidenceLedger; no second buyer/evidence registry was created.
- Review submission requires an authenticated runtime agent with research scope and an explicit review/audit competency. The author cannot review their own evidence, and each reviewer can submit only one immutable review per evidence record.
- Review states are SOURCE_REFERENCE_REVIEWED, NEEDS_MORE_EVIDENCE and REJECTED. The response explicitly states external_source_independently_verified=false; this workflow reviews the recorded source reference and does not claim external truth or verified willingness-to-pay.
- Regression tests cover independent reviewer identity, duplicate review and self-review denial. Tests remain NOT EXECUTED.


### W5.6 implementation record — 2026-11-25

- The canonical commercial service now requires a structured zero-budget sample plan and deterministic stop rule before Owner approval/activation.
- Immutable measurement records are session-bound, research-scope gated, monotonic by cumulative sample size and tied to existing immutable evidence references.
- Owner-only evaluation persists content-digested snapshots. Missing measurements remain UNKNOWN; threshold, minimum-sample, maximum-sample and zero-budget-overrun outcomes are deterministic.
- Only FGT can record a final outcome, and the decision must match the latest evaluation. The resulting STOPPED/COMPLETED lifecycle transition and immutable outcome are persisted atomically.
- No experiment was activated or executed by this code; all tests are authored and NOT EXECUTED. Independent result review remains a residual acceptance gate.


### W5.7 implementation record — 2026-11-25

- Added an authenticated, immutable, versioned prototype dossier linked to the existing VentureFoundry record. It requires the canonical SANDBOX_PROTOTYPE stage, EUR 0 ceiling and exact artifact SHA-256 match.
- The manifest binds source commit, artifact, dependency/license inventory, test/evaluation/isolation evidence references and PUBLIC/INTERNAL data class.
- Isolation is fail-closed: isolated sandbox attested; production/customer data, secrets, outbound network, paid services, production credentials, deployment and WI code execution prohibited.
- Evidence is explicitly recorded as not independently verified. The dossier service does not execute code, contact external systems or deploy.
- RuntimeHost exposes the dossier service only with trusted FGT Owner and runtime session authorities. Regression tests are authored but NOT EXECUTED.
- G3-07 remains IN_PROGRESS pending independent supply-chain/security review and actual sandbox-isolation verification.

### W5.8 implementation record — 2026-11-25

- Hardened `CommercialOrderService`: FGT session required for order creation, payout-evidence recording and fulfillment-intent preparation. Provider event intake remains fail-closed because no provider verifier is configured.
- Added `src/wi/commercial_reconciliation.py` as a separate evidence bridge, not a duplicate order or accounting ledger. It stores immutable statement-line metadata and SHA-256 source identity, requires an independent qualified reviewer, and permits only an FGT-approved exact match on payout reference, currency and net amount.
- Match state is explicitly `OWNER_MATCHED_TO_REVIEWED_REFERENCE_NOT_BANK_VERIFIED`. A reference hash and reviewer decision do not authenticate the bank source.
- Added an FGT-only accounting bridge over the canonical `DoubleEntryBook`. It creates a draft and requires a separate Owner action to post a net payout transfer between configured active Bank and Provider Clearing ASSET accounts. No revenue/tax recognition is inferred.
- RuntimeHost exposes the reconciliation service only with trusted Owner/runtime authorities and shares the canonical SQLite database with orders, RevenueAssurance and DoubleEntryBook.
- RevenueAssurance now exposes bank-match, reviewer and accounting-transfer states independently; `verified_settlement` and `bank_verified` remain false.
- Added `tests/test_commercial_reconciliation.py` and extended order/revenue tests. Tests are **NOT EXECUTED**.
- G3-08/G3-09 remain IN_PROGRESS. Quote/contract/invoice workflow, provider webhook verifier, bank-source authentication, VAT/tax/FX policy and professional/independent acceptance remain open.

- Additional W5.8 quote linkage: `CommercialOrderService` now records immutable, expiring quotes bound to an Owner-approved offer revision, pseudonymous buyer hash, currency/amount and evidence digest. FGT approval is `OWNER_APPROVED_NOT_SENT`; a subsequent order must match the quote exactly. No buyer contact or quote delivery occurs.
- Existing CommercialEvidenceLedger proposal, signed-contract and invoice-issued pipeline transitions remain evidence-gated; full legal document generation/delivery and statutory invoicing remain open.
- Hardening: quote linkage is mandatory for every commercial order; unapproved, expired, buyer-mismatched or offer/currency/amount-mismatched quotes fail closed.

### W5.9 implementation record — 2026-11-25

- Extended the existing `InstitutionalGovernanceEngine` and append-only `governance_decision_journal`; no second decision/task registry was created.
- FGT can link only a RATIFIED decision with journaled context to a canonical FGT-approved MissionStore task, an immutable ProductLifecycle version and an AssetReviewService case with all four categories approved by distinct reviewers.
- The link records mission snapshot/action-approval digest, version ID, artifact reference/SHA-256, product metadata digest, review case and reviewer/decision digests.
- A registered audit/research agent with a quality/review competency can append a post-implementation review only after the mission is terminal; the reviewer must differ from decision/task/artifact authors and prior artifact reviewers.
- FGT's final outcome journal is gated on a post-implementation review for every linked task and must reference every linked mission ID.
- Added W5.9 regression coverage in `tests/test_institutional_governance.py`; tests are **NOT EXECUTED**. G3-12/GOV-08 remain IN_PROGRESS pending integrated verification and independent acceptance.
- W5.10 Mission Control Opportunity Workspace & Pilot Gate has implementation foundations recorded; actual pilot authorization, independent review and acceptance remain open.

### W5.10 implementation record — 2026-11-25

- Added `src/wi/commercial_workspace.py`, an Owner-session-authenticated read model over the canonical SQLite registries. It does not create parallel commercial, opportunity, experiment, buyer, settlement, venture or decision records.
- The projection includes source-hashed opportunities and latest eligibility review, governed experiment lifecycle and deterministic evaluation, recorded unit-economics metrics, pseudonymous buyer evidence and review state, buyer pipeline counts, expiring quotes, orders, payout/statement-reference/accounting states, Venture Foundry records, governance decision journal and read-only pilot records.
- Unit economics are delegated to the canonical `CommercialEvidenceLedger.metrics` implementation; the workspace labels them as recorded evidence only. If the canonical ledger cannot provide metrics, the projection reports the unavailable/integrity state rather than inventing values.
- RuntimeHost attaches the workspace to the existing commercial evidence ledger and FGT Owner session authority. `GET /api/owner/commercial/workspace` is Owner-authenticated and bounded.
- Mission Control now has an Owner-only Opportunity & Revenue workspace with refresh, pipeline and evidence panels. It displays that quotes are not sent, payout references are not bank verification, no buyer contact is performed, and no external or financial effects are enabled.
- Added a separate read-only pilot gate: FGT prepares a pilot for 2–4 registered agents with a strict capability allowlist; a qualified, non-participating registered audit agent submits independent review using its own runtime session; FGT acceptance is a separate action. Preparation and acceptance never start agents or execute a pilot.
- The workspace and pilot gate are governance/read-model capabilities only. No real pilot was authorized or executed, no buyer was contacted, no bank/provider was connected, no payment was made, no deployment occurred, and the EUR 0 budget remains unchanged.
- Added regression coverage in `tests/test_commercial_workspace.py` and extended Mission Control/pilot tests. All tests remain **NOT EXECUTED** by instruction; CI, integrated verification and deployment remain pending.
- G3-10 and G3-11 are now **IN_PROGRESS**, not PASS: an actual Owner-approved and independently reviewed pilot, complete lawful-basis/consent and data-minimization policy, legal/privacy review and evidence-backed pilot outcome remain outstanding.
