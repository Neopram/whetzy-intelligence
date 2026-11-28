# WI Institutional Structure and Business Ventures & Revenue

**Decision record:** 2026-11-28  
**Status:** target operating model approved for architecture planning; not a legal-entity creation or operational activation.  
**Authority:** Founder / Owner (FGT).

## 1. Institutional purpose

WI is a private, Owner-controlled intelligence and operating institution that manages the Owner's portfolio of projects, businesses, research programs and investments. It must both operate the institution itself and develop independently accountable commercial ventures.

The target model has three distinct layers:

1. **WI Institutional Operations** — strategy, portfolio oversight, missions, governance, identity, security, finance controls, resources, institutional memory, quality and continuity.
2. **WI Business Ventures & Revenue** — discovers, validates, builds, commercializes and operates revenue-generating ventures and services for the Owner's portfolio, under institutional controls.
3. **Portfolio businesses and assets** — separately accountable products, companies, services, IP and investment/research vehicles. Whetzy is one independent portfolio business, not a WI department to be absorbed.

These are organizational/accountability boundaries. They do not create companies, legal entities, bank accounts, tax registrations, contracts or operational authority.

## 2. WI Business Ventures & Revenue mandate

**Mission:** identify commercially viable opportunities; validate customer demand; create products and services; acquire and serve customers through approved channels; measure collected revenue and contribution economics; improve, scale or sunset ventures.

### Six commercial studios

| Studio | Mandate | Existing WI capabilities to reuse |
|---|---|---|
| AI Automation Studio | Workflow automation, AI agents, internal tools and integrations | business-automation, Core/Engineering, model and connector gateway |
| Market Intelligence | Market/customer/competitor research, opportunity signals and evidence | market-intelligence, research-ventures, ResearchIntelligence |
| Digital Solutions Studio | Custom software, web applications, APIs and technical delivery | Engineering, Asset Development, Product Lifecycle, QA |
| Creative & Growth Studio | Brand/content production, acquisition, SEO, campaigns and distribution | creative-media, growth |
| Business Intelligence as a Service | Analytics, dashboards, forecasting and decision-support deliverables | data-science, Research & Intelligence, analytics services |
| Digital Products & Micro-SaaS | Repeatable digital products, subscriptions and micro-SaaS ventures | micro-saas, Venture Foundry, Asset Registry, Product Lifecycle |

These are studios/business lines within the division, not six additional departments or six automatically staffed teams. Existing department IDs, security compartments and runtime principal mappings remain stable unless a separately reviewed migration proves necessary.

## 3. Relationship to existing departments

The division is an accountability and portfolio overlay over shared departments and services; it must not duplicate capabilities simply to reflect a new chart.

- **Commercial accountability:** Business Ventures & Revenue owns venture-level outcomes, offer design, customer value, commercial pipeline and delivery economics within approved mandates.
- **Shared service providers:** Research, Engineering/Product, Creative & Media, Growth, Finance, Governance/Risk, Quality/Audit and Security provide capabilities under explicit mission scope and compartment controls.
- **Research independence:** research teams may falsify or reject a commercial thesis; commercial leadership cannot rewrite evidence or suppress independent review.
- **Audit independence:** auditors do not own the commercial targets they audit and cannot approve their own work.
- **Capital discipline:** every venture has a bounded EUR budget, cost model, kill criteria and Owner-approved stage gates. EUR 0 remains the default until a specific budget is approved.
- **No implied staffing:** department entries, studio definitions, agent profiles and UI presence do not prove active personnel, qualified capability or a running service.

## 4. Venture lifecycle and accountability

Every venture must have a durable record with venture ID, accountable studio and sponsor; problem, target customer and evidence; offer, scope, pricing hypothesis and delivery model; stage, acceptance and kill criteria; jurisdiction/legal assumptions and compliance review; data classification and consent obligations; resource budget and Owner grants; revenue model; separately represented booked, invoiced, settled, collected, refunded and recognized amounts; contribution margin, CAC, retention, support burden and Owner-hours saved where measurable; delivery quality, customer outcomes, incidents and decision history.

Lifecycle: signal → thesis → discovery → validation → prototype → pilot → business case → Owner ratification → bounded launch → measured operation → scale / pivot / sunset.

