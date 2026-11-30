# WI — Global Data Intelligence
## Master plan for global source discovery, rights, ingestion and institutional intelligence

**Version:** 1.0 · **Date:** 2026-11-29  
**Owner:** Founder / Owner (FGT)  
**Repository:** \`Neopram/whetzy-intelligence\`  
**Historical planning release line:** PR #25  
**Current canonical release integration (2026-11-30):** PR #62  
**Mission:** maximize useful global data coverage using free-first, legal, traceable, replaceable sources, without duplicating WI foundations or weakening institutional controls.

## 1. Constitutional design decision

GDI is a cross-institutional data capability, not a new autonomous department, a separate product, or a collection of direct API calls. It supplies evidence-backed information to approved departments through one governed access path.

The target is not artificial parity with Bloomberg, Palantir, Citadel, Jane Street, BlackRock or Chainalysis. Those are functional reference points only. WI must be engineered to its actual resource, legal, operational and risk envelope.

**A source being public, free, reachable, or listed in a directory does not establish a right to store, analyze, train on, commercially use, or redistribute its data.** Rights are evaluated for each dataset, purpose, territory, retention period and recipient.

## 2. Preserve and compose the current system

GDI must reuse these boundaries:

1. \`KnowledgeStore\` remains the document/claim/evidence corpus and human review boundary.
2. \`PublicWebResearch\` remains search-result discovery intake, quota-controlled and quarantined.
3. \`SafeWebFetcher\` remains a bounded HTTPS transport primitive; \`feed_ingestion\` remains an RSS/Atom parser.
4. \`ResearchIntelligence\` remains source/claim/evidence metadata; it is not a fetcher.
5. \`ExternalProviderRegistry\` remains legal-entity/capability onboarding for external business providers; it is not a dataset catalog.
6. \`InstitutionalMarketDataCatalog\` remains the AQIL market/instrument-specific manifest boundary until a reviewed migration or linking contract is approved.
7. \`AQILResearchPipeline\` remains blocked unless rights, point-in-time payloads, preregistration and independent model-risk controls pass.
8. \`InstitutionalGraph\` remains the institutional entity/relationship projection; it must receive only provenance-backed, compartment-authorized records.
9. \`EventLedger\` remains the audit source for services designed to share its transactional database. The AQIL store's separate database and local catalog event table must be treated explicitly, not silently merged.
10. Mission Control and RuntimeHost remain the control-plane and runtime integration surfaces. No provider should become active merely because its metadata is present.

Before adding a registry, write a field-level and caller-level crosswalk between these systems. Prefer stable cross-references over duplicate records. The future GDI catalog may require a new bounded module, but only after this overlap analysis proves that extending/linking current registries is insufficient.

## 3. Global source domains

The initial domain taxonomy contains 20 domains. It is extensible; the list is not a limit.

| # | Domain | Candidate source families | First value to WI | Main caveat |
|---:|---|---|---|---|
| 01 | Financial markets | Official exchange/issuer disclosures, SEC, ECB reference data, FRED, vetted price vendors | Fundamentals, reference prices, historical context | Real-time exchange data often licensed; distinguish price types |
| 02 | Macro and central banks | World Bank, IMF, OECD, Eurostat, ECB, FRED, BIS, national statistics | Historical indicators and country comparisons | Revisions, definitions, calendars and vintage data |
| 03 | Crypto and blockchain | CoinGecko, CoinCap, Ethereum/Solana public RPC, Etherscan, Blockscout | Public chain observations and asset metadata | RPC limits, indexing gaps, token manipulation and terms |
| 04 | DeFi | DefiLlama, DEX Screener, GeckoTerminal, The Graph, protocol RPC | TVL/liquidity/volume and protocol research | Metrics differ by methodology; TVL is not audited solvency |
| 05 | Energy and commodities | EIA, World Bank commodity prices, FAOSTAT, USDA, national energy operators | Supply/demand and commodity context | IEA and exchange datasets may be gated or licensed |
| 06 | Trade and logistics | UN Comtrade, WTO, Eurostat, ports and customs authorities | Trade flows and supply-chain exposure | AIS and commercial shipment feeds may be restricted |
| 07 | Companies | SEC EDGAR, Companies House, national registers, OpenCorporates | Filings, legal identity and financial statements | Private-company coverage and bulk reuse differ by jurisdiction |
| 08 | Startups and venture | Official company registries, SEC, GitHub, OpenAlex, accelerator disclosures | New-company discovery and technology signals | Commercial databases such as Crunchbase/Dealroom are not presumed free |
| 09 | News and events | GDELT, official RSS/Atom, UN, governments, central banks | Event detection and corroboration | Copyright, syndication, source dependence and misinformation |
| 10 | Defensive cyber intelligence | NVD, CISA KEV, OSV, EPSS, CERTs, GitHub advisories | Vulnerability prioritization | Exploit data is time-sensitive; respect API and redistribution terms |
| 11 | Climate and weather | Open-Meteo, NOAA, Copernicus, ECMWF, national services | Forecasts, observations and risk context | Forecasts are not observations; attribution and commercial terms vary |
| 12 | Geospatial and satellite | NASA Earthdata/FIRMS, Copernicus/Sentinel, USGS, OSM, Natural Earth | Fires, land use, infrastructure and geographic context | Imagery licensing, resolution, access tokens and retention |
| 13 | Demography and society | UN DESA, World Bank, Eurostat, OECD, national statistical offices | Country/region-level market context | Aggregate only; no invasive individual profiling |
| 14 | Work and skills | ILOSTAT, O*NET, ESCO, Eurostat, national employment statistics | Skills demand and occupational trends | Job-board scraping and personal-data collection are not default |
| 15 | Science and research | OpenAlex, Crossref, arXiv, PubMed, Europe PMC, Zenodo, OpenAIRE | Scientific discovery and evidence maps | Metadata access does not grant full-text reuse |
| 16 | Technology and open source | GitHub, GitLab, PyPI, npm, deps.dev, OSV, Hugging Face | Dependency, release and model intelligence | Repository license does not license data/models/dependencies collectively |
| 17 | Consumer and digital demand | Eurostat, official statistics, Google Trends where terms allow, authorized catalogs | Aggregate demand and seasonality | No undocumented scraping or personal-level tracking |
| 18 | Regulation and compliance | EUR-Lex, European Commission, ESMA, EBA, SEC, CFTC, OFAC, national gazettes | Regulatory-change monitoring | Research does not equal legal advice or authorization |
| 19 | Agriculture and food | FAOSTAT, USDA, WFP, World Bank, Eurostat, national agriculture offices | Production, food security and supply risk | Dataset-level restrictions and revisions |
| 20 | Infrastructure and connectivity | RIPE NCC, ICANN, CAIDA, Cloudflare Radar, Internet Society, public operator reports | Internet, DNS, cloud and infrastructure exposure | Some services require keys, registration or non-public access |

The companion JSON catalog records the initial candidates, official entry points and verification state. It is a seed catalog, not a claim that every provider is connected or legally cleared.

## 4. Source discovery and Signal Lab

Signal Lab is accepted as a **discovery directory only**. Its published catalog, MCP metadata and source suggestions can accelerate discovery. It cannot grant rights to underlying providers, certify legal use, or become WI's source of truth.

The documented MCP endpoint is \`https://signal-lab.qdt.ai/api/mcp\`. The publisher describes 27 tools, 25 read-only, with \`suggest_source\` and \`feedback\` writing to its review queue. WI's initial adapter must use only read-only catalog tools. The protocol handshake, tool schemas, output validation, SSRF protections, prompt-injection isolation, size limits and version drift must be tested before connection.

Do not copy the catalog's "free" or "commercial use" labels directly into WI entitlements. Resolve the original provider's terms.

## 5. Target architecture, adapted to WI

### 5.1 Source and dataset registry

A canonical source record must identify publisher, operator, jurisdiction, official URL, API/documentation URLs, data domains, endpoints, access method, authentication type, coverage, update cadence, quotas, cost, alternative providers, last review, evidence references and status.

A dataset record must identify dataset ID, source ID, schema/version, subject, granularity, geography, time coverage, update cadence, publication and observation semantics, retention, payload storage permission, derived-use permission, redistribution permission, commercial-purpose permission, AI/model-training permission, attribution, restrictions, and evidence expiry.

### 5.2 Rights and entitlements

Rights are independent from technical quality and source reachability. Entitlements are keyed by dataset + purpose + department/compartment + territory + time window + operation. A missing, conflicting, expired or ambiguous entitlement denies the dependent action.

Separate rights for:
- access/query;
- transient processing;
- raw retention;
- normalized retention;
- derived analytics;
- internal redistribution;
- external redistribution;
- commercial use;
- AI inference/context;
- model training/fine-tuning.

### 5.3 Connector and acquisition gateway

Connectors implement a common bounded interface for REST, GraphQL, SDMX, OData, RSS/Atom, CSV/JSON/Parquet, file downloads, MCP, blockchain RPC and geospatial OGC services. The connector must not write directly to departmental databases.

The gateway enforces endpoint allowlists, TLS, DNS safety, timeouts, response size, pagination, cursor integrity, rate limits, concurrency, retry classes, idempotency keys, cancellation and source-specific headers/User-Agent.

### 5.4 Ingestion orchestration

A lightweight orchestrator owns schedules, cursors, checkpoints, quotas, leases, deduplication, bounded retries, circuit breakers, backpressure, cancellation, dead-letter records and audit. No automatic retries after ambiguous external side effects. No unbounded crawl.

### 5.5 Provenance, archive and normalization

Keep raw payloads only when permitted. Otherwise retain authorized metadata, hashes and permitted derived records. Separate raw, normalized, derived, evidence and search-index storage.

Every record carries source, dataset/version, endpoint/request identity, publication/observation/retrieval/processing timestamps, content hash, schema version, transformations, license/entitlement reference, quality result, uncertainty and revision chain.

Normalization is domain-aware: currency, units, calendars, timezone, frequency, country/region, company/instrument identifiers, blockchain network/address, geospatial coordinate reference system and missing-value semantics must not be silently conflated.

### 5.6 Quality, temporal integrity and knowledge

Quality checks include completeness, validity, consistency, freshness, duplicates, outliers, schema drift, cross-source disagreement and revision history.

Use event time, observation time, publication time, retrieval time, processing time, valid-from/to and revision time as separate fields where relevant. Support point-in-time snapshots and bitemporal queries. Do not use revised data as if it were known historically. Prevent look-ahead and survivorship bias.

Approved entities and relations may be projected into \`InstitutionalGraph\`; preserve source evidence and confidence. Name matches are candidate links, not identity proof.

### 5.7 Signals and departmental access

Signals must carry evidence, source lineage, timestamp, confidence, uncertainty, validity window, counter-hypotheses and reproducible calculation version.

Departments query the GDI gateway, not external APIs directly. Each grant declares allowed domain/dataset, purpose, data class, retention, frequency, export rights, quota and expiry. Whetzy receives only explicitly approved, read-only, minimum-necessary data under its own compartment and contract.

## 6. Canonical data contract

The schema family should include (not one universal table): \`SourceProvider\`, \`SourceEndpoint\`, \`SourceLicenseEvidence\`, \`DatasetManifest\`, \`DatasetVersion\`, \`DatasetEntitlement\`, \`ProviderCapability\`, \`AcquisitionRun\`, \`AcquisitionCheckpoint\`, \`RawArtifact\`, \`NormalizedRecord\`, \`ProvenanceRecord\`, \`DataQualityReport\`, \`Entity\`, \`EntityRelationship\`, domain-specific observations/filings/events, \`InstitutionalSignal\`, \`DataAccessPolicy\` and \`DataRetentionPolicy\`.

Use stable IDs, strict JSON/Python contracts, explicit schema versions, additive migrations and compatibility tests. Avoid a universal record that conflates unrelated domain semantics.

## 7. Dataset state machine

Suggested lifecycle:

\`DISCOVERED → UNVERIFIED → RIGHTS_UNVERIFIED → QUARANTINED → SOURCE_VERIFIED → SCHEMA_VALIDATED → QUALITY_VALIDATED → VALIDATED → RESEARCH_READY → OPERATIONAL_APPROVED\`

Exceptional states: \`SUSPENDED\`, \`REVOKED\`, \`EXPIRED\`.

Technical validation cannot grant legal rights. Rights approval cannot certify data quality. Operational approval is purpose-, department-, territory-, retention- and time-bound. A rights change or expiry must suspend downstream use and trigger review; do not silently delete historical audit evidence.

## 8. Transparent source scoring

Score 0–100 using the proposed weights:

| Criterion | Weight |
|---|---:|
| Strategic value | 15 |
| Authority and quality | 15 |
| Rights evidence | 15 |
| Coverage | 10 |
| Free accessibility | 10 |
| Stability and maintenance | 10 |
| Historical depth | 10 |
| Integration effort | 5 |
| Resource cost | 5 |
| Redundancy | 5 |

A rights veto is independent of the score. A popular or high-quality source with unclear rights cannot become operational. Decisions: BUILD, ADAPT, WRAP, USE_AS_IS, DEFER or REJECT. Priorities P0–P3 are evaluation order, not permission.

## 9. Free-first storage and hardware

Start with the existing Windows laptop envelope, re-measured before installations. Default architecture: Python + existing SQLite for transactional metadata/audit, Parquet for permitted analytical snapshots, and DuckDB only if measured query needs justify it. Evaluate Polars/Arrow for batch transforms. PostgreSQL, TimescaleDB, ClickHouse, object storage, Redis, NATS, Temporal, Prefect, Dagster, Qdrant and Neo4j are conditional options, not a shopping list.

Define storage quotas, retention, compression, partitioning, deduplication, backup, restore, disk-full handling and cleanup authorization. No always-on service or cloud cost is implied.

## 10. Department use matrix

| Department | Initial data domains | Default purpose |
|---|---|---|
| Executive / Founder Intelligence | All approved domains | Read-only synthesis and decision support |
| AQIL / Quant | Markets, macro, crypto, DeFi | Research and paper-only experiments |
| Financial Research / Global Macro | Markets, macro, energy, trade | Research, scenarios, no execution |
| Market / Crypto / DeFi Intelligence | Markets, blockchain, DeFi, news | Public research and risk signals |
| Risk & Governance / Legal | All relevant sources, regulatory, cyber | Verification, controls and alerts |
| Security | Defensive cyber, software dependencies, infrastructure | Defensive prioritization |
| Business Ventures / Venture Foundry | Company, startup, labor, science, technology, demand | Opportunity discovery and validation |
| Technology / Scientific Research | Open source, papers, patents, vulnerabilities | Technology and research monitoring |
| Treasury / Founder Wealth | Approved financial evidence only | Read-only reconciliation and analysis |
| Whetzy Division | Only approved aggregate public/product-safe data | Read-only, minimum necessary; separate business boundary |

No individual-level sensitive demographic, health, employment or political profiling is authorized by this plan.

## 11. Adapted implementation roadmap

These are GDI work packages, **not additional canonical WI waves**. They map into W0, W1, W10, phases 12, 13, 14, 17, 18 and 19.

| Work package | Scope | Exit evidence |
|---|---|---|
| GDI-00 | Read-only reality audit and overlap map | Exact refs, callers, stores, tests, gaps and evidence |
| GDI-01 | Canonical contracts, source/dataset schema and rights matrix | Reviewed ADRs, schemas, compatibility and veto rules |
| GDI-02 | Registry/Gateway foundation | Authenticated read path, default deny, audit and isolation |
| GDI-03 | Official macro/open statistics | Dataset-level rights, sample, schema, history and reproducible ingest |
| GDI-04 | Company filings and selected market data | Price semantics, fair-access, point-in-time and cost model |
| GDI-05 | Blockchain and DeFi research | RPC/indexer provenance, chain identity and paper-only boundaries |
| GDI-06 | News and events | Source groups, event deduplication, claim-level evidence and injection defense |
| GDI-07 | Weather, climate, geospatial, energy and agriculture | Spatial/temporal metadata, licenses and quality rules |
| GDI-08 | Science, technology, cyber and regulation | Citation, dependency, vulnerability and legal-source lineage |
| GDI-09 | Entity resolution, temporal graph and signals | Evidence-backed edges, confidence, revisions and reproducibility |
| GDI-10 | Department gateway, resilience and operational review | ACL/negative tests, quota, revocation, backup, fallback and Owner approval |

If a capability already exists, extend it rather than rebuilding. Independent work packages may proceed in parallel only when their shared contracts and security dependencies are explicit.

## 12. Acceptance requirements

A source is not operational until all are evidenced: provider identity, official docs, dataset terms, permitted purpose, endpoint reachability, sample retrieval, schema validation, bounded acquisition, authorized retention, normalization, provenance, quality, freshness, department ACL, observability, quota/cost, recovery, reproducible tests and approval.

A connector is not resilient until outage, 429, 5xx, credential expiry, schema drift, duplicate delivery, interrupted pagination, disk-full, restart, rights revocation and backup/restore paths are tested.

No GDI source is approved merely because its connector works. No operational percentage is published from file counts or dashboard cards.

## 13. Governance and prohibited activation

This plan authorizes documentation and design only. It does not activate sources, add credentials, create external accounts, run live data pulls, install packages, start workers, change budgets, enable trading, connect wallets, sign transactions, move money, publish externally or modify Whetzy.

Agents may discover, evaluate, draft and test within separately authorized limits. They cannot approve their own rights, elevate clearance, alter constitutional policy, grant themselves endpoint access or activate paid fallbacks.

FGT approval is required for implementation tranches, credentials, non-zero spend, provider activation, new data-retention purposes, commercial redistribution, external publication, production deployment and any financial/wallet action.

## 14. Open questions that must be answered before implementation

1. Which current source store is canonical for provider identity versus data publisher identity?
2. Which rights fields must be inherited into KnowledgeStore and AQIL, and which remain dataset-specific?
3. Which database/compartment owns global source metadata, acquisition state and payload artifacts?
4. Which data may be retained when raw storage is prohibited?
5. How are source revocation and license changes propagated to cached/derived data and existing signals?
6. What is the canonical department/compartment ACL vocabulary?
7. How do we prove that two providers are semantically comparable before fallback?
8. Which time-series formats and point-in-time requirements are required by each domain?
9. Which data sources justify daily, hourly or event-driven schedules on the laptop?
10. Which metrics justify migration from SQLite/Parquet to a server database or object store?
11. How are source independence, syndication and common upstream data detected?
12. How are contradictory claims preserved without majority-vote truth?
13. How do we keep Whetzy read-only and independently operable if WI is unavailable?
14. How do we verify provider terms, quota and pricing on a recurring schedule without accidental paid calls?

**Success criterion:** WI can explain what it knows, which exact dataset/version supports it, when it became available, what rights permit its use, which departments may access it, how uncertain it is, and how to reproduce or revoke the result.

## 14. GDI-00B technical crosswalk — status update 2026-11-29

GDI-00B has produced a source-to-responsibility crosswalk and closed the identified pre-transaction Owner authorization gap in the AQIL market-data catalog, experiment registry and research-run pipeline. Details, exact module boundaries and test limitations are recorded in [WI GDI-00B crosswalk and authorization hardening](WI_GDI_00B_CROSSWALK_AND_AUTHORIZATION_HARDENING_2026-11-29.md).

The next gate is not to activate providers. It is to complete the call graph across KnowledgeStore, KnowledgeRegistry, SafeWebFetcher, SafePdfFetcher, PublicWebResearch, feed ingestion, ResearchIntelligence, AQIL and InstitutionalGraph, including Mission Control consumers and database topology. GDI-01 contracts remain blocked until that crosswalk identifies the canonical source, rights, payload, evidence and distribution boundaries.

The new authorization regressions are authored, not executed. The source catalog remains metadata-only; rights remain unverified; datasets remain quarantined; no data acquisition or research execution is enabled.


### Provider onboarding authorization boundary

The external provider dossier registry is part of GDI's provider identity/capability onboarding layer, not the dataset-rights authority. Its Owner operations now use transaction-bound session verification. Dataset-level rights remain independently reviewed and unverified until the applicable evidence is assessed. See the GDI-00B crosswalk for exact boundaries and test status.


### GDI-00B Mission Control read-boundary finding

Before GDI-01, add service-level transaction-bound Owner authorization to the read-only KnowledgeStore, ResearchIntelligence and PublicWebResearch projections currently protected only by Mission Control's route precheck. Keep their trusted internal APIs backward-compatible where required, but ensure all Owner-facing HTTP routes call authenticated facades. Add revoked-session/no-read tests. This is P0 because a revocation between HTTP authentication and the SQLite read must not leave the service read authorized.


### GDI service-level Owner read facades

GDI-00B now adds authenticated read facades to KnowledgeStore, ResearchIntelligence and PublicWebResearch and routes Owner-facing Mission Control projections through them. PublicWebResearch search verifies Owner during quota reservation and again before persisting returned results. The persistent OwnerSessionAuthority path is the preferred configuration; bootstrap bearer fallback is retained for compatibility but cannot provide per-session revocation.


## 15. Approved register and work-package count reconciliation — 2026-11-30

GDI is included in the approved WI expansion planning baseline. See [WI Approved Expansion Register and Master Crosswalk](WI_EXPANSION_PROPOSAL_REGISTER_AND_MASTER_CROSSWALK_2026-11-30.md) for the full WI-AOS, WI 3.0 and canonical roadmap mapping.

**Count correction:** section 11 enumerates GDI-00, GDI-01, GDI-02, GDI-03, GDI-04, GDI-05, GDI-06, GDI-07, GDI-08, GDI-09 and GDI-10: **11 work packages**, not 10. The existing GDI table already includes all eleven; only the prose/count label is corrected. These work packages remain subordinate to the existing WI phases and programmes.

The planning approval does not grant data rights or authorize source acquisition, account creation, paid API usage, credentials, retention, provider activation, model training, external redistribution or production distribution. Current source rights and dataset entitlements remain individually unverified unless separately evidenced.
