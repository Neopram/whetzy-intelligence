# Multichain Wallet, Trading & Event-Driven Token Intelligence

**Capability:** CAP-MULTICHAIN-TRADING-AND-EVENT-TOKEN-INTELLIGENCE  
**Owner authority:** FGT  
**Initial mode:** read-only research and paper trading  
**Budget:** EUR 0 new spend unless separately approved  
**Status:** specification only; no wallet, venue, RPC, news feed, signer or mainnet execution is connected by this document.

## 1. Purpose

Extend the existing AQIL, Financial Intelligence, Founder Wealth Intelligence and Token Launch & Market Intelligence foundations into one governed capability that can:

1. connect the Founder's chosen wallets through standard wallet-provider protocols, beginning with consented read-only observation;
2. research Solana markets and venues including Jupiter, Orca Whirlpools, Raydium, Pump.fun and PumpSwap;
3. discover event-driven market opportunities from verified news, public trends and cultural events;
4. research and prepare token-launch proposals, including Pump.fun and Raydium LaunchLab;
5. simulate trading with realistic execution costs and adverse conditions;
6. later prepare unsigned transactions for Owner review and signature;
7. optionally support tightly scoped live execution only through a separate Owner-approved security and legal program.

This specification extends existing PR #12 (AQIL and autonomy), PR #13 (wallet manifest), PR #16 (Founder Wealth separation), PR #17 (token launch/paper market agent), PR #18 (numeric hardening) and PR #20 (master transformation). It does not replace those foundations or create a thirteenth wave.

## 2. Wallet connectivity

### 2.1 Supported wallet families

- **Phantom:** Solana Wallet Standard/provider integration; EVM provider support where available.
- **Trust Wallet:** TrustConnect and/or WalletConnect for Solana and EVM sessions.
- **MetaMask:** MetaMask Connect EVM and MetaMask Connect Solana.
- **Future adapters:** only after protocol, chain, platform and security review.

Wallet integration must use audited standards and provider SDKs rather than custom key handling. The UI must show wallet name, account public address, chain/network and connection state. Connection and disconnection are always Owner-controlled.

### 2.2 Permission model

Initial permissions are read-only and limited to public/account data explicitly consented to by the Owner: address, chain, native/token balances, public transaction history, public positions and supported approval/allowance observations.

A wallet connection is not itself authorization to trade. The application must not call signing methods during observation. It must never ask for, store, log, transmit or derive a seed phrase or private key. No agent may custody assets or obtain broad signing authority.

The first execution-capable stage is an unsigned transaction preview followed by a human-controlled wallet prompt. The UI must decode and display the exact network, program/contract, token mints, amounts, destination accounts, expected output, price impact, slippage, network and priority fees, expiry and all material account effects before the Owner signs.

Unattended execution is a separate optional future capability. It must use a dedicated low-balance trading account or audited smart-account/session-key design, not unrestricted access to the Founder's principal wallets. Scope, assets, venues, notional, daily exposure, maximum loss, fees, expiry and revocation must be cryptographically or server-side enforced. No session key is enabled by this specification.

## 3. Venue and protocol adapters

### 3.1 Solana venues

| Venue | Research/read path | Future transaction path |
|---|---|---|
| Jupiter | Quotes, routes, token metadata and price/liquidity context | Order/build, Owner wallet signature, then execute/submit |
| Orca Whirlpools | Pool discovery, quotes, liquidity and fee/tick context | SDK-built swap instructions and Owner signature |
| Raydium | Pool/mint metadata, quotes, trade history and LaunchLab research | Trade API/SDK-built transactions and Owner signature |
| Pump.fun | Token launches, bonding-curve and public market/social context subject to API access | Separately reviewed program/client integration and Owner signature |
| PumpSwap | Graduated-token market and pool observation | Separately reviewed swap route and Owner signature |

Use Jupiter as a route-comparison/aggregation option where it covers the market. Do not double-submit through Jupiter and a direct DEX adapter. Direct Orca/Raydium adapters remain useful for route verification, venue-specific pool analytics and unsupported routes.

Pump.fun's official Developer API currently documents approved-organisation, read-only social-data access; it must not be treated as a general-purpose trading or token-creation API. Trading and launch transactions need a separately reviewed on-chain/program integration and wallet-signing flow. API access approval, regional restrictions, terms and rate limits must be checked before activation.

### 3.2 Chain scope

