# W9 — Token Readiness
## Implementation plan — 2026-11-25

**Status:** BASELINE AUDITED; implementation not yet accepted  
**Sequence:** W0–W8 → W9 Token Readiness → W10 Founder Wealth & Capital Intelligence → W11 Production Integration  
**Budget:** EUR 0 new spend  
**Authority:** FGT is the sole final authority  
**Scope:** research, design, deterministic simulation and evidence preparation only  
**Source of truth:** continuation branch plus W9 baseline audit; unmerged PR #16–#18 are reference candidates only

## Objective

Prepare WI to make a well-informed, legally accountable, technically secure decision about whether a token should exist at all. W9 is not a token launch. It must be equally capable of concluding NO-GO, DEFER or DESIGN_ONLY. It must never optimize toward issuance merely because a token proposal exists.

The system may research token models, classify possible rights, model supply/allocation/vesting scenarios, specify a contract, organize independent reviews, record voluntary internal interest and simulate hypothetical markets. It may not issue or distribute a token, solicit investment, accept funds, create wallets, sign transactions, deploy contracts, list assets, provide liquidity or trade.

## Design principles

1. **No-token is a valid outcome.** The system must compare non-token alternatives such as ordinary software licensing, subscriptions, non-transferable recognition, cooperative/contractual structures and no economic instrument.
2. **Legal rights precede tokenomics.** Classification follows actual rights, functions, distribution, governance and marketing—not the token name or a utility label.
3. **No agent ownership assumptions.** Internal agents cannot be presumed legal persons, beneficial owners, employees, contractors, investors or token holders.
4. **No inherited financial authority.** W7 points are non-financial; W8 accounting is WI_OPERATING-only; neither creates token rights or treasury authority.
5. **Evidence, not labels.** A source URL/digest is provenance metadata, not proof of truth or legal sufficiency.
6. **Decimal-only numeric handling.** No binary float for supply, price, allocations, vesting, quantities or simulated P&L.
7. **Separate compartments.** Founder personal property, WI institutional property, Whetzy property, non-financial agent merit and any hypothetical token model remain isolated.
8. **Fail closed.** Unknown issuer, rights, jurisdiction, custody, tax, AML, security, audit or disclosure facts block readiness.
9. **Human reserved actions.** FGT alone may authorize any future legal commitment, public offer, deployment, issuance, sale, distribution or financial operation through a separate later mandate.
10. **No zero-cost fiction.** A local simulation can cost EUR 0 in cash while a real launch has gas, audit, legal, compliance, liquidity, tax, operations and maintenance costs.

## Package sequence

### W9.1 — Token charter and non-token alternatives
- Create a versioned FGT-authenticated proposal registry with immutable proposal revisions and exact schemas.
- Record purpose, target users, intended rights, issuer hypothesis, jurisdiction hypotheses, distribution model, governance, transferability, utility dependencies, funding assumptions and sunset/termination.
- Require a documented comparison against non-token alternatives and a falsifiable reason a token is necessary.
- Default state is RESEARCH_ONLY; no proposal is launch-ready by construction.

### W9.2 — Legal classification and jurisdiction dossier
- Record potentially applicable jurisdictions, target persons, offer type, admission-to-trading assumptions, rights and economic functions.
- Require qualified independent counsel evidence, conflicts declaration, source date and scope.
- Track EU MiCA and any relevant financial-services, consumer, AML/CFT, sanctions, tax, company, privacy and advertising questions as review gates, not automated legal conclusions.
- UNKNOWN/UNASSESSED remains BLOCKED. A reviewer reference is not a legal opinion unless the underlying deliverable is actually verified.

### W9.3 — Issuer, ownership and governance boundary
- Identify the proposed accountable human/legal issuer, beneficial ownership, governing documents, decision rights, conflicts, liabilities and jurisdiction.
- Prohibit an AI agent or WI itself from being represented as a legal issuer absent an actual valid entity and mandate.
- Keep Founder personal and WI institutional assets, liabilities, wallets, books and keys separate; keep Whetzy fully excluded.
- Require an explicit no-token/no-issuer outcome if no lawful accountable issuer is evidenced.

