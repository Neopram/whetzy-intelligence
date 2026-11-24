# Open-Source Reference Review

Reviewed through GitHub repository files on 2026-11-24. This is a design-pattern review, not an endorsement, security audit, dependency approval or claim that WI integrates these projects.

| Project | Observed design ideas | WI adaptation | Not adopting |
|---|---|---|---|
| [ClawMetry](https://github.com/vivekchand/clawmetry) | Timeline of real agent sessions/tool calls, per-runtime cost visibility, health/alerts, explicit runtime compatibility limits, observation as default, controls opt-in | Event-backed Mission Timeline; per-provider/agent usage; runtime capability matrix; clear distinction between observed, inferred and controllable state | No copying code/assets; no reliance on proprietary paid features; no assumption all runtimes expose the same telemetry |
| [Personal Model](https://github.com/Intuition-Lab/personal-model) | Evidence-linked memory, inspect/correct/export, provenance and portable context across model clients | WI's compact historical ledger, provenance links, corrections as superseding events, model/runtime continuity protocol | No importing personal activity surveillance; no automatic capture of unrelated private data |
| [Hexis](https://github.com/QuixiAI/Hexis) | Provenance as a structural property of recall; source attribution; contradiction tracking; distinction between observed state and inferred beliefs | Every memory claim must carry source/trust/freshness metadata; contradiction register; retrieval exposes evidence, not unsupported summary | No adoption of its architecture or code without separate license/security review |
| [Gentleman AI](https://github.com/Gentleman-Programming/gentle-ai) | Dependency-first onboarding, persistent memory, skills, SDD, permissions and repeatable agent configuration | WI startup orientation, project registry, dependency inventory and policy-first agent readiness | WI development remains direct GitHub implementation by ChatGPT; no external coding agent as project executor |
| [Go API Boilerplate](https://github.com/vardius/go-api-boilerplate) | Event-sourced aggregates, versioned events, projections, transactional outbox, standard-library-first approach, contract tests | Keep initial runtime lean; evolve toward transactional event/projection handling and contract suites before production | No wholesale framework adoption or unnecessary services |

## Design conclusions
1. Mission Control must display real events, not synthetic agent animations.
2. Observation, inference, permission and control are different states and must be visible.
3. Memory recall is incomplete without provenance, freshness, confidence and correction history.
4. Model/runtime upgrades are migrations with regression tests, not silent replacement.
5. A project registry and startup checklist should make agents understand the current repository before receiving work.
6. Provider integration needs an explicit capability matrix; never imply that a runtime exposes data or supports pre-action blocking when it does not.
7. Avoid copying code; implement WI-specific contracts and conduct license/security review before any dependency is adopted.

## Known limitation
GitHub code search excerpts and selected project documentation do not substitute for full repository, dependency, license, security and maintenance audits. No third-party code is copied into WI by this review.

## Additional V2 research — knowledge, markets and interface

Reviewed against upstream GitHub metadata/README on 2026-11-24. This remains a shortlist, not a dependency approval.

| Project | Upstream evidence | WI adaptation | Decision / caution |
|---|---|---|---|
| [LlamaIndex](https://github.com/run-llama/llama_index) | MIT; document processing platform; current README highlights parsing/extraction and points to LiteParse for open parser work | Adapter for document ingestion, retrieval and connector normalization; preserve WI-owned source registry and citations | Candidate. Do not assume every parser or hosted service is free; evaluate each component and license separately |
| [Docling](https://github.com/docling-project/docling) | MIT; document conversion/understanding for GenAI, active upstream repository | PDF/DOCX/HTML layout-aware parsing, tables and source structure | Strong candidate for local parsing; test memory/CPU cost on the owner's hardware and validate OCR quality |
| [Arize Phoenix](https://github.com/Arize-ai/phoenix) | Open-source, self-hostable AI observability; OpenTelemetry/OpenInference traces, evaluations, datasets and experiments | Evaluate retrieval grounding, tool traces, model comparisons and regression experiments | Candidate; inspect telemetry defaults, storage and resource use; do not send private Whetzy learner data without approval |
| [NautilusTrader](https://github.com/nautechsystems/nautilus_trader) | Rust-native event-driven trading engine; repository declares LGPL-3.0 | Later research/backtest engine for event-driven simulations, multi-venue data and realistic execution assumptions | Powerful but heavyweight; LGPL obligations require review; keep order execution adapters disabled |
| [LEAN](https://github.com/QuantConnect/Lean) | QuantConnect algorithmic trading engine repository; metadata/license and build requirements need a dedicated review before adoption | Alternative backtesting/research engine to compare against NautilusTrader | Candidate only; no immediate integration or claim of all asset/venue data being free |
| [PixiJS](https://github.com/pixijs/pixijs) | High-performance 2D renderer with WebGL/WebGPU, touch/mouse input and dynamic assets | Preferred candidate for an animated 2D/isometric office renderer, subject to prototype benchmark | Better fit than full 3D for initial resource constraints; keep accessible list/desk view |
| [xyflow](https://github.com/xyflow/xyflow) | MIT; node-based React/Svelte/Vue UI library | Workflow designer, mission graph, data lineage and agent handoff visualization | Complement to office scene, not a renderer for the office itself |

### Architecture decision
Build WI's own thin, event-driven office and Mission Control. Use PixiJS for the office scene, xyflow for workflow/mission graphs, and Phoenix-compatible OpenTelemetry traces for agent observability. Use Docling/LlamaIndex behind a source registry and safe fetcher for documents. For financial research, compare NautilusTrader and LEAN only after the market data and legal gates are defined. No wholesale copy of these projects.

### Resource-aware deployment
The user's previously measured Windows laptop has limited free RAM and disk headroom. Initial deployment should therefore be modular and local-first: one renderer, one lightweight index, bounded PDF ingestion, low-concurrency workers and optional services started on demand. Phoenix, a full market engine and large embedding models should not all be installed by default.
