# WI Founder-Owned Autonomous Wealth & Revenue Engine

**Program status:** IN_PROGRESS — integrated specification; not an operational revenue engine.
**Owner:** Founder / Owner (FGT)
**Budget:** EUR 0 new spend unless separately approved.
**Architecture:** Cross-cutting capability spanning W2, W5, W6, W8, W10 and W11. It does not add a thirteenth wave.
**Repository boundary:** WI repository only. Whetzy remains a separate legal, technical, financial, IP and data compartment.

## 1. Mission

WI exists to create durable, founder-owned economic value through research, creation, operation and improvement of assets. It must not depend exclusively on selling consulting hours, custom agency work or personal labor.

The target operating model is a portfolio of independently validated assets and ventures: software products, applications, developer tools, educational products, digital assets, licensed intellectual property, data products where rights permit, and other lawful scalable assets. WI may also research financial markets, but investment research is distinct from operating-business revenue.

The system optimizes for verified net economic value and long-term resilience, not vanity metrics, speculative valuations, token prices, gross bookings or uncollected invoices.

This specification does not promise revenue, profitability, investment returns, business success or autonomous legal capacity.

## 2. Economic operating loop

1. **Discover:** collect public, lawfully accessible signals about problems, demand, technology shifts, underserved niches, distribution channels and potential asset opportunities.
2. **Qualify:** normalize opportunities and score evidence quality, buyer pain, willingness to pay, competition, differentiation, build effort, maintenance burden, distribution difficulty, legal/IP constraints, security exposure, capital needs and downside.
3. **Select:** rank opportunities using an explainable score plus uncertainty and confidence intervals. Preserve dissenting assessments. Never treat an LLM score as proof of demand.
4. **Validate:** define a falsifiable hypothesis, target segment, measurable outcome, zero-cost test where possible, stop rule and evidence requirements. Interviews, preorders, contracts and paid tests require the relevant Owner/privacy/legal approval.
5. **Build:** create a versioned asset in an isolated project workspace with source provenance, license review, threat model, dependency inventory, tests, reproducible build, documentation, cost envelope and rollback.
6. **Audit:** an independent reviewer checks product quality, security, license/IP, privacy, accessibility where relevant, operational burden, claims and acceptance evidence. The proposer cannot be sole approver.
7. **Release:** prepare packaging, pricing, terms, support policy, distribution plan, analytics and rollback. Public release, account creation, paid listings, advertising, customer contact, contracts and external commitments remain separately permissioned and Owner-gated.
8. **Monetize:** use approved channels such as subscriptions, one-time sales, licensing, usage-based access, marketplaces, sponsorships or other lawful models. Each channel has its own provider, fee, tax, refund, consumer-law, privacy and platform-terms review.
9. **Reconcile:** distinguish leads, trials, signed contracts, invoices, gross collections, settled cash, refunds, chargebacks, fees, direct costs, fixed costs, tax liabilities, accounting profit and legally distributable cash. Import evidence read-only first; reconcile against authoritative provider/bank statements.
10. **Allocate:** prepare proposals for operating runway, taxes/liabilities, reserves, reinvestment and founder distributions. Only legally distributable cash after reconciliations and obligations can enter a distribution proposal.
11. **Learn:** compare forecasts with actual outcomes, record failed experiments, update assumptions and opportunity priors, and preserve an auditable decision history.
12. **Compound:** reinvest only the amount approved under an explicit budget mandate; use results to improve existing assets or fund the next opportunity.

## 3. Portfolio and ownership model

Every initiative has a stable venture ID and one or more asset IDs. Each record must include:

- beneficial/legal owner and accountable human or legal entity;
- asset class, purpose, target segment and value proposition;
- source repository, immutable version/commit and artifact hashes;
- creator/contributor provenance and third-party license/IP evidence;
- dependencies, data classification, security/privacy review and threat model;
- channel, pricing model, terms, SLA/support obligations and refund/dispute policy;
- build, hosting, maintenance, acquisition and payment-processing cost model;
- revenue evidence, reconciliation status, liabilities and tax treatment status;
- permissions, approval references, budget ceiling, kill switch and rollback plan;
- lifecycle state, accountable operator and independent reviewer.

Portfolio states: IDEA → EVIDENCE_PENDING → VALIDATING → APPROVED_TO_BUILD → BUILDING → INDEPENDENT_REVIEW → APPROVED_TO_RELEASE → RELEASED → MONITORING → OPTIMIZATION. A venture may move to PAUSED, REJECTED or RETIRED; retirement preserves financial, legal, security and data-retention obligations.

A product being built, a published listing, a user signup, an invoice and collected/settled cash are separate facts. Asset valuation is never counted as revenue or available cash.

## 4. Opportunity selection and capital discipline

Each opportunity assessment records:

