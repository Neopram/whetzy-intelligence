# W6 — Business Studio & Marketplace
## Implementation plan — 2026-11-25

**Status:** W6.1–W6.12 implementation foundations recorded; W6 remains IN_PROGRESS and unaccepted  
**Sequence:** W0 → W1 → W2 → W3 → W4 → W5 → W6 → W7 → W8 → W9 → W10 → W11  
**Planning source:** WI 2.0 transformation candidate PR #20, CAP-06, CAP-07 and CAP-17 (Draft/unmerged)  
**Budget:** EUR 0 new spend  
**Authority:** FGT is the only final authority  
**Execution:** local repository implementation only; no tests/CI until the implementation waves are complete

## Objective

Turn the existing venture, asset, product, QA, release, commercial, order, subscription, support and accounting foundations into one coherent, evidence-led Business Studio. Add an accountable external-agent marketplace with verified capabilities, scoped work, independent deliverable review and dispute handling—without confusing a provider profile with a legal counterparty, a task with a contract, a submitted artifact with accepted work, or a payment record with legally settled funds.

W6 reuses the existing canonical services and W5 commercial evidence. It does not create duplicate asset, product, order, accounting, opportunity or decision registries.

## Package sequence

1. **W6.1 — Authenticated Business Studio control plane**
   - Define the public Mission Control API boundary for W6 services.
   - Derive actor identity from verified FGT Owner or registered internal-agent sessions; reject caller-supplied actor IDs, roles and permissions.
   - Expose bounded read models first; mutations require exact action scope, evidence reference and FGT approval.
   - Add request-size, schema, idempotency, authorization and append-only audit controls.
2. **W6.2 — Venture mandate and asset intake**
   - Reuse VentureFoundry, AssetRegistry and VentureAssetIntake.
   - Bind venture mandate, source evidence, asset ownership/rights, jurisdiction, zero-cost budget and responsible internal owner.
   - Unknown rights, legal entity, tax or jurisdiction remain BLOCKED.
3. **W6.3 — Product Studio and development planning**
   - Reuse AssetDevelopmentEngine and ProductLifecycle.
   - Bind immutable source commit, artifact digest, dependency/license inventory, data classification, version lineage and explicit non-production sandbox evidence.
   - No arbitrary code execution, production data, secrets or paid infrastructure.
4. **W6.4 — Independent QA and Founder release gate**
   - Reuse AssetReviewService and ReleaseReadinessService.
   - Require distinct artifact authors and qualified reviewers across all mandatory categories.
   - Keep release approval separate from publication/deployment; no external release adapter in W6 default mode.
5. **W6.5 — Commercial catalogue, pricing and entitlements**
   - Reuse CommercialCatalogService and canonical product versions.
   - Model one-time, subscription, usage, seat, enterprise, API and bundle price shapes as explicit drafts with currency, territory, tax/fee unknowns, entitlement and cancellation semantics.
   - Do not infer legal pricing, VAT or distributable revenue from draft terms.
6. **W6.6 — Channel governance and distribution readiness**
   - Reuse ChannelGovernanceService.
   - Record provider terms, fees, data flows, payout timing, disputes, exportability, fallback and concentration risk.
   - Listing preparation is not publication; paid channels and provider activation remain disabled.
7. **W6.7 — Order, payment and subscription integrity**
   - Reuse CommercialOrderService, SubscriptionOperations and W5 settlement/accounting bridge.
   - Keep quote, order, payment authorization/capture, provider payout, bank settlement, invoice, refund, chargeback, entitlement and journal states distinct.
   - Require injected, independently reviewed provider signature/timestamp/idempotency verifiers before event intake can be enabled.
8. **W6.8 — Privacy-minimizing customer success**
   - Harden CustomerSuccessService intake with verified principal/session and purpose-bound, pseudonymous customer reference.
   - Add retention/deletion, access scope, evidence-backed escalation and complaint/privacy incident paths.
   - No real customer contact or external support system.
