# WI Global Data Intelligence — repository reality audit

**Date:** 2026-11-29  
**Repository:** \`Neopram/whetzy-intelligence\`  
**Canonical integration line:** PR #25, \`integration/wi-single-release-2026-11-28\` → \`main\`  
**Audit mode:** read-only repository/source inspection and public documentation research  
**Owner authority:** Founder / Owner (FGT)

## 1. Executive finding

WI has a meaningful but fragmented foundation for evidence-led research and external information intake. It does **not** yet have a unified global data acquisition, rights, normalization, historical storage, quality, and departmental distribution platform.

The correct strategy is to compose and extend the current services. Do not create a second Knowledge Engine, provider marketplace, market-data catalog, web fetcher, feed parser, or institutional graph without a proven gap and an explicit compatibility decision.

The strongest existing controls are default-disabled source registration, Owner-gated provider dossiers, quarantined web research, bounded HTTPS retrieval, immutable AQIL manifests, explicit research blockers, and paper-only financial boundaries. Preserve them.

## 2. Live repository and release snapshot

| Item | Live observation |
|---|---|
| Default branch | \`main\` |
| PR #25 | OPEN, DRAFT, unmerged; GitHub reported mergeable |
| PR #25 base | \`main@bb51d49097b9f0c00734f32b4b05570a9b5349ec\` |
| PR #25 head branch | \`integration/wi-single-release-2026-11-28\` |
| PR #25 HEAD at audit | \`4582abf1f865f53ff1d04b186030979687e504a7\` |
| Compare | 3,586 commits ahead, 0 behind |
| Changed files | 555 |
| Reviews / inline threads | 0 / 0 |
| Exact-HEAD workflow runs | 0 returned |
| Combined status | GitHub API returned 403; status unknown |
| Main | unchanged by this audit |

PR #24 and PR #26 were also re-fetched: both remain open and unmerged. PR #26's roadmap work is represented in PR #25's tree; retain it as provenance and do not merge it separately. The repository branch search returned 27 branch names across the available result page; no branch was deleted or rewritten.

The PR #25 body explicitly says its candidate is not release-ready. Its historic snapshots are not current evidence. This audit uses the live HEAD above. Mergeability is not test evidence.

## 3. Existing data-intelligence components

| Component | Evidence in candidate | Classification | Current boundary / gap |
|---|---|---|---|
| \`src/wi/institutional_market_data.py\` | \`InstitutionalMarketDataCatalog\`; tests in \`tests/test_institutional_market_data.py\` | REAL_IMPLEMENTATION | Metadata-only AQIL catalog. No network acquisition or payload storage. |
| \`src/wi/external_provider_registry.py\` | Provider dossiers, capability versions, independent reviews, FGT approval, revocation; tests | REAL_IMPLEMENTATION | External business/provider onboarding, not a dataset rights registry or data connector. Execution authority remains denied. |
| \`src/wi/knowledge.py\` | \`KnowledgeStore\`, sources, documents, claims, evidence and reviews; tests | REAL_IMPLEMENTATION | Document/claim corpus. Sources are Owner-enabled; documents are quarantined. No autonomous source discovery or global scheduler. |
| \`src/wi/public_web_research.py\` | Durable quota, deduplication, result hashes, quarantine and EventLedger transaction; tests | REAL_IMPLEMENTATION | Search-result intake, not structured dataset ingestion. |
| \`src/wi/web_ingestion.py\` | \`SafeWebFetcher\`, HTTPS allowlist, DNS pinning, redirect revalidation, byte/time bounds; tests | IMPLEMENTED | Safe fetch primitive; no global ingestion orchestration or demonstrated RuntimeHost call path. |
| \`src/wi/feed_ingestion.py\` | Bounded RSS/Atom parser; tests | IMPLEMENTED | Parser only; no polling, cursor, source registry integration or scheduled ingestion. |
| \`src/wi/research_intelligence.py\` | Source metadata, claims and evidence relations; tests | REAL_IMPLEMENTATION | Explicitly metadata-only; it does not fetch URLs. |
| \`src/wi/institutional.py\` | Time-bounded graph nodes/edges and Owner access | REAL_IMPLEMENTATION | Capability matrix says the graph is not RuntimeHost-wired; entity resolution and cross-compartment projections remain pending. |
| \`src/wi/aqil_research_pipeline.py\` | Immutable chronological experiment plans and blockers | REAL_IMPLEMENTATION | Deliberately blocks execution when rights are unverified and point-in-time payloads are absent. |
| \`src/wi/providers.py\` | Fixed-host model adapters and Tavily search adapter | REAL_IMPLEMENTATION | Not a general data-provider gateway. Public data class only by default. |
| \`config/research_provider_catalog.json\` | Tavily Search, disabled pending Owner setup | TEMPLATE/CONFIGURATION | One search-provider candidate; its recorded free-credit claim requires a fresh terms/quota check. |
| \`config/multichain_market_intelligence.template.json\` | Multichain market/wallet specification | TEMPLATE_ONLY | DESIGN_ONLY, read-only research/paper mode; no connected wallet, RPC or live trading. |
| \`config/source_evaluation_schema.json\` | Editorial perspective, ownership, methodology and claim-evidence axes | IMPLEMENTED_SCHEMA | Useful source assessment metadata, not data-use entitlement or legal clearance. |

### 3.1 Specific AQIL findings

The market catalog is explicitly metadata-only:

- Provider rights are constrained to \`OWNER_RECORDED_UNVERIFIED\`.
- Provider \`enabled\` is constrained to false.
- Dataset rights remain \`OWNER_RECORDED_UNVERIFIED\`.
- Dataset readiness is constrained to \`QUARANTINED_NOT_RESEARCH_READY\`.
- Instrument registration returns \`market_data_connected: false\`.
- Dataset registration returns \`data_payload_stored: false\`, \`network_access: DISABLED\` and \`paid_provider_access: DISABLED\`.
- The manifest records a SHA-256, source-as-of timestamp, ingestion timestamp, delay, calendar, corporate-actions status, quality flags, revision reference and retention days.
- It does not record or acquire the underlying payload.

The catalog uses a separate AQIL SQLite database at \`institutional_research/aqil_market_data.sqlite3\`. AQIL experiments, research pipeline, paper portfolio and risk governance share that AQIL database. Do not collapse it into the operational database without a data-compartment and transaction analysis.

### 3.2 Runtime and API wiring

- RuntimeHost constructs and exposes \`external_provider_registry\` and \`aqil_market_data\`.
- Mission Control exposes Owner-authenticated read projections for the AQIL market-data catalog and external provider dossiers/capabilities.
- Mission Control constructs \`PublicWebResearch\` and \`ResearchIntelligence\`; the Owner public-search route uses \`TavilySearchAdapter\`.
- The Tavily catalog entry is currently \`DISABLED_UNTIL_OWNER_SETUP\`; this is not an active global connector.
- RuntimeHost's optional \`public-web-research\` tool is only added if the catalog explicitly marks Tavily ENABLED.
- \`SafeWebFetcher\` and \`parse_feed\` are not shown as a common RuntimeHost ingestion pipeline in the inspected call paths.
- \`KnowledgeStore\` and the training-side \`KnowledgeRegistry\` have distinct responsibilities; their names and source contracts must be mapped carefully before consolidation.

### 3.3 Test evidence

The inspected test files cover meaningful negative cases: Owner authentication, quarantined datasets, append-only records, provider capability review, conflict declarations, revocation, RSS/Atom parsing, DTD/entity rejection, oversized feed rejection, HTTPS allowlists, private DNS rejection, redirect-host revalidation, public search deduplication/quota/quarantine, and audit rollback.

**All these are source/test-presence observations. No project tests were executed in this audit.** Exact-HEAD Python/Node verification, HTTP/E2E, migration, multi-process, crash recovery, security and restore evidence remain separate release gates.

## 4. Gap register

| ID | Gap | Why it matters | Disposition |
|---|---|---|---|
| GDI-G01 | No canonical global source/dataset registry | Providers, endpoints, datasets, licenses and capabilities are spread across different bounded services | Design a canonical contract and reuse/link existing records |
| GDI-G02 | Rights are not independently verified at dataset-purpose level | Free access does not imply commercial use, storage or redistribution | Separate entitlement service and hard veto |
| GDI-G03 | No common connector contract across REST/SDMX/RSS/files/RPC/MCP/geospatial | Format-specific primitives cannot yet form a consistent pipeline | Define adapters; implement only priority formats |
| GDI-G04 | No shared ingestion orchestrator | No common scheduling, cursor, idempotency, rate-limit and recovery contract | Lightweight orchestrator after source audit |
| GDI-G05 | No authorized raw/normalized data archive | AQIL stores metadata and hashes, not point-in-time payloads | Storage design with dataset-specific retention |
| GDI-G06 | No canonical temporal model across domains | Revisions and publication/observation/receipt times can create look-ahead bias | Bitemporal and point-in-time contracts |
| GDI-G07 | Quality engine is not global | Flags are not comparable quality evidence | Dataset-specific quality rules and reports |
| GDI-G08 | Entity resolution is incomplete | Same-name companies, tokens, events and instruments may be conflated | Evidence-backed entity resolution |
| GDI-G09 | Institutional graph is not connected to the data pipeline | Evidence cannot yet become a reliable cross-domain world model | Link graph projections to approved provenance |
| GDI-G10 | Departmental data gateway is not demonstrated | Agents could bypass shared rights/quotas if given direct endpoints | Central gateway and deny-by-default tests |
| GDI-G11 | No global source-health/fallback control plane | Provider outages, schema drift and revocations are not managed consistently | Per-provider health and semantic fallback rules |
| GDI-G12 | Catalog and provider facts become stale | Pricing, quotas, licenses and terms change | Evidence expiry and scheduled re-review |
| GDI-G13 | Potential overlap among source registries and fetchers | Duplicate policy and inconsistent rights states | Caller/contract crosswalk before implementation |
| GDI-G14 | Data discovery is not connected to source approval | Discovery can be mistaken for permission | Discovery proposals never self-authorize |

## 5. Signal Lab independent review

**Reviewed public references:** \`https://signal-lab.qdt.ai/\`, \`https://signal-lab.qdt.ai/mcp\`, \`https://signal-lab.qdt.ai/terms\`, \`https://signal-lab.qdt.ai/privacy\`, and the Hugging Face catalog snapshot.

Verified from the publisher's current public pages:

- The service identifies its operator as Quantum Data Technologies Ltd. (QDT), Canada.
- The catalog page reports 1,860 free/free-to-start entries and a last-check date of 2026-11-23. These are publisher-reported catalog counts, not independently verified source counts.
- The MCP page documents a public Streamable HTTP endpoint at \`https://signal-lab.qdt.ai/api/mcp\`, no API key, and 27 tools.
- 25 tools are described as read-only. \`suggest_source\` and \`feedback\` submit items to a private review queue; WI must not call them during discovery.
- The documented request body cap is 16 KB and the stated approximate rate is 120 requests/minute per client.
- Signal Lab says it does not host or redistribute the underlying third-party data. Provider terms remain independently binding.
- The Hugging Face catalog snapshot declares CC BY 4.0 for the catalog compilation only; that license does not grant rights to the underlying datasets.
- Signal Lab's website terms permit reasonable lawful use of catalog files, but the terms and the snapshot license must not be conflated.
- Catalog metadata is screened for injection-style text according to the publisher; provider websites and returned data remain untrusted.

**Not verified in this audit:** a live MCP initialize/tools-list handshake, every tool's runtime behavior, the complete catalog contents, the source-level accuracy of all entries, or the license of every provider. The MCP endpoint is documented as POST-only; no mutation tools were called.

**Decision:** USE_AS_DISCOVERY_DIRECTORY, not source of truth, rights authority, data host, entitlement service or automatic connector installer. Build a read-only discovery adapter only after endpoint security and protocol tests. Every candidate must be rechecked at its original provider.

## 6. Initial public-source evidence

| Source | Evidence checked | What is established | What is not established |
|---|---|---|---|
| World Bank Data Catalog | Official public-licenses and dataset terms | Default CC BY 4.0 for many Bank-produced datasets, with dataset-specific exceptions and additional terms | Blanket rights for every third-party dataset or every API material |
| Eurostat API | Official API introduction | Free programmatic API; updated twice daily; latest-version behavior and no historical version archive documented | Historical point-in-time snapshots or all downstream reuse rights |
| ECB Data Portal | Official SDMX service documentation | REST SDMX data retrieval and metadata-driven discovery are documented | Dataset-level reuse/retention rights and live endpoint test |
| SEC EDGAR | Official developer resources | Public JSON APIs, fair-access rules, declared User-Agent and max 10 requests/second | A general commercial redistribution license or full terms analysis |
| OpenAlex | Official API authentication/rate-limit help | Free basic API; documented keyless and free-key rate limits | Full-text rights for linked works or blanket rights for all underlying content |
| Signal Lab | Publisher's website, MCP page, terms and privacy | Active catalog pages, publisher identity, MCP tool description and catalog caveats | Actual protocol handshake and provider-level rights |

## 7. Acceptance snapshot and release constraints

Live candidate acceptance file: \`config/master_continuation_acceptance.json\`.

- 214 controls; 4 PASS, 141 IN_PROGRESS, 67 NOT_STARTED, 2 BLOCKED, 0 WAIVED.
- \`W10-05\` Institutional market-data catalog and rights remains IN_PROGRESS.
- \`W10-06\` Preregistered research hypothesis registry remains IN_PROGRESS.
- \`W10-07\` Reproducible backtest/statistical validation remains IN_PROGRESS and blocked by rights, point-in-time data, independent model-risk approval and clean-room reproduction.
- The separate legacy transformation registry contains 12 gates W0–W11: W0–W10 IN_PROGRESS and W11 BLOCKED. All 12 gates remain unclosed.
- The ten-leap status file is a different taxonomy and must not be used as the 12-wave denominator.
- The canonical roadmap phases 00–20 are a third taxonomy. Do not add these denominators together.

No GDI acceptance control is promoted by this audit. Proposed GDI controls belong in the plan until FGT approves their mapping into the canonical acceptance registry.

## 8. Audit conclusion

GDI is a high-value extension of the existing W0/W10/phase-12/phase-14/phase-17 work. The first implementation priority is not a new connector fleet. It is the canonical source/dataset/rights contract and the exact mapping between current stores, callers, compartments and evidence.

No code, schema, database, dependency, provider configuration, wallet, external account, worker, deployment or financial state was changed during the read-only audit. Documentation-only integration is recorded separately.

## 9. GDI-00B follow-up — 2026-11-29

The technical crosswalk and transaction-bound AQIL authorization tranche is recorded in [WI GDI-00B crosswalk and authorization hardening](WI_GDI_00B_CROSSWALK_AND_AUTHORIZATION_HARDENING_2026-11-29.md).

Newly verified source-level distinctions:
- `InstitutionalMarketDataCatalog` remains metadata-only; it does not fetch or store market payloads.
- `AQILExperimentRegistry` preregisters immutable experiments but does not execute them.
- `AQILResearchPipeline` records blocked run plans; execution remains disabled and holdout access remains untouched.
- KnowledgeStore, provider onboarding, web/feed transport, research provenance and InstitutionalGraph have different responsibilities and must be composed rather than duplicated.

Authorization hardening now binds Owner verification to the active SQLite transaction for AQIL market-data provider/instrument/dataset registration and snapshots, experiment preregistration and snapshots, and research-run preparation, status reads and snapshots. Authority/database path mismatch is rejected when the authority exposes its database path.

Regression tests were added and are **NOT EXECUTED**. No connector activation, payload ingestion, research execution, merge or deployment occurred.


### Additional GDI provider-registry hardening — 2026-11-29

The external provider dossier registry is now included in the transaction-bound authorization tranche. Owner dossier creation, capability recording, provider/capability inventory reads, capability Owner approval and provider revocation verify the session on the active SQLite transaction. Independent reviewer qualification remains a distinct runtime-principal check. Regression tests were authored, not executed.


### Mission Control service-boundary gap discovered — 2026-11-29

AQIL GET routes now reach transaction-authenticated service snapshots. However, the KnowledgeStore, ResearchIntelligence and PublicWebResearch GET projections are currently guarded at the Mission Control HTTP boundary without a demonstrated service-level Owner check in the same SQLite read transaction. This is a P0 follow-up for GDI-00B: add authenticated read facades and revoked-session regression tests rather than treating the HTTP precheck as sufficient.


### GDI read-service facades added — 2026-11-29

KnowledgeStore, ResearchIntelligence and PublicWebResearch now expose transaction-authenticated read facades for their Owner-facing projections, and Mission Control passes the exact Owner token to those methods. Public web search also re-verifies Owner in the quota and result-persistence transactions. Persistent session authority is preferred; bootstrap-token fallback remains for deployments without session persistence and has no per-session revocation semantics. Regression tests are authored, not executed.