- source URL/reference, access date, source reliability and content hash;
- problem evidence, customer segment, market size assumptions and competitor set;
- willingness-to-pay evidence separated from opinions and search interest;
- expected build time, maintenance load, support burden and time-to-first-test;
- gross margin assumptions, payment fees, acquisition costs, churn/refund scenarios and break-even analysis;
- legal jurisdiction, licenses, privacy, consumer obligations, tax/VAT and platform restrictions;
- security, abuse, fraud, concentration, provider-dependency and reputational risks;
- downside scenario, maximum loss/exposure, kill criteria and opportunity cost;
- confidence, unknowns, reviewer dissent and next cheapest experiment.

Scoring must be explainable and versioned. Unknown values remain unknown; they are not silently set to zero. A high score cannot bypass missing rights, legal review, security gates or Owner authorization.

Initial policy is zero new spend. The engine may prefer local/open tools and no-cost distribution, but it must not describe a zero-cash prototype as zero total cost: founder time, maintenance, compliance and opportunity cost must be visible. A future operating budget must be a separate Owner-approved mandate with amount, currency, period, permitted categories, per-transaction limits, expiry, approver and kill switch.

## 5. Product and asset factory

The build pipeline must support reusable stages:

- project charter and acceptance contract;
- isolated repository/workspace and ownership metadata;
- source and dependency provenance, license and vulnerability review;
- architecture, threat model, data-flow and privacy review;
- implementation tasks assigned to principals with verified skills;
- automated tests and independent code review;
- reproducible packaging/build and artifact hashes;
- documentation, support/runbook, observability and rollback;
- release-readiness decision with explicit blockers.

Agents may autonomously perform reversible internal research and development tasks only within their existing authenticated permissions, approved mission scope, resource ceilings and data classifications. No agent may grant itself credentials, permissions, budget, production access or release approval.

## 6. Distribution and monetization

Distribution is a first-class workstream, not an assumption after coding. For every asset, compare organic discovery, search/content, community participation, marketplaces, partnerships, affiliates and direct product-led acquisition. Each route must respect platform terms, privacy, consumer law, intellectual-property rights and anti-spam rules.

Default-deny actions requiring explicit Owner approval include public publication, marketplace listing, paid promotion, outbound customer communication, account creation, acceptance of legal terms, pricing/discount commitments, contracts, refunds, payment configuration and third-party data sharing.

No deceptive claims, fake reviews, undisclosed affiliate promotion, spam, scraping of private contact details, platform manipulation, unauthorized use of third-party IP or evasion of platform limits.

A release plan must include a human support/escalation path and a way to pause sales, disable access, issue refunds where required and preserve records.

## 7. Revenue evidence, accounting and cash

The Commercial Evidence Ledger is an evidence intake/pipeline primitive, not a payment processor, bank statement or general ledger. The double-entry book is an internal accounting primitive, not statutory accounting. They must be integrated through stable source references and reconciliation IDs, not by treating one as proof of the other.

Required distinctions:
- pipeline value is not signed revenue;
- signed contract is not an invoice;
- invoice is not collection;
- payment-provider event is not necessarily bank settlement;
- gross collections are not net revenue;
- accounting profit is not distributable cash;
- unrealized asset or token appreciation is not realized income.

For each currency, preserve original amounts and source references. FX conversion requires explicit rate source, timestamp and separate accounting evidence. Refunds, chargebacks, fees, VAT/tax, liabilities, deferred revenue and reserves must be separately represented. Personal and institutional ledgers/accounts must never be pooled or cross-netted.

## 8. Founder benefit and institutional sustainability

The executive report must show separate views:
1. operating assets and institutional cash/liabilities;
2. founder-owned assets and personal cash/liabilities;
3. contribution/reputation records, which are not property or payment rights;
4. proposed versus approved budgets and allocations.

The illustrative 70% founder / 20% reinvestment / 7% reserves / 3% incentives split remains design-only. It is not an entitlement, automatic payout rule or accounting instruction. Any future distribution starts from reconciled, legally distributable cash after tax, debts, reserves, solvency and governing-document checks, followed by independent review and explicit Owner approval. No agent controls a founder account or reserve.

## 9. Financial Intelligence boundaries

Institutional market research and Founder Personal Portfolio Intelligence remain isolated from the operating-asset portfolio. Personal portfolio connectors default disconnected and, if separately configured, read-only. Market analysis, backtesting and paper trading do not constitute live trading capability.

No private keys, seed phrases, signing material or withdrawal credentials enter agent prompts, memory, source control or ordinary logs. No live trading, leverage, custody, withdrawals, transfers, token issuance or market-making is authorized by this specification.

## 10. Capability ownership and dependencies