9. **W6.9 — External provider identity and capability dossier**
   - Create a separate provider identity model bound to accountable human/legal provider, jurisdiction, legal/tax state, terms acceptance, data-processing role and revocation.
   - Capabilities require independently reviewed evidence, expiry, version and conflict-of-interest declaration.
   - No external identity becomes an internal WI agent or receives internal memory, secrets or unrestricted tools.
10. **W6.10 — Scoped job contract and work authorization**
    - Bind provider, capability version, exact task, deliverables, acceptance criteria, allowed tools/data, deadline, zero-cost budget, confidentiality/IP/license terms, cancellation and stop rights.
    - FGT approval is required before job activation; draft/approved-not-activated are distinct states.
11. **W6.11 — Independent deliverable verification, disputes and anti-collusion**
    - Record immutable submissions and artifact hashes.
    - Require reviewers independent from provider, task author and prior reviewer.
    - Add challenge window, dispute categories, evidence, escalation, appeal and final FGT decision.
    - Prevent reciprocal review rings, duplicate identities, self-review and reward/rights inference.
12. **W6.12 — Marketplace settlement design and Mission Control**
    - Link accepted work to W5 commercial evidence and W8 accounting prerequisites without creating a second ledger.
    - Model payable/settlement states as evidence only; no escrow, payment, transfer or legal settlement under EUR 0.
    - Extend Mission Control with venture, product, offer, channel, provider, job, review, dispute and readiness projections.

## Mandatory controls

- FGT is the sole authority for external commitments, provider onboarding, job activation, product release, channel publication and any financial action.
- Internal agent identity, external provider identity and customer identity are distinct principals and data compartments.
- Unknown legal, tax, privacy, IP/license, jurisdiction or provider-identity facts default to BLOCKED.
- No external provider can self-verify a capability or approve its own deliverable.
- No agent or provider can alter a published product version, job scope, accepted deliverable or dispute record in place.
- A marketplace job is not a payment authorization; a payment event is not a bank receipt; a bank reference is not verified settlement; accounting is not distributable profit.
- No Whetzy asset, customer, credentials, source, learner data or revenue is imported into WI.
- No paid provider, live webhook, outreach, listing, advertising, transaction, escrow or deployment without a separate exact FGT authorization and completed legal/security review.

## Sequencing and acceptance

W6.1–W6.12 may be implemented in order, reusing canonical services. A package can be recorded as implemented for sequencing while its acceptance control remains IN_PROGRESS. W6 closes for sequencing only when each package has implementation evidence and authored regression coverage. W6 is accepted only after tests actually execute, security/privacy/license/legal review completes, external identity and scoped-job lifecycle are independently verified, and an Owner-facing operational runbook exists.

## Current starting point

See `docs/W6_BASELINE_AUDIT.md`. The first implementation slice is W6.1. The known customer-support intake authentication gap is carried into W6.8. The external-agent marketplace identity/job/dispute domain is new and must not be approximated by reusing internal AgentPrincipal records.

### W6.1 implementation record — 2026-11-25

- Added `src/wi/business_studio.py` as an FGT Owner-session-authenticated, read-only projection over existing canonical venture, asset, development-plan, product-version, QA-review, release-approval, offer, channel, subscription and support tables.
- Projections are bounded to 1–200 records per category while aggregate counts are computed independently across the full canonical tables. Sensitive support summaries, customer pseudonyms, provider subscription references, channel legal-entity references and Owner session nonces are not exposed.
- RuntimeHost attaches the read model only when the constitutional FGT Owner authority is configured. Mission Control exposes `GET /api/owner/business-studio/workspace`, verifies the FGT Owner principal and rejects unauthenticated/non-Owner requests.
- Added an Owner-only Business Studio panel in Mission Control. It displays asset/venture/product/release/offer/channel/subscription/support evidence and explicitly labels the external marketplace as NOT_IMPLEMENTED.
- The projection performs no writes, provider calls, listing publication, payment, subscription mutation, customer contact, agent execution or deployment. Marketplace identity/job/dispute/settlement counts remain zero because those capabilities do not yet exist.
- Added `tests/test_business_studio.py` and an authenticated Mission Control route regression. Tests are authored but **NOT EXECUTED**.
- W6.1 remains IN_PROGRESS pending integrated route tests, full authorization review and the remaining W6 lifecycle APIs. W6.2 is next.

