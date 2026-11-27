> **Historical baseline:** This is the 2026-11-24 implementation snapshot for the original V2 baseline. It is not a live repository or pull-request status report. Current runtime integration, scheduler call graph, budget recovery and test-verification state are documented in the latest WI continuation/audit documents.

# WI V2 Implementation Status — Evidence-Based Closure
Historical baseline: 2026-11-24 · Original source branch: architecture/evolution-memory-control-room · PR #2 MERGED into main on 2026-11-24

## Repository facts checked (historical snapshot; current PR topology is maintained in docs/WI_INSTITUTIONAL_GOVERNANCE_INTEGRATION.md)
- 39 agent profile seeds are present in config/agents.json. These are identities/configuration, not running model processes.
- The skill taxonomy contains 145 skill entries across engineering, AI, security, education, product, research, finance, quant, legal and live-document intelligence.
- Headquarters has three configured floors (Whetzy, Financial, WI Core) and 30 rooms, including Pixel's Product Excellence office, Whetzy Audit, Vegeta's Chief suite, Felix Treasury, Congress and Regulatory/Licensing.
- Avatar registry capacity is 160, with 39 original avatar briefs and at least 100 slots reserved for future identities. No avatar artwork has been rendered yet; Felix's brief specifies an original black-cat mascot, not the Felix the Cat likeness.
- Market taxonomy contains 38 asset-class categories and 40 strategy families. This is a research taxonomy, not proof of vendor coverage or live market feeds.

## New core services present in the branch
- src/wi/training.py: quarantined knowledge-source registration/review, evidence-gated mentorship and independent skill assessment. src/wi/pdf_ingestion.py adds HTTPS-only, allowlisted, DNS-pinned PDF retrieval and an optional offline Docling parser. The approved-host list remains empty, so no online source is currently enabled.
- src/wi/pulse.py: Institutional Pulse survey creation, positive/negative/improvement responses and small-sample suppression.
- src/wi/governance.py: council membership and WI Director challenge/vote/owner-ratification records.
- src/wi/signals.py: research-only market signal dossier workflow with assigned specialist reviewers, independent risk and verification reviews, chamber voting and presentation to FGT. It does not connect to brokers or place orders.
- src/wi/owner_channel.py: persistent local FGT inbox service. It is not yet a live notification transport.
- src/wi/scheduler.py: durable task queue primitives with leases, retries, checkpoints and independent acceptance. It does not execute models or tools.

## Configuration added
- Model catalog includes a disabled candidate for NVIDIA Nemotron 3 Ultra (free) through OpenRouter. It is public-data-only, has zero verified quota in the catalog, no WI benchmark and is not selectable until terms/privacy/quota are verified. The free plan does not offer EU in-region or data-policy-based routing.
- Knowledge source allowlist remains empty.
- Whetzy integration manifest remains disabled and read-only-first.
- Avatar registry, mentorship, chamber, Institutional Pulse and market-coverage registries are versioned.
- Manual owner configuration is currently repository configuration, not a graphical editor.

## Department bootstrap decisions
- Vegeta is the acting Chief of Global Markets by bootstrap assignment. It is not yet independently validated as an expert. Its cross-asset/multi-horizon training and assessment are specified.
- Felix is Treasury Steward: read-only reconciliation, runway and budget intelligence; no custody, private keys, signing or transfers.
- Pixel is Whetzy Product Excellence & Gamification lead; it proposes improvements for FGT's decision.
- Whetzy Auditor is separate from the product team. Whis and Aegis are financial independent-audit/red-team identities.
- Themis is Regulatory & Licensing Steward for issue spotting and license/terms monitoring, not a substitute for qualified counsel.
- WI is the general mentor and permanent council adviser. If replaced as Director, it becomes Founding Steward & FGT Liaison with direct FGT channel and high advisory priority, but no root privilege or policy override.

## What is not yet operational
1. No authenticated long-running agent runtime is started by Mission Control.
2. Office movement remains event-projection only; room-to-room travel animation is triggered only by newer explicit location events, but real authenticated runtime events are not yet emitted by agents.
3. A secure PDF retrieval primitive exists, but the source allowlist is empty; no online PDFs can currently be fetched through WI. Docling is optional and requires pre-cached models plus HF_HUB_OFFLINE=1. General website/RSS/API connectors, malware scanning, page-level indexing and retrieval evaluation are not yet wired.
4. No provider API key is configured and no cloud model is enabled. No paid fallback exists.
5. No market-data vendors/feeds are configured. Signal service cannot generate real-time market research without licensed/fresh source adapters.
6. The signal workflow has no broker adapter and no execution capability; this is intentional.
7. Institutional Pulse, Congress, bidirectional FGT inbox, mentorship and research dossiers have service primitives but are not yet surfaced as authenticated production UI workflows.
8. Whetzy Admin was source-audited: current Command Center has 7 live workspaces and 13 tab IDs, with owner/2FA backend boundary and contract/E2E tests. WI's service principal and integration API remain disabled. Production Admin configuration and live visual rendering were not inspected.
9. 39 original avatar briefs are registered; image assets have not been rendered or licensed. Avatar IDs are not image files.
10. Owner graphical configuration editor, external notification delivery, full 3D office and rendered avatar assets are not complete. The current UI is an interactive 2D architectural floor plan with an angled perspective toggle.

## Validation state
GitHub Actions runs are failing before a runner is assigned: runner name is empty and there are zero executed steps. Therefore no new test result is claimed. PR #2 was subsequently merged into main on 2026-11-24. The runner failure remains historical evidence that the earlier CI attempt executed zero steps; merge status does not establish successful test execution or production operation.

## Next implementation gates
1. Establish runtime identity, session binding and capability-token enforcement; integrate the scheduler without bypassing the policy engine.
2. Build an isolated allowlisted fetch service and PDF parsing adapter with SSRF/DNS-rebinding protection, MIME/signature checks, malware scanning, byte/page limits and page citations.
3. Add local indexing and retrieval evaluation; keep confidential corpora local or behind explicitly approved data-processing terms.
4. Build read-only market data connectors and instrument/venue metadata registry; verify licenses and delays.
5. Complete signal schema (probability calibration, expected-return distribution, scenarios, source freshness and expiration), independent reviewer identity mapping and replay tests.
6. Surface Congress, Pulse, FGT inbox, knowledge library, signal dossier and Owner Configuration Center in Mission Control.
7. Add browser visual tests for the 30-room campus, responsive/accessibility fallback, reduced motion and timeline replay.
8. Integrate Whetzy through synthetic learner tenant and narrow read-only contracts; only FGT may approve changes through Whetzy's existing owner/2FA flow.

## Closure rule
A design item becomes operational only when a runnable implementation, authenticated permission boundary, tests executed in CI, observability, documentation and rollback path all exist. A config entry, role seed or documentation page alone is not completion.