| Capability | Existing foundation | Required integration / missing proof |
|---|---|---|
| Opportunity discovery | Venture discovery and Opportunity Engine | Sourced recurring discovery, deduplication, provenance, ranking and measured calibration |
| Validation | Venture workflow and zero-cost commercial experiments | Integrated experiment orchestration, privacy/consent gates and independent evidence review |
| Asset portfolio | Institutional Asset Registry | Venture-to-asset ownership graph, source/version binding, lifecycle automation and operational health evidence |
| Asset factory | Runtime, task scheduler, mailbox and bounded supervisor | Isolated project workspaces, repository automation, build/test/review pipeline and rollback evidence |
| Independent audit | Runtime review and contribution review primitives | Mandatory independent reviewer routing, conflict checks, security/license/product acceptance |
| Distribution | Business Studio / Marketplace design | Channel adapters, terms/privacy controls, release approval, support/refund and pause controls |
| Monetization | Commercial Evidence Ledger | Real provider/bank evidence intake, idempotent webhook/import, settlement reconciliation and lawful sales operations |
| Accounting | Double-entry accounting primitive | Entity/domain isolation, chart/tax policy, bank reconciliation, close controls and professional review |
| Capital allocation | Founder Wealth / Agent Economy policy | Cash/liability/solvency gates, budget mandates, dual control and separate institutional/personal views |
| Continuous improvement | Memory, evaluation and institutional graph | Forecast-vs-actual feedback, causal attribution, rollback and drift monitoring |

## 11. Delivery plan mapped to the existing 12 waves

- **W0:** map existing modules, branch dependencies, ownership, evidence and acceptance; no duplicate engine.
- **W1:** authenticated task execution, scoped tool permissions, cancellation, leases, idempotency and recovery.
- **W2:** Founder Direct Line, executive portfolio brief, approval inbox and alerts that distinguish proposal, queued, executed and verified.
- **W3:** provenance-aware opportunity/asset memory, forecast calibration, quarantine, retention and rollback.
- **W4:** train and independently certify agents in research, product engineering, security, distribution, finance and support.
- **W5:** recurring opportunity discovery, scoring, zero-cost experiments, stop rules and post-experiment learning.
- **W6:** isolated asset factory, independent QA, release packaging, distribution adapters and product lifecycle.
- **W7:** contribution attribution and review; no reward or property rights from reputation alone.
- **W8:** separate legal-entity ledgers, read-only financial imports, reconciliation, tax/liability/reserve reporting and period close.
- **W9:** token design remains optional and separately gated; token issuance is not a prerequisite for product revenue.
- **W10:** founder personal-wealth intelligence and institutional capital research remain separate from operating revenue.
- **W11:** deployment, monitoring, backups, restore, incident response, security review and controlled production pilot.

## 12. Acceptance criteria

This capability remains IN_PROGRESS until all relevant checks have reproducible evidence and independent review.

- FWR-01: every opportunity has source provenance, timestamp, evidence grade, uncertainty and deduplication key.
- FWR-02: opportunity score is versioned, explainable and cannot override hard legal/security/rights gates.
- FWR-03: every venture links to one or more assets with explicit owner, repository/version, license, dependencies, cost, risk and rollback.
- FWR-04: build pipeline isolates projects and records task, commit, tests, reviewer, artifact hash and release decision.
- FWR-05: proposer cannot be sole reviewer; conflicts and appeals are recorded.
- FWR-06: distribution channels have terms, privacy, fee, support, refund, tax and kill-switch review.
- FWR-07: external publication, customer contact, account creation, paid promotion, contracts and payments are default-deny and Owner-gated.
- FWR-08: invoice, provider collection, bank settlement, refund, fee, tax and accounting posting are distinct reconciled evidence states.
- FWR-09: operating and founder personal assets, accounts, liabilities and ledgers cannot cross-net or transfer implicitly.
- FWR-10: budget mandate enforces amount, currency, category, expiry, per-action ceiling, audit and revocation; default budget remains EUR 0.
- FWR-11: founder allocation is calculated only from reconciled legally distributable cash; no automated payout exists.
- FWR-12: forecast-vs-actual outcomes update calibration without rewriting historical evidence.
- FWR-13: no production, live financial execution, custody, token issuance or external commitment is inferred from documentation or a simulated record.
- FWR-14: end-to-end test proves discover → validate → build → independent review → approved release → evidence-backed collection → reconciliation → allocation proposal, with every external action gated.

## 13. Current implementation truth

Existing code and documentation provide useful foundations, but the complete cycle above is not integrated or proven. In particular, the existing commercial ledger does not contact buyers, issue invoices or accept payments; the asset registry does not provision or publish assets; the accounting primitive does not reconcile bank/provider records or file taxes; the founder-wealth policy does not create a legal entity, entitlement, wallet or payout; and the runtime remains opt-in/dormant with tests awaiting the agreed final validation phase.

Therefore:
- this document is a specification and acceptance contract, not proof of an autonomous revenue operation;
- zero capabilities are promoted to accepted by this addition;
- no revenue, user, customer, deployment or provider connection is claimed;
- no production or financial action is enabled.

## 14. Owner decision gates

Owner approval is required before any non-zero budget, public release, external communication, commercial account, paid distribution, contract, legal term acceptance, payment configuration, refund, bank/exchange connector, capital allocation, token issuance or production deployment. Qualified legal/accounting review is required where applicable. Independent security review is required before handling restricted data or financial credentials.