### W6.2 implementation record — 2026-11-25

- Added `src/wi/venture_studio.py` as an authenticated FGT facade over the existing VentureFoundry and VentureAssetIntake. It verifies the short-lived Owner session and derives `actor_id/created_by=FGT`; caller-supplied actor identity is rejected by exact payload schemas.
- The facade exposes bounded actions for zero-budget venture proposal, evidence-backed validation plan, zero-cost prototype reference, stage transition and intake of an Owner-approved venture into AssetRegistry as a PROPOSED asset.
- Venture asset intake reuses the existing VentureAssetIntake and AssetRegistry. It requires the venture to be at APPROVED_PILOT with prototype and independent audit references and retains network/publication/payment/deployment permissions disabled and external-operation quota at zero.
- RuntimeHost attaches the facade only with the canonical FGT Owner authority. Mission Control exposes `POST /api/owner/business-studio/ventures`; the UI provides an Owner-gated EUR 0 venture-hypothesis form.
- Added `tests/test_venture_studio.py` and a Mission Control route regression covering FGT identity derivation, unknown fields and nonzero budget rejection. Tests are authored but **NOT EXECUTED**.
- No venture has been created through the new UI/API in this implementation pass; no prototype was executed, no external agent/provider/customer was contacted and no asset was approved for publication. Rights/title, jurisdiction, tax and legal evidence still require independent review. W6.2 remains IN_PROGRESS.

### W6.3 implementation record — 2026-11-25

- Added authenticated Owner routes for development-plan creation and immutable product-version recording: `POST /api/owner/business-studio/development-plans` and `POST /api/owner/business-studio/product-versions`.
- The Mission Control boundary requires the constitutional FGT Owner principal, exact request field sets and a verified Owner session passed to the canonical AssetDevelopmentEngine/ProductLifecycle services. Caller-supplied actor identity is not accepted.
- Development plans can only be created for Owner-owned APPROVED assets; the canonical service binds the current asset registry version, immutable plan digest, evidence references, EUR 0 budget, no network/publication/deployment, no worker assignment and `execution=NOT_AUTHORIZED`.
- Product versions can only reference an intact, non-executed plan for the same current approved asset. The canonical service validates a lowercase SHA-256 artifact digest, monotonically increasing semantic version, dependency/license/provenance references and rollback reference. A recorded version remains `RECORDED_NOT_RELEASE_APPROVED`, with publication/deployment/distribution false.
- Extended the Owner Business Studio UI with sequential asset review/approval, zero-budget development-plan creation and immutable product-version evidence forms.
- Added Mission Control route coverage in `tests/test_mission_control.py`; existing `tests/test_asset_development.py` and `tests/test_asset_lifecycle.py` cover underlying service constraints. All tests remain **NOT EXECUTED**.
- No development plan or product version was created through the new UI/API in this implementation pass. No code was executed, no worker assigned, no artifact published/deployed and no external service connected. W6.3 remains IN_PROGRESS.

### W6.4 implementation record — 2026-11-25

- Exposed the existing AssetReviewService through `POST /api/owner/business-studio/reviews/open` and `POST /api/agent/business-studio/reviews/decision`. Opening is FGT Owner-session authenticated; each decision uses the reviewer's own runtime bearer session and the existing authoritative reviewer adapter.
- The canonical review service enforces verified artifact authorship, author self-review denial, reviewer asset scope, conflict declarations, distinct reviewers per category, immutable category decisions and evidence-bound rationale. Required categories remain FUNCTIONAL, TECHNICAL, SECURITY and LICENSE.
- Exposed the existing ReleaseReadinessService through `POST /api/owner/business-studio/releases/approve`. It requires all four categories independently approved, exact version/artifact digest match, rights evidence included in the LICENSE review, complete release manifest and an intact registered artifact.
- Mission Control now has Owner controls to open a version-bound QA case and submit a release manifest for FGT approval. Independent reviewers must use their own agent session at the dedicated decision endpoint.
- A Founder approval is recorded as `OWNER_RELEASE_APPROVED_NOT_PUBLISHED`; no listing, public publication, deployment, payment or customer access is enabled.
- Existing `tests/test_asset_review.py` and `tests/test_release_readiness.py` cover the underlying independent-review and release gates; all tests remain **NOT EXECUTED**. Integrated HTTP/agent authorization coverage, independent security/license review and actual artifact provenance verification remain residual gates.
- W6.4 remains IN_PROGRESS. No QA case or release approval was created through the new UI/API in this implementation pass; no artifact was published or deployed.