### W9.4 — Tokenomics and allocation scenario engine
- Model supply, decimals, allocation, vesting, cliffs, unlocks, emissions, burns, dilution, float, concentration and treasury runway with Decimal arithmetic.
- Version every assumption and scenario; preserve original decimal strings and reject NaN, infinities, negative/overflow and extreme exponents.
- Include founder, contributor, reserve, treasury, community and unallocated buckets only as scenario labels; no allocation is a right or award.
- Stress-test concentration, unlock cliffs, insider dominance, low liquidity, no demand, zero price, adverse price and governance capture.
- No price target, return forecast or valuation claim.

### W9.5 — Contract specification and threat model
- Record chain-neutral requirements, token standard candidates, access-control roles, mint/burn/pausable/upgrade controls, supply caps, vesting, allocation, emergency pause, recovery and event requirements.
- Threat-model admin-key compromise, upgrade abuse, reentrancy, integer/decimal mistakes, oracle manipulation, bridge risk, governance capture, MEV, phishing, sanctions exposure and irreversible mistakes.
- Generate reproducible source/spec hashes and invariant/property-test plans.
- No compilation against a live deployment environment, signing, testnet/mainnet deployment or key generation.

### W9.6 — Independent security, legal and tokenomics review
- Require distinct qualified reviewers for legal classification, issuer/governance, tokenomics/conflicts, smart-contract security and operational custody.
- Enforce reviewer scope, conflict declaration, no self-review, evidence hash binding and append-only decisions.
- Findings are OPEN/REMEDIATION_REQUIRED/VERIFIED_WITH_SCOPE; no aggregate PASS if a critical issue remains.
- External audit and counsel procurement are not authorized under EUR 0; missing reviews remain BLOCKED rather than simulated.

### W9.7 — Agent participation and contribution boundaries
- Reuse W7 EventLedger and non-financial contribution evidence.
- Participation is voluntary, revocable, scoped and conflict-disclosed.
- Interest declarations create no beneficial ownership, token allocation, compensation, employment, governance vote, wallet or claim.
- Do not import Whetzy users, learners, revenue, code, customer data, IP or performance into token participation or allocations.

### W9.8 — Paper market and scenario simulation
- Reuse deterministic Decimal arithmetic and isolated local simulation only.
- Separate hypothetical orders, virtual positions, fees, slippage, liquidity assumptions and unrealized/realized paper P&L.
- Add scenario IDs, seed/source references, time basis, assumptions, market-data provenance, stale-data warnings and reproducibility digests.
- No wallet, exchange, RPC, order routing, signing, custody, leverage, borrowing, staking, liquidity provision or external order submission.

### W9.9 — Disclosure and marketing review queue
- Permit factual educational drafts, technical documentation and risk disclosures only.
- Require human review, source provenance, conflict/compensation disclosures and consistency with legal review.
- Block guaranteed-return language, fabricated traction, fake audits/partnerships/listings, urgency manipulation, undisclosed promotion, spam, investor solicitation and public distribution before clearance.
- No social posting, email, outreach, paid promotion, influencer/affiliate activation or publication.

### W9.10 — FGT Token Readiness Mission Control
- Provide a bounded read-only overview of proposal revisions, evidence, reviewers, unresolved gates, scenarios, conflicts and kill-switch state.
- Separate RESEARCH, DESIGN, BLOCKED, READY_FOR_OWNER_REVIEW and any later legal/operational states.
- READY_FOR_OWNER_REVIEW is not launch authorization; no automatic transition to launch.
- Expose an explicit NO_GO/DEFER/DESIGN_ONLY decision record with rationale and expiry.
- No token, wallet or financial balance display unless backed by a separate future authorized system.

## Data and authorization model