Solana is the initial execution ecosystem because the named venues are Solana-native. EVM support initially provides consented portfolio observation and wallet connectivity. Do not imply that Jupiter, Orca, Raydium or Pump.fun provide EVM trading. Additional EVM DEX/bridge venues require a separately reviewed registry entry, chain allowlist and risk model.

## 4. Event-Driven Opportunity Intelligence

The system must continuously identify and rank relevant events without assuming that attention produces a profitable trade.

### 4.1 Event categories

- Public news and verified announcements.
- Film, television, music, sports and entertainment trends.
- Public-figure news and cultural memes.
- Product launches, major releases and viral content.
- Political and macro events, subject to enhanced legal and manipulation-risk review.
- Crypto-native narratives, ecosystem launches and protocol events.

Examples such as a viral story involving an actor or a political meme are research examples only. WI must not imply endorsement, affiliation or participation by the person concerned.

### 4.2 Evidence and scoring

Each event dossier must retain source identity, URL/reference, publication time, first-seen time, independent corroboration, source reliability, factual/rumour/satire classification, trend velocity, decay, geography, competing narratives and confidence.

Opportunity scoring must consider:
- novelty and verified attention acceleration;
- source diversity and authenticity;
- likely attention half-life and time-to-market;
- market depth, spreads, slippage and route availability;
- token age, supply, distribution and holder concentration;
- creator/insider exposure and wallet clusters;
- contract/program risks, mint/freeze authorities and liquidity controls;
- venue costs, priority fees, MEV and execution latency;
- legal, IP, personality-rights, trademark and platform-terms exposure;
- downside scenarios, exit liquidity and invalidation conditions.

Every score must include uncertainty, evidence references, counter-hypotheses and a reason to reject the opportunity. Missing or stale data must reduce confidence or block a recommendation; it must never be interpreted as a positive signal.

### 4.3 Prohibited behaviour

No fake news, impersonation, fabricated endorsements, unlicensed use of names/images/voices/trademarks, undisclosed paid promotion, spam, wash trading, fake volume, coordinated pump-and-dump, deceptive urgency, hidden insider allocations or guaranteed-return claims. Public-figure or entertainment-themed tokens require explicit review of rights, confusion/affiliation risk, disclosures and applicable law.

## 5. Token creation and launch lifecycle

The existing TokenLaunchAgent remains the proposal and paper-market foundation. Extend its lifecycle rather than creating a competing launch agent:

1. Event/opportunity dossier with source provenance.
2. Token concept and originality/rights review.
3. Issuer, jurisdiction and MiCA classification assessment.
4. Tokenomics: supply, decimals, allocations, vesting, creator holdings, liquidity and fee disclosures.
5. Contract/program specification and threat model.
6. Independent code/security review and tests as applicable.
7. Launch venue comparison (initially Pump.fun and Raydium LaunchLab).
8. Full cost estimate: deployment, network fees, metadata hosting, audit, liquidity, market data and ongoing operations.
9. Owner-signed launch mandate specifying exact token, chain, venue, supply, allocations, creator wallet, budget, disclosures and revocation/stop conditions.
10. Human-reviewed publication and launch.
11. Post-launch monitoring, holder concentration, liquidity, creator fees, incidents and accounting reconciliation.

Token creation, minting, liquidity provision, sale, publication and marketing remain disabled until all applicable gates are independently evidenced and the Owner approves the exact launch. A viral trend is not a substitute for issuer accountability, legal clearance or demand validation.

## 6. Trading lifecycle

1. Observe market and wallet data.
2. Generate a timestamped opportunity dossier.
3. Run independent market, technical, contract and risk reviews.
4. Simulate entry, exit and portfolio impact.
5. Produce a paper-trade record with realistic fees, slippage, impact, latency, priority fees, MEV/adverse selection, failed/expired transactions and liquidity constraints.
6. If Owner requests, prepare an unsigned transaction.
7. Decode the transaction and show exact effects in the Owner UI.
8. Owner signs in their wallet; WI never receives the key.
9. Verify on-chain inclusion and finality; reconcile actual amounts and fees.
10. Update portfolio, P&L, risk, journal and strategy evaluation using actual chain evidence.

Paper P&L, quoted outputs and submitted transactions are not realized fills or profit. A transaction signature alone is not proof of final settlement.

## 7. Execution governance