### W6.5 implementation record — 2026-11-25

- Extended the canonical CommercialCatalogService with explicit FIXED, SUBSCRIPTION, USAGE_BASED, SEAT_BASED, ENTERPRISE_LICENSE, BUNDLE and API_METERED pricing models while retaining compatibility for existing fixed/monthly/annual offers.
- Added a separate immutable commercial_offer_pricing table rather than altering or rewriting existing immutable offer rows. Pricing details, territory codes, entitlement reference, tax treatment and fee treatment are version-bound; tax/fee remain UNASSESSED until supported by jurisdiction-specific evidence.
- Added model/interval consistency checks, exact per-model field allowlists, bounded usage units, non-negative integer metering terms, seat bounds, enterprise term/commitment fields, unique bounded bundle component references and uppercase territory codes.
- Added FGT-authenticated Mission Control routes: GET /api/owner/business-studio/offers, POST /api/owner/business-studio/offers and POST /api/owner/business-studio/offers/approve. Payloads use exact field sets; caller-supplied actor identity is not accepted. Approval means APPROVED_FOR_CHANNEL_CONFIGURATION_NOT_PUBLISHED only.
- Added service regression cases for usage pricing, interval mismatch, duplicate bundle components and immutable pricing metadata. Tests are authored but **NOT EXECUTED**.
- No offer was created or approved in the live WI database. No price was published, no channel configured, no payment provider connected, no VAT/tax conclusion made and no customer contacted. W6.5 remains IN_PROGRESS pending integrated HTTP tests, UI workflow, pricing/legal review and independent verification.

### W6.6 implementation record — 2026-11-25

- Extended ChannelGovernanceService with a bounded FGT-authenticated channel inventory. Its read model omits legal-entity references while exposing the evidence references, approval state, prepared listing drafts and explicit DISABLED external-connection/publication states.
- Added Mission Control routes: GET /api/owner/business-studio/channels, POST /api/owner/business-studio/channels, POST /api/owner/business-studio/channels/approve and POST /api/owner/business-studio/listings/prepare. Mutations require the constitutional FGT Owner session and exact payload schemas. The Business Studio UI now exposes channel dossier, approval and listing-preparation forms alongside the offer draft/approval workflow.
- Channel registration still requires provider terms, fee schedule, privacy and data-processing terms, refund policy, consumer-rights review, jurisdiction review and security review. Listing preparation requires both approved channel configuration and an approved commercial offer.
- Added regression coverage for bounded inventory, privacy minimization and disabled connectivity. Tests are authored but **NOT EXECUTED**.
- No channel was registered, approved or connected in the runtime database; no listing was created or published; no provider terms, fee, payout, concentration or fallback was independently verified. No paid channel or provider integration is enabled. W6.6 remains IN_PROGRESS pending integrated HTTP tests, Mission Control UI, provider due diligence and legal/security review.

### W6.7 implementation record — 2026-11-25