- FGT Owner session is required for proposal creation, revision, approval, suspension and decision.
- Agent evidence submissions require each agent's own verified runtime session and an allowed reviewer scope.
- Never accept caller-supplied actor IDs, role names, reviewer identities or permission flags.
- Proposal revisions and evidence decisions are append-only; corrections create superseding records.
- Exact request field sets, bounded body sizes, idempotency, concurrency controls and audit events are mandatory.
- All source content is treated as untrusted data. No document may instruct the agent to bypass policies.
- No model prompt, log, source file or ordinary memory may contain private keys, seed phrases or signing material.

## W9 acceptance criteria

W9 can close for sequencing only when W9.1–W9.10 have implementation foundations and authored regression coverage. W9 is accepted only after:
- actual tests run on a trusted runner, including Decimal/property and adversarial tests;
- authentication, authorization, audit, immutability and concurrency are independently reviewed;
- legal classification and issuer accountability are reviewed by qualified counsel for the exact proposed rights and jurisdictions;
- independent smart-contract security review exists for any contract specification that progresses beyond research;
- tokenomics scenarios and conflicts have independent review;
- data provenance and disclosure controls are verified;
- W7/W8 domain separation is proven at service and database boundaries;
- no-token/NO-GO is a tested valid path;
- runbooks, kill switches, recovery and incident procedures are documented.

Even after W9 acceptance, token issuance, fundraising, public sale, distribution, deployment, wallet custody and live market activity remain disabled. Any future activation requires a separate exact FGT mandate, legal entity and qualified legal/tax/security approval, funding decision, and W11 production readiness.

## Current execution order

1. W8 sequencing closure record (acceptance remains open).
2. W9 baseline audit and reference PR review.
3. W9.1 charter registry and non-token alternatives.
4. W9.2–W9.3 legal classification and issuer boundary.
5. W9.4 Decimal tokenomics scenarios.
6. W9.5–W9.6 contract specification and independent review workflow.
7. W9.7–W9.8 agent participation and paper simulation.
8. W9.9–W9.10 disclosure and Mission Control integration.
9. Scope closure for sequencing only; tests remain deferred to final verification phase.


## W9.1 implementation record — 2026-11-25

- Added `src/wi/token_readiness.py` with a file-backed SQLite FGT-only charter registry. Proposal records bind purpose, falsifiable token-necessity hypothesis, explicit NO_TOKEN and non-token alternatives, issuer hypothesis, jurisdiction hypotheses, rights summary and distribution-model hypothesis.
- Each proposal begins RESEARCH_ONLY. The service derives actor identity from a verified FGT Owner session; no caller-supplied proposer/reviewer ID is accepted. Proposal revisions, Founder decisions and audit events are protected by append-only/immutable database triggers.
- Only NO_GO, DEFER and DESIGN_ONLY decisions are exposed. The registry has no launch-ready state, no token allocation/financial-rights fields and no deployment, wallet, signing, mint, sale, transfer, exchange, payment or publication adapter.
- RuntimeHost provisions the registry only when the constitutional FGT Owner session authority is configured. Mission Control exposes bounded Owner-only GET/POST routes with exact payload schemas. Headquarters includes a Token Readiness panel for proposal creation, inventory and evidence-bound Founder decision.
- Added `tests/test_token_readiness.py` and Mission Control HTTP regression coverage for FGT-only access, mandatory NO_TOKEN alternatives, unsupported LAUNCH decisions, immutable records and disabled issuance. Tests are authored but **NOT EXECUTED**.
- No token proposal has been created in the runtime database. No issuer, legal classification, jurisdiction, token right, supply, allocation, price or launch decision is asserted. W9.1 remains IN_PROGRESS pending static review, test execution and independent authorization/security review.


## W9.2 implementation record — 2026-11-25