The existing T0–T4 autonomy policy remains authoritative:
- T0/T1: authorized observation, research and recommendations.
- T2: internal prototypes, tests and paper trading in controlled environments.
- T3: approved internal operations only.
- T4: external publication, token creation, wallet signing, trading, spending and other irreversible actions require explicit Owner authorization by default.

Live trading must remain disabled until a separate Owner-signed program establishes:
- exact chains, wallets, venues, contracts/programs and assets;
- per-trade, daily and total exposure limits;
- maximum loss, drawdown, slippage, priority-fee and aggregate fee limits;
- position sizing, cooldowns, rate limits and duplicate-order protection;
- transaction simulation, decoded effects and independent risk veto;
- expiry, revocation, kill switch, incident response and reconciliation;
- independent security review, legal review and venue/provider terms approval.

No authority is inherited from an agent's role, seniority, model quality or successful paper results.

## 8. Financial, legal and data controls

- Founder personal wallets and assets remain isolated from WI institutional treasury and Whetzy.
- The Owner chooses which wallets to connect; no wallet is connected by default.
- All external data sources must be allowlisted, licensed/terms-reviewed and provenance-tracked.
- Provider/API keys stay in host-side secret storage and never enter prompts, logs or repository files.
- EUR 0 new spend: paid RPC, indexers, news feeds, execution APIs, audits, liquidity or hosting are not activated without approval.
- Token offers, issuance and marketing require qualified jurisdiction-specific review. MiCA applicability and exemptions depend on the actual facts, offer structure and actors; do not assume a meme-token exemption.
- Public-figure names, likenesses, trademarks, copyrighted characters and source media require rights/confusion review. Parody does not automatically remove legal risk.
- No financial return or profit is promised.

## 9. Delivery within the existing 12 waves

- **W0:** reconcile PR #12/#13/#16/#17/#18/#20; threat model, adapter inventory and acceptance baseline.
- **W1:** secure wallet-provider abstraction, chain registry, read-only RPC/data adapters and event ingestion foundations.
- **W2:** JARVIS opportunity briefings, approval inbox and wallet/venue status.
- **W3:** source provenance, event memory, outcome tracking and strategy learning.
- **W4:** independent agent competency for on-chain analysis, token risk, execution and legal research.
- **W5:** event-driven opportunity discovery and evidence-based ranking.
- **W6:** token/asset studio, launch workflow, metadata and distribution preparation.
- **W7:** contribution/conflict tracking; no automatic ownership or profit rights for agents.
- **W8:** double-entry trade ledger, fee accounting, wallet reconciliation and treasury separation.
- **W9:** token readiness, issuer/legal/security gates and optional launch approval.
- **W10:** Founder Wealth Intelligence portfolio view and Capital Intelligence risk allocation.
- **W11:** production hardening, security review, incident drills and staged activation.

## 10. Acceptance criteria

The capability is not accepted merely because this document/config exists. Acceptance requires evidence for:
1. Phantom, Trust Wallet and MetaMask connection/disconnection on supported desktop/mobile paths.
2. Read-only permissions and no signing request during observation.
3. Correct chain/account identification and safe handling of chain changes.
4. Solana wallet balance/history reads with source freshness and RPC disagreement handling.
5. Jupiter quote/route comparison without transaction submission.
6. Orca and Raydium pool/quote adapters with independently reconciled results.
7. Pump.fun public data access only through approved, documented routes; API key and regional/terms gates enforced.
8. Event source ingestion with timestamps, deduplication, provenance and factual/rumour/satire labels.
9. Event scoring with rights, liquidity, concentration and manipulation-risk gates.
10. Token launch proposal workflow for Pump.fun and Raydium LaunchLab, with no mainnet launch path enabled by default.
11. Paper trading net of all modeled costs and explicit separation from realized P&L.
12. Unsigned transaction preview with full decoded effects and Owner-controlled wallet signing.
13. Live trading and token creation remain disabled unless the separate approval program is completed.
14. Kill switches, expiry, revocation, idempotency, audit records and reconciliation.
15. Independent security/legal review and executed tests on functioning CI before any production activation.

## 11. Current truth statement

This branch adds a specification and default-deny configuration only. It does not connect Phantom, Trust Wallet or MetaMask; it does not connect to RPC, Jupiter, Orca, Raydium, Pump.fun or PumpSwap; it does not create tokens; it does not prepare or submit live transactions; it does not enable automated trading. Existing upstream PRs remain dependencies and must be reconciled before this capability can be considered integrated.
