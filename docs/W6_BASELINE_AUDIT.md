# W6 — Business Studio & Marketplace
## Baseline audit — 2026-11-25

**Repository:** `Neopram/whetzy-intelligence`  
**Working branch:** `feature/master-continuation-execution-program`  
**Baseline HEAD at audit start:** `02fece59599b1ef37585bd66d69f57838f52d0d7`  
**PR:** #14, Draft, open, unmerged  
**Budget:** EUR 0 new spend  
**Audit type:** static source, host-wiring, route and test-inventory inspection; no tests or CI executed

## Authoritative sequencing reference

The dependency-safe 12-wave order is recorded in the WI 2.0 master transformation candidate on PR #20 (`program/wi-2.0-master-transformation`), still Draft and unmerged. It places W6 Business Studio & Marketplace after W5 Opportunity Engine and before W7 Agent DAO. PR #20's CAP-06, CAP-07 and CAP-17 acceptance requirements are treated as a planning reference, not as merged or accepted functionality. No competing acceptance registry is created on PR #14.

W6 exit target: isolated product/service lifecycle and secure external-agent job, verification and settlement-design workflow. A provider configuration or simulated transaction is not a live marketplace, sale or settlement.

## Existing canonical foundations found on PR #14

| Capability | Existing implementation | Current boundary / gap |
|---|---|---|
| Venture pipeline | `src/wi/venture.py` — VentureFoundry | Evidence/stage records only; no incorporation, buyer contact, publishing, spend or deployment |
| Asset inventory | `src/wi/asset_registry.py` — AssetRegistry | Canonical asset records and lifecycle/health evidence; registration is not provisioning or live health |
| Development planning | `src/wi/asset_development.py` — AssetDevelopmentEngine | Owner-gated plans only; no worker assignment, code execution, infrastructure or spend |
| Product versioning | `src/wi/asset_lifecycle.py` — ProductLifecycle | Immutable evidence-linked artifact/version records; no execution or distribution |
| Independent QA | `src/wi/asset_review.py` — AssetReviewService | Reviewer/authorship authority adapters and category decisions; review is not release |
| Release gate | `src/wi/release_readiness.py` — ReleaseReadinessService | Founder-gated readiness record; no publish/deploy |
| Offer catalogue | `src/wi/commercial_catalog.py` — CommercialCatalogService | Immutable release-bound offer and channel-configuration approval; no live listing or payment |
| Order/payment evidence | `src/wi/commercial_orders.py` — CommercialOrderService | Quote/order/payment/payout evidence; provider verifier is injected and absent by default |
| Channel governance | `src/wi/channel_governance.py` — ChannelGovernanceService | Owner-governed channel records and unpublished listing preparation; no external publishing |
| Subscription lifecycle | `src/wi/subscription_operations.py` — SubscriptionOperations | Evidence-led state projection; provider event verifier is optional and no provider action is performed |
| Customer support | `src/wi/customer_success.py` — CustomerSuccessService | Pseudonymous support case ledger and Owner updates; intake currently has no session parameter and no Mission Control route |
| Accounting | `src/wi/accounting.py` and W5 reconciliation bridge | Canonical double-entry journal and evidence bridge; not statutory/tax approval or proof of bank funds |

These services are already constructed or exposed in the RuntimeHost service map. They must be reused rather than replaced with new catalog, product, order, accounting or venture registries.

## Integration findings

1. RuntimeHost constructs the existing Venture Foundry, Asset Registry, Asset Development, Product Lifecycle, Asset Review, Release Readiness, Commercial Catalog, Commercial Orders, Channel Governance, Subscription Operations and Customer Success services.
2. A static scan of `src/wi/mission_control.py` found no service-specific route references for these W6 services. They are host-wired but not yet exposed as a coherent authenticated Business Studio workflow in Mission Control.
3. W5.10's Owner-only commercial workspace already projects ventures, offers/quotes, orders, payout/accounting evidence and decisions. W6 should extend that projection or add focused panels without duplicating W5 canonical data.
4. No external-agent marketplace/job/dispute implementation was found in the PR #14 tree: no accountable external-provider identity record, capability verification dossier, scoped job contract, deliverable acceptance/dispute state machine or anti-collusion controls.
5. No live marketplace, payment, subscription, store, advertising or distribution provider is connected. Provider event verifiers are not configured. No customer outreach or external commitment is authorized.
6. CustomerSuccessService currently accepts `open_case` without a verified session, although case updates are Owner-authenticated. This must be hardened before any route or intake adapter exposes it.
7. Existing test files include venture, asset registry/development/lifecycle/review, release readiness, commercial catalog/orders, channel governance, subscription operations and customer success coverage. All are authored source only; none is claimed as executed in this audit.

## Principal W6 gaps

- One authenticated Mission Control facade for the complete venture → asset → version → independent QA → release → offer → channel → order → entitlement → support lifecycle.
- Exact role separation between Founder, internal agent, external provider human/legal entity and customer; no caller-supplied identity or capability claims.
- External-provider onboarding with identity/accountability evidence, legal/tax/jurisdiction state, sanctions/compliance review where applicable, privacy notice and revocation.
- Independently verified capabilities and artifact provenance; no self-issued certifications or untrusted claims treated as verified.
- Scoped job contracts with explicit deliverables, allowed data/tools, deadlines, zero-cost budget ceiling, acceptance criteria, stop/cancel rights and Owner approval.
- Deliverable review, conflict-of-interest/anti-collusion checks, disputes, appeal and immutable outcome records.
- Entitlements bound to exact product versions and orders, idempotent provisioning/revocation and recoverable state; no provider call without verified signed events.
- Customer-support intake authentication, purpose limitation, data minimization, retention/deletion and high-impact escalation.
- Channel-specific terms, fees, data flows, payout timing, disputes, exportability, fallback and concentration risk before any listing.
- End-to-end Mission Control projections and authored regression coverage; independent security/privacy/license/legal review and integrated tests remain required before acceptance.

## Safety and sequencing constraints

- EUR 0 new spend; local-first implementation only.
- No external provider credentials, live webhooks, marketplace onboarding, buyer/provider contact, public listing, advertising, payment/refund, production execution or deployment.
- No external agent receives access to Whetzy, Founder credentials, secrets, internal memory or unrestricted runtime tools.
- Whetzy remains a separate legal, technical, financial and data compartment.
- W6 is not accepted until automated tests actually run, security/privacy/license reviews pass, external-provider identity and job lifecycle are independently verified, and a complete Owner-facing runbook exists.