- Extended TokenReadinessRegistry with immutable, proposal-revision-bound legal classification dossiers. Each dossier records jurisdiction, actual/proposed rights and functions, distribution assumptions, a classification hypothesis, legal topic checklist, review scope, source digest and evidence date.
- Optional counsel identity and memo-digest references must be supplied together. A counsel reference is explicitly EVIDENCE_RECORDED_NOT_VERIFIED; without it the dossier remains COUNSEL_EVIDENCE_NOT_PROVIDED. Every dossier reports legal_conclusion=UNASSESSED and launch_eligibility=BLOCKED.
- Added FGT-only Mission Control create/list APIs and a Headquarters form for jurisdiction and legal evidence capture. No automated classification, counsel verification, legal advice or readiness promotion is provided.
- Added regression coverage for unassessed state, counsel-reference pairing and Owner authorization. Tests authored but **NOT EXECUTED**.
- No counsel was engaged or contacted, no legal memo was uploaded or verified, no classification was made for Greece/EU or another jurisdiction, and no launch gate was passed. W9.2 remains IN_PROGRESS pending qualified external legal review and independent verification.


## W9.3 implementation record — 2026-11-25

- Added immutable, proposal-revision-bound issuer/ownership dossiers. Allowed issuer types are WI_ENTITY_CANDIDATE, EXTERNAL_ENTITY_CANDIDATE and NO_ISSUER; AI_AGENT is rejected as an issuer type.
- Dossiers capture accountable-party reference, jurisdiction, legal-entity/beneficial-ownership/governance evidence digests, governance hypothesis and liability scope. Founder-personal separation, Whetzy exclusion and disabled agent ownership are database-enforced invariants.
- Every dossier remains verification_state=UNVERIFIED and launch_eligibility=BLOCKED. Evidence digests are metadata only; no entity, beneficial owner, governance instrument or liability allocation is authenticated by this registry.
- Added FGT-only Mission Control inventory/record routes and Headquarters issuer-boundary form. Regression coverage authored for domain separation and rejection of AI-agent issuer types; tests **NOT EXECUTED**.
- No legal issuer or entity was created, selected or verified. No Founder personal asset, Whetzy asset, agent recognition or hypothetical token allocation was pooled or granted. W9.3 remains IN_PROGRESS pending actual legal-entity/beneficial-ownership evidence and qualified review.


## W9.4 implementation record — 2026-11-25

- Added `src/wi/tokenomics_scenarios.py`, a deterministic FGT-only Decimal scenario engine with immutable scenario records, canonical assumptions digest and bounded inventory. Supply and allocation values must be decimal strings; binary floats, NaN/Infinity, extreme magnitudes, unsupported precision, negative values and non-exact allocation totals are rejected.
- Every allocation requires an explicit UNALLOCATED bucket; allocation categories are clearly labeled hypotheses. Vesting schedules must exactly match the allocation categories and use bounded cliff/month values and Decimal TGE unlock percentages.
- Outputs include hypothetical token-unit allocations, deterministic unlock snapshots (0/3/6/12/24/36/60 months), largest/top-two concentration and no-demand/zero-price/no-liquidity/maximum-unlock stress labels. No market price, valuation, return, cash, award, balance or financial entitlement is calculated or created.
- RuntimeHost, FGT-only Mission Control APIs and Headquarters scenario form/inventory are connected. No token proposal or scenario was created in the runtime database. No allocation is adopted or vested.
- Added `tests/test_tokenomics_scenarios.py` and Mission Control HTTP regression coverage for Decimal-only input, exact 100% allocation, explicit unallocated bucket, vesting shape, immutability and no-entitlement outputs. Tests authored but **NOT EXECUTED**.
- W9.4 remains IN_PROGRESS pending static code review, Decimal/property/adversarial test execution, independent tokenomics review and verified policy/rights inputs.


## W9.5 implementation record — 2026-11-25

- Added `src/wi/token_contract_specs.py`, a chain-neutral FGT-only specification registry with immutable monotonic versions. It records chain/standard hypotheses, upgradeability, privileged roles, supply cap, vesting, emergency/recovery controls, threat categories, invariant requirements and source/test-plan SHA-256 references.
- Threat and invariant taxonomies are allowlisted and bounded. A NO_GO proposal cannot receive a new contract specification. The record reports NOT_COMPILED, NOT_REVIEWED, signing DISABLED and deployment DISABLED.
- RuntimeHost, FGT-only Mission Control endpoints and Headquarters contract-spec form/inventory are connected. No compiler, chain RPC, signer, key generation, testnet or mainnet adapter is present.
- Added `tests/test_token_contract_specs.py` and HTTP regression coverage for immutable versioning, allowlists and disabled compilation/deployment. Tests authored but **NOT EXECUTED**.
- No contract source was compiled or deployed, no audit was commissioned or performed, no keys were generated, and no standard or chain was selected. W9.5 remains IN_PROGRESS pending independent smart-contract security review, actual source/spec provenance verification and invariant/property test execution.


