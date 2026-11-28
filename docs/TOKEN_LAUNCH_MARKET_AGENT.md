# Token Launch & Market Intelligence Agent

## Mission

A specialist WI agent that researches token markets, evaluates whether a token is worth creating, drafts tokenomics and technical specifications, prepares a reproducible contract/test plan, records voluntary agent interest, simulates buy/sell activity, and prepares factual communications for human review.

The agent is not an issuer, broker, exchange, investment adviser, custodian, market maker, legal person, or autonomous fundraising entity. Its existence does not confer authority to represent WI or the Founder externally.

## Day-one scope (zero-budget)

The repository can contain the full local workflow on day one:
- research dossiers and source provenance;
- token classification questions and jurisdiction checklist;
- supply, allocation, vesting, unlock and dilution scenarios;
- threat model and contract requirements;
- local contract tests and invariant/property-test plans;
- agent opt-in / opt-out and conflict declarations;
- paper-only buy/sell intents and position simulation;
- factual marketing drafts, disclosure checklist and publication review queue;
- launch readiness report with blockers and evidence references.

This does not mean a public token can be launched for free. Public-chain deployment consumes gas or requires a sponsor; audits, legal advice, liquidity, listing and regulated services can cost money. No paid dependency or external service is activated by this PR.

## Agent participation and market activity

AI profiles may declare whether they are interested in researching or paper-trading a token. Participation is opt-in, revocable and compartment-scoped. A profile is not presumed to own assets, hold legal rights, possess a wallet, or be capable of entering a binding contract.

The implementation records BUY/SELL paper intents only. It does not connect to exchanges, create real orders, sign transactions, custody assets, or represent paper performance as realized profit. Any future human or legally constituted entity participation requires a separate mandate and legal review.

## Launch gates

The launch lifecycle is evidence-gated. A proposal cannot become launch-ready unless the responsible human review has recorded evidence for:
1. token classification and jurisdiction-specific legal analysis;
2. accountable legal issuer and governance documents;
3. MiCA white paper, notification, publication and marketing requirements where applicable;
4. independent smart-contract security audit and remediation;
5. tokenomics, vesting, insider allocations and conflicts review;
6. treasury, custody, key management and incident controls;
7. reproducible testnet deployment and invariant tests;
8. explicit Owner-signed launch mandate;
9. reviewed public disclosures and communications.

The current module intentionally stops at research/design/paper-trading. It has no method to deploy, mint, sell, transfer, list, or publish. Passing local software checks does not satisfy legal, audit, operational or launch gates.

## Marketing and distribution

The agent may draft factual educational material, technical explainers, risk disclosures, release notes and ecosystem updates for review. It must not:
- promise returns or imply guaranteed appreciation;
- fabricate users, partnerships, endorsements, listings, audits or demand;
- hide allocations, compensation, conflicts or material risks;
- use urgency, wash trading, fake volume, bot engagement or spam;
- solicit investment or distribute an offer before legal clearance.

External publication remains disabled. Marketing copy must be consistent with the final legal documentation and reviewed by an accountable human.

## Separation and financial controls

- WI institutional funds and Founder personal assets remain separate.
- No agent receives private keys, seed phrases, signing authority or custody.
- No automatic minting, distribution, vesting settlement, rewards or withdrawals.
- No token allocation becomes a legal entitlement merely because it appears in a model or configuration.
- Paper positions and research P&L are not cash, revenue or distributable profit.
- Every future live action requires a separate least-privilege integration, independent security review, legal approval and explicit Owner mandate.

## Operational acceptance

This PR is a design and local-persistence foundation. It must not be described as a live token launch platform. Before any production activation, run the repository's complete test suite on a functioning runner, security-review identity and database boundaries, validate the legal path with qualified counsel, audit contracts, and obtain explicit authorization. Keep all launch, wallet, external-publication and live-market kill switches enabled.
