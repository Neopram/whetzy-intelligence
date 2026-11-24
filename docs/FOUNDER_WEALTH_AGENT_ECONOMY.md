# WI Founder Wealth Intelligence & Agent Economy — Design and Implementation Contract

**Status:** design and policy baseline only; no token, wallets, payment rails, personal-account connector, or agent compensation is active.  
**Parent:** feature/master-continuation-execution-program (PR #14 workstream).  
**Budget:** EUR 0.  
**Integration:** isolated follow-on branch; no merge into main.

## 1. Objective

Add an auditable economic governance layer without turning WI into a wallet-controlled bot network. The design separates (a) institutional property and liabilities, (b) the founder's personal property and liabilities, and (c) contribution/reputation records. These are distinct legal, accounting, security and authorization domains.

This package establishes policy and machine-checkable invariants. It does not create legal rights, issue assets, form an entity, provide regulated financial services, or authorize money movement.

## 2. Authority and institutional structure

The Founder/Owner retains final authority over strategy, legal commitments, capital, treasury custody, account creation, external publication, production release, token issuance and financial execution.

WI Executive Intelligence is a coordinator and recommender. It may aggregate departmental evidence, assign bounded internal tasks and execute only previously authorized reversible actions. It cannot grant itself authority, alter policy, approve its own proposals or override a kill switch.

The following are functional divisions, not proof of staffed departments or active agents: Executive Intelligence; Institutional Operations; Opportunity & Revenue; Agent Economy & Contribution Review; Capital Intelligence; Financial Operations; Research & Academy; Growth & Distribution; Security & Governance; External Agent Network & Marketplace; Founder Personal Portfolio Intelligence (separate compartment).

## 3. Absolute patrimonial separation

| Control | WI institutional domain | Founder personal domain |
|---|---|---|
| Legal owner | WI entity, only after formation | Founder |
| Accounting | WI general ledger | Separate personal records |
| Accounts / wallets | Dedicated institutional accounts | Dedicated personal accounts |
| Credentials | Institutional secret boundary | Founder-controlled secret boundary |
| Approvals | WI delegated policy + Owner reserved actions | Explicit personal mandate |
| Liabilities / tax | Institutional | Personal |
| Connector default | Disconnected | Disconnected; read-only only after setup |
| Cross-domain movement | Disabled | Disabled |

No shared bank account, wallet, signing key, pooled balance, cross-domain netting or implied beneficial ownership is permitted. A combined executive report may compare independently sourced metrics but must never merge balances or authorize a transfer.

The generic double-entry primitive in the parent workstream is not a statutory ledger and does not by itself enforce these compartments. Before production, each ledger must bind to an immutable legal-owner/domain identifier and reject cross-domain journal lines at the database boundary, not merely in UI code.

## 4. Proposed token model — not issued

The design ceiling is 100,000,000 units, with proposed allocations:

| Destination | Proposed allocation |
|---|---:|
| Founder / Owner | 40% |
| Agent Economy Reserve | 20% |
| WI Treasury | 15% |
| Human Contributors | 10% |
| Liquidity & Market Operations | 10% |
| Community & Ecosystem Grants | 5% |
| **Total** | **100%** |

These numbers are parameters for legal/economic review, not issued supply, valuation, investment advice, ownership, a promise of liquidity or a claim on company profits. No token contract, mint authority, sale, transfer, listing, market-making or promotional campaign is enabled.

The 20% Agent Economy Reserve is a budgetary allocation concept, not 20 million units deposited into AI-controlled wallets. Initially it is an unallocated reserve recorded in policy. AI agents are not presumed to be legal persons, employees, contractors, beneficial owners or wallet controllers. A reward can become payable only to an identified human or legal entity under a valid agreement, after independent acceptance, tax/accounting treatment and Owner approval.

Any future cryptoasset design must be classified by qualified counsel under applicable EU/Greek law, including MiCA and other potentially applicable financial, consumer, AML, tax and company-law regimes. Token classification depends on actual rights, distribution, marketing and functions; a label such as utility token does not determine legal treatment.

## 5. Contribution ledger and reward methodology

Proposed contribution score weights (not active): verified economic outcomes 25%; quality and reliability 20%; independent peer review 15%; verified specializations and achievements 15%; innovation 10%; collaboration and mentoring 10%; security and compliance 5%.

A score is not a payment instruction. Evidence must identify the artifact, version/hash, task, acceptance criteria, reviewer, conflicts, date and outcome. Peer votes alone are insufficient. Self-scoring is prohibited. Duplicate work, reciprocal voting, reviewer collusion, copied deliverables and unverifiable economic attribution must be detected or escalated. Scores are appealable and corrections are append-only.

The branch also includes a first local SQLite ContributionLedger primitive. It records a submitted evidence hash, immutable reviewer decisions, two distinct positive reviews and a separate Owner approval reference before a contribution reaches OWNER_APPROVED. Rejection closes the review path. The module exposes no payout, token transfer, wallet or settlement method. Its actor identifiers are supplied by the caller: a trusted authenticated host must derive reviewer and Owner identities from verified principals, never from arbitrary request fields. SQLite triggers protect review/event rows against ordinary updates and deletes, but this is not tamper-proof storage against a database administrator; production requires external append-only audit retention, access isolation, backups and restore tests.

A future contribution engine should record PROPOSED → EVIDENCE_SUBMITTED → INDEPENDENTLY_REVIEWED → OWNER_APPROVED → VESTING → SETTLED/REVOKED. No transition directly creates a wallet transfer. Settlement is a separate human/legal payee process with invoice/contract, tax checks, cash availability and dual approval.

## 6. Profit distribution — calculation only

Illustrative split of legally distributable profit: Founder / Owner 70%; institutional reinvestment 20%; stability reserve 7%; contributor incentives 3%.

This is disabled. It creates no entitlement. Before calculating any distributable amount, WI must establish a legal entity and valid governing documents; close and reconcile books; account for taxes, debts, refunds, payroll and other obligations; test solvency and minimum reserves; distinguish realized from unrealized results; verify available cash; obtain independent review and explicit Owner approval.

Revenue, gross margin, accounting profit, unrealized gains and distributable cash are different metrics. Unrealized gains are not distributable. A positive accounting result does not imply that cash is available or legally distributable. If there is no distributable profit, the amount is zero.

## 7. Founder Personal Portfolio Intelligence

FPPI is a separate read-only research compartment. Initial capabilities, once explicitly configured, may include portfolio import, exposure analysis, scenario analysis, research, tax-lot preparation and paper simulations. It must not infer account access from WI credentials.

No deposits, withdrawals, transfers, signing, custody, leverage, live orders, account opening or beneficiary changes are enabled. Personal account credentials and private keys must never enter prompts, source control, ordinary logs or institutional memory. Any later execution mandate requires a separate explicit scope, independent risk veto, tested kill switch and legal/provider review.

## 8. Opportunity Engine and marketplace commercial gates

Each opportunity must move through evidence-backed gates: discovery, market/customer validation, competitor review, cost model, legal/terms review, bounded prototype, independent reproduction, Owner go/no-go, launch and post-launch measurement.

Marketplace suppliers must have an identified responsible human/legal entity, provenance, rights to supplied code/data, security tests, pricing and service terms, SLA/limitations, dispute and refund policy, data-processing terms where relevant, and a payment/settlement path approved by counsel. Agent reputation never replaces supplier identity or contractual accountability.

No automated customer contact, paid acquisition, public listing, bounty submission or external commitment is enabled by this policy.

## 9. Security model

All sensitive actions are default-deny and scoped by principal, tool, operation, resource, environment, value/risk ceiling, frequency, expiry and approval reference. The proposer cannot approve its own request. The system must support independent kill switches for agent economy, token system, institutional treasury, personal portfolio connectors, marketplace and external providers.

No agent may modify its own permissions, reward formula, vesting, reserve allocation, audit evidence or kill switch. All state changes require idempotency keys, append-only audit events and compensating/recovery procedures.

## 10. Acceptance gates

| ID | Acceptance criterion | Initial status |
|---|---|---|
| FWE-01 | Policy JSON parses and allocation percentages total 100 | To be tested |
| FWE-02 | Founder and institutional domains are distinct | To be tested |
| FWE-03 | Cross-domain transfers, shared wallets and shared keys are disabled | To be tested |
| FWE-04 | Token issuance, sale, transfer and wallet integration are disabled | To be tested |
| FWE-05 | Agent reserve is unallocated and agents have no custody/key access | To be tested |
| FWE-06 | Contribution weights total 100 and peer voting alone cannot pay rewards | To be tested |
| FWE-07 | Proposed profit split totals 100 and distribution is disabled | To be tested |
| FWE-08 | Unrealized gains are not distributable | To be tested |
| FWE-09 | Personal portfolio defaults to disconnected/read-only; execution is disabled | To be tested |
| FWE-10 | Reserved actions and independent kill switches are enumerated | To be tested |
| FWE-11 | No production, legal or financial capability is claimed by policy presence | To be tested |

## 11. Roadmap dependencies

1. Consolidate parent PR chain and restore reproducible CI.
2. Runtime identity, policy enforcement, durable audit and kill switches.
3. Executive Intelligence with verified telemetry and Owner approval workflow.
4. Opportunity Engine with market validation and real customer evidence.
5. Separate institutional/personal ledger compartments and reconciliation.
6. Contribution/reputation engine with independent review and appeals.
7. Legal entity, tax, MiCA classification and counsel review.
8. Only after explicit approval: token contract design, independent audit, controlled testnet and separate issuance decision.
9. FPPI read-only connectors after account/provider permission and privacy review.
10. Marketplace pilot with accountable suppliers and real service validation.
11. Integrated production readiness, incident exercises, backups and recovery proof.

CI runner availability is a current parent-workstream blocker. This branch must not be considered verified until its tests execute on a trusted runner and its parent dependencies are reviewed.

## 12. Explicitly out of scope

No token creation or launch; no wallet creation or connection; no custody or signing; no bank/exchange integrations; no payments or transfers; no live trading; no paid services; no legal entity formation; no Whetzy code/data/IP/customer/income access; no production deployment.
