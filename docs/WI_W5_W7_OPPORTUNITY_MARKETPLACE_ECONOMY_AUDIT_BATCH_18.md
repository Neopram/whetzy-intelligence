# WI W5–W7 Opportunity, Business Studio, Marketplace and Agent Economy Code Reality Audit — Batch 18

**Date:** 2026-11-26  
**Code baseline:** PR #14 implementation branch at `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Scope:** OpportunityRegistry, ResearchIntelligence, VentureFoundry/VentureStudio, BusinessStudio/CommercialWorkspace, commercial orders, marketplace contracts/assurance and agent contribution/reward simulation.

## 1. W5 — Opportunity discovery is a set of foundations, not an autonomous discovery engine

### OpportunityRegistry
`OpportunityRegistry` is a strong authenticated registry:
- Agent session required for agent-created discovery records; Owner session for eligibility assessment;
- per-agent visibility, bounded list, evidence refs/source hash and expiry;
- Owner eligibility assessment and append-only review events;
- external actions hard-coded false.

**Integration gap:** RuntimeHost constructs it, but the inspected Mission Control routes do not expose an opportunity create/list/assess endpoint and no AgentRuntime tool is registered to call it. The Business/Commercial workspaces read opportunity tables for summaries, but do not make the registry an active agent workflow.

### ResearchIntelligence
`ResearchIntelligence` records sources, claims, evidence relations, independent publisher groups and Owner promotion. It reports:
- `web_fetcher=NOT_CONFIGURED`;
- `automatic_memory_ingestion=false`.
Its methods accept raw actor/reviewer/owner IDs rather than verified sessions. It is instantiated by Mission Control but only its aggregate `summary` is exposed; no source/claim/evidence/review/promote API routes were found. This is a local evidence registry, not an active web-research or claim-verification agent.

A separate `PublicWebResearch` service is exposed through an Owner-authenticated research-search route; it depends on Tavily and the provider catalog is disabled in current configuration.

### Route naming discrepancy
`GET /api/ventures` returns `ResearchIntelligence.summary()` (source/claim counts), not a VentureFoundry/venture list. This route should be renamed to a research summary route or wired to a real venture projection; clients must not interpret it as a venture inventory.

### VentureFoundry / VentureStudio
- VentureStudioService is FGT-authenticated and exposes Owner-controlled venture/asset actions.
- VentureFoundry itself accepts raw actor_id values and relies on the service wrapper.
- A zero-budget pilot transition is guarded by Owner identity and a non-empty evidence reference.
- Independent audit/prototype evidence references are opaque strings; the service does not resolve them to signed review artifacts or a ratified GovernanceEngine decision.
- Venture stage state is updated in SQLite and the EventLedger append occurs separately, leaving a failure window where stage changes but the event is missing.
- The service records proposals and stage changes; it does not deploy, publish, contact customers or execute a paid pilot.

**W5 closure:** wire OpportunityRegistry into an authenticated Agent/Owner workflow; connect PublicWebResearch to a rights-cleared enabled provider; bind evidence refs to verified source/artifact digests and independent reviewer decisions; make venture state+ledger transactional; keep pilots zero-budget and non-executing until separately approved.

## 2. W6 — Business Studio and Marketplace are internal control workspaces, not an operating marketplace

### BusinessStudioWorkspace / CommercialOpportunityWorkspace
Both are Owner-authenticated read projections. BusinessStudio reports:
- status `FOUNDATIONS_IMPLEMENTED_NOT_OPERATIONAL`;
- budget ceiling EUR 0;
- provider onboarding/authentication/capability activation disabled;
- external Agent runtime access, job activation, work dispatch, public listing, payment, subscription, customer contact, deployment, financial actions and publication disabled.

CommercialWorkspace similarly reports no buyer contact, payment provider, bank connection, external effects, pilot execution or financial actions. Payout totals are recorded evidence, not bank-verified receipts or recognized revenue.

### Commercial catalogue and channels
- `CommercialCatalogService` is FGT-authenticated. Offers can be created and approved for channel configuration only; the resulting state is `APPROVED_FOR_CHANNEL_CONFIGURATION_NOT_PUBLISHED`.
- `ChannelGovernanceService` records provider terms, fees, privacy/data-processing terms and listing drafts. It explicitly never publishes; listing state is `LISTING_READY_NOT_PUBLISHED` and external connection/publication are disabled.
- Product/asset release approval is separate from public publication.

### MarketplaceJobContracts
- Owner-authenticated draft creation, draft approval and cancellation;
- approved draft state is `OWNER_APPROVED_NOT_ACTIVATED`;
- no activation/dispatch method exists in the inspected service;
- list response hard-codes execution/provider contact/payments disabled and budget EUR 0;
- provider capability is checked against the ExternalProviderRegistry, but no external provider is verified/activated in current config.

### MarketplaceDeliverableAssurance
- Owner records a submission; this is not an authenticated external-provider submission path.
- Agent reviewer token is required to review; conflict declaration and evidence refs are recorded.
- dispute open/resolve is Owner-gated.
- A submission requires a job in ACTIVE state, but the job service does not expose activation and the workspace explicitly reports job activation disabled.
- No provider can authenticate, submit, receive payment or dispatch work through the current application.