- Extended CommercialOrderService with bounded Owner-only quote and order inventories. Read models omit buyer pseudonym hashes and expose order/quote evidence without representing provider payment or bank settlement as verified.
- Added FGT-authenticated Mission Control APIs for quote draft creation, quote approval marked OWNER_APPROVED_NOT_SENT, order record creation and bounded quote/order reads. Exact request schemas prevent caller-supplied actor identity.
- Order creation requires an unexpired Owner-approved quote bound to the same offer revision, currency, amount and pseudonymous buyer reference. The operation records PENDING_PAYMENT only; it does not contact a provider or initiate a charge.
- RuntimeHost still has no payment or subscription event verifier configured. No webhook intake endpoint or provider adapter was activated. Charge, capture, refund, chargeback, entitlement fulfillment and bank verification remain unavailable.
- Tests remain **NOT EXECUTED**. W6.7 remains IN_PROGRESS pending HTTP regression coverage, event-state integration, provider verifier security review, idempotency/concurrency review, subscription lifecycle integration and accounting reconciliation evidence.

### W6.8 implementation record — 2026-11-25

- Hardened the canonical CustomerSuccessService. Case intake now requires a verified internal runtime-agent session, derives the actor from that principal, requires a bounded purpose-evidence reference and accepts only a lowercase SHA-256 customer pseudonym. Optional order references must match the order's pseudonymous buyer reference.
- Added rejection of apparent email addresses and phone/account-like numeric strings in support summaries and Owner decision notes. Support inventory omits customer pseudonym hashes. No external customer identity or contact channel is integrated.
- Added bounded 365-day retention metadata for new cases, retention preview, Owner-invoked redaction of expired resolved/closed cases, legal holds and evidence-backed manual redaction. Automatic deletion remains DISABLED; legal holds block redaction; immutable event history is retained after content redaction. Legacy rows are explicitly marked as legacy/unscoped and have no inferred retention deadline.
- Added authenticated Mission Control endpoints: agent case intake; FGT-only case inventory and retention preview; FGT-only status changes, legal-hold changes, manual redaction and retention redaction. Payload schemas are exact and request bodies bounded. No external support system, email, messaging or customer contact is enabled.
- Added a Business Studio Owner panel for support case oversight and retention governance. It exposes status, legal-hold, evidence-backed redaction and Owner-triggered retention review.
- Added service and Mission Control regression coverage for forged/missing agent sessions, purpose binding, PII-like summary rejection, pseudonym minimization, privacy escalation, legal holds, terminal transitions, redaction, immutable audit events and retention preview. Tests are authored but **NOT EXECUTED**.
- No real customer data or external support records were imported. No customer was contacted. W6.8 remains **IN_PROGRESS** pending integrated test execution, independent privacy/legal review, retention-policy validation for applicable jurisdictions and security review of the redaction/audit model.

### W6.9 implementation record — 2026-11-25

- Added a separate ExternalProviderRegistry; external provider dossiers are not internal WI agents, customer identities or Whetzy identities. Dossiers retain evidence references for legal entity, accountable person, jurisdiction, legal/tax status, terms acceptance, privacy review and data-processing role, but remain DOSSIER_RECORDED_NOT_VERIFIED.
- Added versioned capability dossiers with exact tool/data-class/deliverable allowlists, bounded evidence references and future expiry. Capability review requires a verified internal Agent session, a written conflict-of-interest declaration and independent review evidence. A conflicted reviewer cannot approve a capability.
- FGT can approve a positively reviewed capability only as OWNER_APPROVED_NOT_AUTHORIZED. Provider identity remains unverified, external authentication is not configured, and provider activation, runtime access, jobs and payment rights remain denied.
- Added append-only provider events and review records, bounded privacy-minimizing inventory, monotonic capability versioning and FGT revocation that cascades to all capabilities.
- RuntimeHost provisions the registry only with FGT Owner and runtime-session authorities. Mission Control exposes FGT-only dossier/capability creation, inventory, approval and revocation plus Agent-authenticated independent capability review. Business Studio includes provider/capability controls.
- Added service and HTTP regression coverage for authentication, scope allowlists, conflict declarations, independent review, Founder approval boundary, revocation and privacy-minimizing inventory. Tests are authored but **NOT EXECUTED**.
- No external provider was contacted, onboarded or authenticated; no legal/tax status was independently verified; no capability was activated; no job or payment authority was granted. W6.9 remains **IN_PROGRESS** pending provider identity verification, due diligence, independent security/legal/privacy review and integrated verification.

### W6.10 implementation record — 2026-11-25