A lead, forecast, paper trade, draft invoice, provider event or accounting entry is not collected cash. Current WI accounting and revenue-assurance primitives must not be represented as tax-certified accounting, bank reconciliation or legal financial statements.

## 5. Whetzy separation

Whetzy remains an independent portfolio business/product and a separate security, data and commercial compartment.

- No commingling of Whetzy revenue, cash, customer lists, credentials, legal commitments, intellectual property or production permissions with WI or another venture.
- Initial WI↔Whetzy access remains read-only and evidence-limited.
- Whetzy product changes, customer-impacting actions, production releases, external communications and data exports require the applicable explicit Owner approval.
- Whetzy's product council, product quality and business accountability remain distinct.
- WI may provide shared services only under a scoped, logged, approved service mandate; no blanket access or implied ownership.

## 6. Financial Intelligence and trading boundary

Financial Intelligence/AQIL remains a separate research and capital-intelligence function, not a revenue studio and not a source of assumed operating income. Research, historical analysis and paper portfolios remain distinct from live orders, custody and money movement. Any future live trading or wallet action requires a separate legal, risk, technical and Owner authorization gate; agents never receive private keys or signing authority.

## 7. Governance and approvals

FGT retains strategy, capital allocation, legal commitments, contracts, pricing exceptions, account creation, paid subscriptions, external outreach/publication, customer-impacting actions, production deployment, custody and money movement. Agents may research, draft, prototype in isolated environments, analyze and prepare recommendations within exact grants. Default-deny, least privilege, compartment isolation, budget reservation, audit evidence, independent review and kill switches apply throughout. No autonomous public claims, guaranteed revenue, spam, impersonation, unlawful data acquisition or unsupported financial advice.

## 8. Implementation approach

1. Preserve existing department IDs and access-control semantics.
2. Introduce division/studio taxonomy as a non-authorizing portfolio/accountability layer.
3. Map each venture, mission and asset to one accountable studio and shared-service dependencies.
4. Add venture-level economics and evidence requirements without confusing the resource-budget ledger with double-entry accounting.
5. Connect opportunity discovery, Venture Foundry, product lifecycle, commercial evidence, customer success, revenue assurance and accounting through tested contracts.
6. Add Owner dashboards only after API contracts and persisted event semantics are verified.
7. Pilot one low-cost service/product at a time; do not activate all six studios simultaneously.

## 9. Acceptance criteria

This model is not implemented merely by this document. It becomes implemented only when a machine-readable division/studio registry and schema exist; mappings validate against department IDs and compartments; venture records enforce accountable owner, stage gates, evidence, budget and legal/privacy review; revenue states are separately represented and reconciled; Whetzy isolation has automated negative tests; commercial lifecycle has exact-SHA unit, integration and browser E2E evidence; reporting distinguishes implemented, integrated, verified, piloted and operational; and Owner approval/rollback paths are tested.

No production, revenue or legal maturity claim follows from this design record.


## 10. Canonical machine-readable institutional overlay

The repository already contains the canonical institutional division and studio staffing registries. They are the single source of truth; no duplicate division taxonomy or department IDs are introduced.

- `config/institutional_divisions.json` — the two institutional divisions, shared-service mapping, portfolio businesses and institutional invariants.
- `config/institutional_divisions.schema.json` — structural contract for the institutional division and portfolio boundary registry.
- `config/venture_studio_staffing.json` — the six Business Ventures & Revenue studios, vacant lead roles, candidate talent pools, zero-budget staffing policy and venture accounting boundary.
- `config/venture_studio_staffing.schema.json` — structural contract for the staffing blueprint.
- `tests/test_institutional_division_model.py` — regression contract proving department references exist, the commercial division adds no new department ID, all six studios remain unstaffed, and Whetzy/Financial Intelligence boundaries remain separate.

The business division uses shared-service departments rather than duplicating departments. Its commercial-director role remains vacant; candidate profile IDs are not assignments, qualified staffing or runtime principals. The staffing blueprint has no active assignments and a EUR 0 default budget.

This is a machine-readable organizational model, not an operational business unit. It does not create legal entities, contracts, bank accounts, customer permissions, venture budgets, runtime grants or production authority. Venture-level P&L, client contracts, commercial delivery automation, customer-facing BIaaS isolation and recurring-revenue operations remain future acceptance work.