### CommercialOrderService
- Owner-authenticated quote/order/settlement/fulfillment-intent operations.
- Optional PaymentEventVerifier exists, but RuntimeHost constructs the service without a verifier; payment webhook verification is unavailable.
- Quotes are Owner-approved but NOT_SENT; no buyer contact.
- Payment event processing is unavailable without an injected verifier.
- Settlement returns `PAYOUT_EVIDENCE_RECORDED_NOT_BANK_VERIFIED` and `bank_verified=false`.
- Fulfillment creates `PENDING_OWNER_APPROVED_ADAPTER_NOT_DELIVERED` intent; no fulfillment adapter is connected.
- No payment processor, bank connection, subscription provider, customer messaging or actual settlement is configured.

### Subscription and customer success
- `SubscriptionOperations` is evidence-led and requires a provider event verifier, but RuntimeHost does not inject one. Provider-side cancellation is never invoked; Owner cancellation records a request only.
- `CustomerSuccessService` accepts internal agent-opened cases and Owner updates/holds/redaction; external contact is disabled and automatic deletion is disabled. Retention/redaction is an explicit Owner action.
- `CommercialSettlementReconciliation` supports manual statement-line evidence, authenticated Agent review and Owner matching; it explicitly does not connect to a bank, verify bank authenticity, move funds or certify statutory accounting.
- `RevenueAssurance` is read-only and always reports bank verification false.

**W6 closure:** maintain the current hard-disabled posture; implement provider identity and scoped capability verification, authenticated provider submission, signed payment webhook adapter, bank statement authenticity/reconciliation, fulfillment adapter, subscription lifecycle and customer support only as separate Owner-approved integrations. Add replay, refund, chargeback, duplicate webhook, currency/fee and failure-recovery tests.

## 3. W7 — Agent Economy is non-financial recognition simulation only

### AgentContributionProjection
- Owner-authenticated snapshot over canonical EventLedger;
- counts independent assessments and non-financial points;
- flags void/integrity issues;
- explicit policy: no transferable points, token balances, cash/payables, permission changes or Whetzy/external provider contributions;
- reputation scalar is `NOT_COMPUTED`.

### AgentRewardSimulator
- calculates equal, evidence-weighted and capped allocations;
- returns `SIMULATION_ONLY_NOT_AWARD`;
- no award, career event, entitlement, payment, transfer, token balance or financial value is created.

### AgentEconomyPolicyRegistry
- Owner creates, approves for simulation and suspends policy versions;
- response hard-codes `award_execution=DISABLED` and `NON_FINANCIAL_RECOGNITION_ONLY`;
- no live reward execution method exists.

### ContributionIntegrityAnalyzer
- Owner-only analysis of ledger-backed review events;
- detects self-review, duplicate evidence references, reciprocal review pairs and reviewer concentration;
- explicitly treats flags as triage, not proof;
- automatic sanctions, score changes and permission changes are false; human review required.

**Integration gap:** RuntimeHost constructs the projection using agent IDs from runtime principals. The runtime principal manifest is empty, so the current projection has no active runtime agents. Contributions also depend on actual independently assessed event records, not profile roster names or simulated task counts.

**W7 closure:** retain non-financial simulation. Add a verified task/result/evidence-to-contribution pipeline, explicit human adjudication and anti-gaming review before any recognition record. Do not add tokens, transferable balances, payroll, custody or financial entitlements in this wave.

## 4. W5–W7 cross-cutting findings

1. OpportunityRegistry exists and is authenticated, but no Mission Control or runtime tool path exposes it to agents.
2. ResearchIntelligence is a raw-ID local registry with no active web fetcher or write API; its public route is misnamed `/api/ventures`.
3. VentureFoundry relies on raw actor IDs behind an Owner wrapper, accepts opaque evidence refs and has a DB/event transaction gap.
4. BusinessStudio and CommercialWorkspace explicitly report foundations implemented but not operational.
5. Marketplace approved drafts cannot be activated or dispatched; no external provider is verified.
6. PaymentEventVerifier and SubscriptionEventVerifier are optional but not injected; no payment/subscription webhook is operational.
7. Settlement evidence is not bank verified; fulfillment is intent only; customer contact is disabled.
8. Agent economy has no live award method; only non-transferable simulation.
9. No production customer contact, public listing, paid pilot, payment, subscription, settlement or provider work dispatch is enabled.

## 5. W5–W7 status

| Capability | Code reality |
|---|---|
| OpportunityRegistry | IMPLEMENTED_AUTHENTICATED_FOUNDATION; not exposed in app/runtime agent workflow |
| ResearchIntelligence | IMPLEMENTED_LOCAL_EVIDENCE_REGISTRY; no web fetcher/write API; raw-ID methods |
| Public web research | OWNER_ROUTE_EXISTS; Tavily disabled |
| VentureFoundry/VentureStudio | IMPLEMENTED_OWNER_GATED; evidence refs opaque; no deployment/pilot execution |
| Business Studio | OWNER_READ_WORKSPACE; explicit NOT_OPERATIONAL controls |
| Commercial catalogue/orders | OWNER_GATED_LOCAL_RECORDS; no external publication/payment |
| Marketplace contracts | DRAFT/OWNER_APPROVED_NOT_ACTIVATED; no activation method |
| Deliverable assurance | INTERNAL_OWNER/AGENT_REVIEW; no external provider submission |
| Settlement/revenue | EVIDENCE_ONLY; not bank verified or recognized revenue |
| Agent contribution projection | LEDGER_DERIVED_NON_FINANCIAL |
| Agent reward | SIMULATION_ONLY_NOT_AWARD |
| Agent DAO/token economy | NO_LIVE_TRANSFER_OR_BLOCKCHAIN_EXECUTION |

No provider was onboarded, no customer contacted, no offer published, no job activated, no payment or payout executed, and no token/reward transferred in this audit.