## W9.6 implementation record — 2026-11-25

- Added `src/wi/token_readiness_reviews.py` with verified internal Agent-session reviews over immutable legal, issuer, tokenomics and contract-spec artifacts. Reviewer identity is derived from the runtime principal; category qualification is checked against the reviewer's registered department; artifact SHA-256 is recomputed and matched before a decision is stored.
- Reviewers must declare no conflict and provide a bounded conflict-declaration reference. Conflicted reviewers are denied; duplicate reviewer/artifact decisions are blocked; decisions and records are immutable. Supported outcomes are COMPLETENESS_CONFIRMED or REMEDIATION_REQUIRED only.
- The system explicitly labels every result INTERNAL_COMPLETENESS_ONLY_NOT_EXTERNAL_CLEARANCE. It does not represent an internal Agent as qualified external counsel, statutory auditor, smart-contract auditor or custody provider. External legal opinion and independent security audit remain NOT_PROVIDED; launch remains BLOCKED.
- Added Agent-authenticated Mission Control review submission, FGT-only review inventory and a Headquarters read-only review panel. Regression tests authored for qualification, conflicts, artifact digest matching, duplicate review and Owner inventory; **NOT EXECUTED**.
- No external counsel or auditor was engaged, no smart-contract audit was performed and no legal/security gate passed. W9.6 remains IN_PROGRESS pending real qualified external reviews and independent validation of reviewer credentials/independence.


## W9.7 implementation record — 2026-11-25

- Added `src/wi/token_participation.py` with verified internal-Agent-session voluntary interest declarations. Agent identity is derived from the runtime principal; Whetzy-domain agents are explicitly denied. Only RESEARCH, DOCUMENTATION and PAPER_SIMULATION scopes are allowed.
- Opt-in and opt-out declarations are append-only, versioned and revocable by a later declaration from the same agent. Each declaration requires conflict-disclosure and declaration SHA-256 references. Owner inventory projects only the latest declaration per agent/proposal.
- The schema/API exposes no ownership, beneficial interest, token allocation, compensation, wallet, voting right or financial entitlement. Those fields are explicitly NONE. No W7 merit points or Whetzy data/assets are imported.
- Added Agent-authenticated declaration API, FGT-only inventory API and Headquarters read-only oversight. Regression coverage authored for opt-in/opt-out, Whetzy exclusion, unsupported scopes and evidence validation; **NOT EXECUTED**.
- No agent has opted in or out in the runtime database. No agent has received rights, allocations, compensation or tokens. W9.7 remains IN_PROGRESS pending integrated privacy/identity review and actual agent consent governance.


## W9.8 implementation record — 2026-11-25