- Added MarketplaceJobContracts as a separate zero-budget job-contract ledger. Drafts bind a provider and exact capability version to bounded task scope, deliverable allowlists, acceptance criteria, deadline, EUR 0 budget, confidentiality, IP/license and cancellation/stop-rights evidence.
- Job creation and Founder approval re-check the provider and capability state inside a serialized SQLite transaction. Revoked, expired or downgraded capabilities cannot be used to create or approve a job. Deliverables cannot exceed the capability's explicit allowlist.
- Contract terms are immutable; job status changes are separately audited through append-only events. FGT may approve a draft only to OWNER_APPROVED_NOT_ACTIVATED or cancel an unactivated draft.
- There is intentionally no activation, external assignment, provider login, work dispatch, data transfer, escrow, payment or execution endpoint. Capability scopes remain PUBLIC-data-only; direct contact data is rejected in contract text.
- RuntimeHost, Mission Control and Business Studio expose the contract draft, approval, cancellation and inventory workflow. Tests authored in tests/test_marketplace_job_contracts.py and tests/test_mission_control.py; **NOT EXECUTED**.
- No provider was contacted or assigned work; no job was activated and no money or data was transferred. W6.10 remains **IN_PROGRESS** pending provider identity/legal verification, independent contract/IP/privacy review, anti-collusion controls, integration verification and a separately authorized operational phase.

### W6.11 implementation record — 2026-11-25

- Added MarketplaceDeliverableAssurance with immutable artifact-submission metadata (reference and SHA-256 only), qualified internal reviewer decisions, mandatory conflict declarations, immutable review/event records, dispute opening and FGT-only dispute resolution.
- Reviewers require a qualified QA, security, legal-compliance or global-audit department. A capability reviewer cannot review a deliverable for the same capability/provider. Duplicate reviewer decisions for the same submission are blocked.
- Acceptance is not granted by a reviewer decision; payment remains disabled. FGT dispute outcomes are separately recorded. Core dispute evidence cannot be edited or deleted.
- Submission intake fails closed unless the related job is ACTIVE. W6.10 intentionally has no activation endpoint, so no real submission can currently be recorded. This is a prepared governance framework, not a functioning live marketplace review cycle.
- Mission Control exposes Owner inventory, gated submission intake, Agent review and FGT dispute routes. Business Studio shows the read-only assurance state and dispute controls.
- Regression tests authored in tests/test_marketplace_deliverable_assurance.py and tests/test_mission_control.py; **NOT EXECUTED**.
- Anti-collusion is not fully accepted: the current controls enforce reviewer qualification, one review per reviewer/submission, conflict declarations and separation from capability review. Reciprocal-review graph analysis, duplicate-provider identity detection, reviewer concentration monitoring and independent red-team review remain open. No work, deliverable, acceptance or payment occurred. W6.11 remains **IN_PROGRESS**.

### W6.12 implementation record — 2026-11-25

- Extended the canonical BusinessStudioWorkspace read-only snapshot to include external provider dossiers, capability dossiers, zero-budget marketplace job contracts, submission metadata and disputes, with bounded rows and global counts.
- Mission Control's existing FGT-only Business Studio workspace endpoint now exposes the integrated marketplace projection. Business Studio UI reports dossier/job/submission/dispute counts and shared W5 settlement-evidence references.
- Settlement reporting deliberately reuses existing W5 commercial bank-statement and reconciliation records as references only. No duplicate marketplace ledger, payable, escrow, payment, settlement, revenue or profit record was created.
- Readiness is explicitly FOUNDATIONS_IMPLEMENTED_NOT_OPERATIONAL. Provider authentication, legal verification, capability activation, job activation, work dispatch, publication, customer contact and financial actions remain disabled.
- Updated Business Studio tests to cover the new projection and disabled boundaries. Tests authored but **NOT EXECUTED**.
- W6.12 remains **IN_PROGRESS** pending complete HTTP integration verification, independent security/legal/accounting review, reconciliation evidence validation and all upstream W6 controls. This is not an operational Marketplace launch.