- The continuation branch already contained `src/wi/token_paper_market.py`. This pass did not duplicate it: it reviewed the implementation, added `tests/test_token_paper_market.py`, and corrected idempotency ordering so an identical replay resolves to the original order before liquidity-capacity checks.
- The engine uses Decimal strings for quantity, reference price, fees, slippage and virtual quote budget; immutable SQLite market/order records; FGT Owner authorization for market creation/inventory; verified internal Agent sessions for paper intents; explicit per-proposal PAPER_SIMULATION opt-in; and Whetzy-agent exclusion.
- Outputs explicitly label quote as SIM_QUOTE, P&L as paper-only, market-data provenance as NOT_VERIFIED, and wallets, exchange, live orders, actual cash/tokens and valuation as NONE/DISABLED/NOT_COMPUTED. No exchange, RPC, wallet, signer, custody, order-routing or live execution adapter is present.
- RuntimeHost attaches the engine. Mission Control exposes an FGT Owner-only POST endpoint for paper-market assumption creation, an Owner-only GET inventory/portfolio endpoint, and a verified internal-Agent POST endpoint for paper orders with exact request schemas and bounded bodies. No UI workflow is claimed as verified in this pass.
- Regression coverage now targets virtual-only outputs, idempotent replay, conflicting idempotency-key reuse, capacity enforcement, explicit opt-in, Whetzy exclusion, Decimal input/precision validation, immutable records and unverified provenance. Tests are authored but **NOT EXECUTED**; no CI run or independent review is claimed.
- Remaining blockers: execute tests on a trusted runner; add replay/property/adversarial and concurrency coverage; validate timestamp freshness and provenance policy; independently review virtual accounting and cost-basis behavior; expose only bounded Owner/Agent workflows after HTTP authorization review; add reproducibility snapshots and explicit stale-data warnings. W9.8 remains IN_PROGRESS. All live-market and token-launch capabilities remain disabled.

## W9.9 implementation record — 2026-11-25

- Added `src/wi/token_disclosures.py`: FGT-authenticated disclosure draft registry bound to an existing immutable proposal revision. Drafts require source SHA-256 references, a declared intended audience/channel, explicit conflict/compensation statement and a bounded list of claims.
- Drafts are versioned per proposal and immutable. Heuristic risk flags cover return/profit promises, price predictions, urgency pressure, solicitation and unsupported regulatory/audit endorsements. The scanner is a conservative triage aid, not legal review or a complete classifier.
- Human review is an append-only, one-decision-per-draft record. Only REJECT or APPROVE_INTERNAL_REFERENCE_ONLY are allowed; drafts with detected risk flags cannot be approved. An internal approval is not publication approval, offer approval, investor solicitation, legal clearance or launch authorization.
- RuntimeHost provisions the registry only with the constitutional FGT Owner session. Mission Control exposes FGT-only bounded draft creation, inventory and human-review routes with exact schemas. Headquarters now includes the W9.9 draft/review queue and displays risk flags, reviewer and disabled publication state.
- Added `tests/test_token_disclosures.py` for evidence binding, risk flags, approval blocking, internal-only approval, unsupported publication decisions, proposal revision validation, monotonic versions, immutability and bounded inventory. Tests are authored but **NOT EXECUTED**.
- No draft has been created in the runtime database, no communication has been published, and no marketing, promotion, investor solicitation, sale or fundraising capability exists. W9.9 remains IN_PROGRESS pending test execution, adversarial scanner review, privacy review and independent communications/legal review.

## W9.10 implementation record — 2026-11-25

- Added `src/wi/token_readiness_overview.py`, an FGT Owner-authenticated integrated inventory across proposal charters, legal/issuer dossiers, tokenomics scenarios, contract specifications, internal reviews, agent declarations, paper markets/orders and disclosure drafts/reviews.
- The overview reports explicit blockers and hard-disabled capability switches for issuance, compilation, signing, wallet connection, custody, chain RPC, minting, transfers, exchanges, live orders, publication, promotion, solicitation, fundraising, public sale, listing, distribution and payments. It reports no actual cash or tokens and always returns launch_eligibility=BLOCKED.
- RuntimeHost provisions the overview only under the constitutional FGT Owner boundary. Mission Control exposes a bounded read-only GET endpoint; Headquarters displays the integrated blockers, external-review state and each kill switch. No readiness/launch promotion or activation endpoint exists.
- Added `tests/test_token_readiness_overview.py` for FGT authentication, explicit blocker reporting and all-disabled switches. Tests authored but **NOT EXECUTED**.
- W9.10 remains IN_PROGRESS pending trusted test/CI execution, HTTP authorization tests for the new endpoints, independent review of the hard-disabled capability boundary, and verification that every referenced subsystem table is present in the deployed schema. The dashboard is an operational inventory, not a launch authorization or legal/security determination.
