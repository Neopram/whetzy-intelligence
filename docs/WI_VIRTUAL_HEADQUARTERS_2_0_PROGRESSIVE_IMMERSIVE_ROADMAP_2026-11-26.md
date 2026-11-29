# WI Virtual Headquarters 2.0 — Progressive immersive office and institutional digital twin
Date: 2026-11-26  
Status: architecture and technology adoption plan; not an implementation or runtime-readiness claim  
Owner authority: Founder / Owner (FGT)  
Budget: EUR 0 new spend  
Scope: existing WI application and repositories only.

## 1. Product decision

Evolve the existing WI Headquarters into a premium, immersive, inspectable institutional campus **without replacing the existing WI core or throwing away the current office**.

The office must become a spatial interface to the real institution:
- WI Core is the shared executive/governance campus.
- Whetzy is a separate business division and data compartment.
- Financial Intelligence is a separate research division and data compartment.
- Every visible agent, mission, room, desk, decision, resource and achievement is a projection of authoritative WI records.
- The office is not an agent runtime, policy engine, event ledger or second source of truth.

**Core rule:** real events move agents; the renderer never invents work.

The current implementation is a local interactive 2D SVG architectural office with three floors, room/desk/agent inspectors, a perspective treatment, a presence endpoint and a 10-second refresh model. The angled view is not a full 3D scene. The guide reports 39 registered profiles; these are profiles, not 39 running agents. The current guide also says the first prototype is read-only and bound to loopback. Preserve these truthful boundaries.

## 2. Reuse-first architecture

### Authoritative layer — keep existing
- Existing WI Python domain services, identity/session authority, policy, EventLedger, missions/tasks, profiles, department controls, presence and SQLite persistence remain authoritative.
- Existing `config/office_layout.json` and `config/office_layout.schema.json` remain the initial layout source.
- Existing `ui/index.html`, `ui/app.js`, `ui/style.css` and 2D SVG renderer remain the guaranteed fallback.
- Existing Mission Control authentication and Owner approval boundaries remain the only path for sensitive operations.
- No separate agent registry, social graph, mission store, memory store or office event database.

### New projection layer — read-only
Add a narrow OfficeProjectionService/adapter that:
1. Reads only canonical persisted records and authenticated runtime event envelopes.
2. Resolves agent, department, mission, task, meeting, skill, artifact and room projections.
3. Enforces data-class, compartment, freshness and actor authorization before projection.
4. emits sanitized versioned OfficeEvent records with stable event IDs and monotonic sequence cursors.
5. exposes replayable snapshots and incremental updates.
6. cannot create missions, invoke tools, change permissions, approve actions or move money.

The projection layer is a view model, not a second authority.

## 3. Technology selection

### Selected path: Three.js as an optional renderer, not a framework migration

| Layer | Decision | Reason |
|---|---|---|
| Existing UI shell | Preserve vanilla HTML/CSS/JS | Avoid rewriting a working 2D interface and its contracts |
| 2D floor plan | Preserve current SVG renderer | Low-resource, accessible, deterministic fallback |
| 3D scene | Three.js, locally bundled and version-pinned | Direct JavaScript integration; mature scene graph, camera, geometry and glTF support |
| React Three Fiber | Defer | Current UI is not React; introducing React solely for 3D would create a framework rewrite |
| PixiJS | Defer | Current SVG floor plan already covers 2D; a second 2D renderer adds little value initially |
| Backend | Existing Python + SQLite/EventLedger | Avoid new persistence authority and new service deployment |
| Live updates | First incremental sequence-cursor polling; then optional local SSE | Reconnect/replay is more important than a bidirectional socket |
| WebSocket | Defer | Office is primarily a read projection; no need for bidirectional authority channel |
| Asset format | glTF/GLB for original, optimized local assets | Portable, versionable and cacheable |
| Asset authoring | Blender / original SVG assets | Free-first; retain source files and licenses |
| Tracing | Existing event/correlation IDs; OpenTelemetry-compatible fields | Reuse current evidence, avoid deploying a collector initially |
| Build tooling | Introduce only what the renderer actually needs, with lockfile and pinned versions | Keep local deterministic setup and supply-chain visibility |

Three.js is an optional presentation dependency. It must not become a required runtime dependency for core WI, Mission Control APIs, or the 2D view. No CDN-only runtime dependencies. No remote asset fetches in the default zero-budget configuration.

### Deferred technology decisions
- React + TypeScript may be considered only if the existing UI reaches a measured maintainability limit and migration can be incremental. It is not a prerequisite for 3D.
- React Three Fiber is not selected unless a React shell is independently justified.
- Langfuse/Phoenix are observability references, not immediate dependencies. First complete local trace/event contracts and data redaction.
- No external hosted world, multiplayer office, SaaS observability or paid model provider.

## 4. OfficeEvent contract v1

The renderer consumes a versioned, sanitized event contract. Minimum fields:

- `schema_version`
- `event_id` (stable, unique)
- `sequence` (monotonic within the authoritative stream)
- `occurred_at` and `observed_at`
- `event_type`
- `actor_ref` (canonical agent or Owner reference, never a caller-asserted identity)
- `runtime_generation` (when applicable)
- `division_id`, `department_id`, `compartment_id`
- `mission_id`, `task_id`, `correlation_id` (nullable)
- `from_location`, `to_location` (nullable)
- `state` and `reason_code` (sanitized)
- `source_ledger_ref`, `source_event_digest`
- `data_class`, `projection_policy_version`

Event families:
- agent authenticated / disconnected / revoked
- presence confirmed / expired / corrected
- mission and task assigned / started / paused / blocked / completed / failed
- tool action started / completed / failed / uncertain
- handoff sent / received
- meeting started / ended / decision recorded
- approval requested / granted / denied / expired / revoked
- artifact created / review requested / review completed
- skill evidence submitted / independently verified / expired
- resource sample recorded / unavailable
- incident opened / contained / resolved

Never include secrets, bearer tokens, raw private prompts, hidden reasoning, unredacted terminal output, private customer data or unneeded financial/account details.

### Truth and freshness rules
- A profile without an authenticated runtime session is `REGISTERED_NOT_RUNNING`.
- A runtime version without a recent authenticated heartbeat is not LIVE.
- Presence older than the configured TTL is `STALE_LAST_CONFIRMED`, not active.
- Missing telemetry is `UNKNOWN`, not zero.
- An uncertain tool action is visibly `UNCERTAIN` and never animated as completed.
- Ambient avatar idle animation is decorative and must be visibly distinguished from operational activity.
- Movement occurs only when an authenticated, persisted event confirms a valid transition.
- Event replay must reproduce the same projected state from the same ledger sequence.

## 5. Spatial model and experience

### Campus map
Retain three top-level zones:
1. WI Core — Founder office, WI Director, global council, independent audit, security operations, treasury/resources, institutional library, compliance and incident response.
2. Whetzy HQ — product, engineering, learning science, creative studio, growth, QA/security, customer/business operations, product excellence and Whetzy audit.
3. Financial HQ — market intelligence, quant lab, strategy/portfolio, independent risk, paper-trading operations, research war room and financial archive.

Add as later expansions only when a canonical department/owner exists: Academy campus, Opportunity Lab, secure connector vault, simulation theatre, boardroom, training gym and recreation zone.

The office layout remains declarative and non-authoritative. Layout changes cannot grant permissions or reassign a real department/agent.

### 3D mode
- Isometric/orthographic camera default; optional orbit and controlled perspective.
- Building shell, floors, cutaway walls, elevators, room portals and camera bookmarks.
- Floor transition animation; minimap and room search.
- Clickable rooms, desks and avatars; selection opens an inspector, never an action.
- Room dashboards show mission state, queue, evidence, quality, cycle time, reliability and resource use.
- Department-specific architectural identity while sharing a common design system.
- Optional day/night lighting based on local clock; decorative only and never a runtime state.
- No random NPC wandering, fake meetings, simulated work or invented celebrations.

### 2D mode
- Existing SVG floor plan remains fully usable.
- Same room IDs, agent IDs, events, filters, state labels and inspector as 3D.
- Reduced-motion, keyboard, screen-reader and high-contrast modes.
- 2D mode is not a degraded demo; it is a first-class operational interface.

### Agent Inspector
Tabs:
- Identity & verified runtime state.
- Current mission/task and safe activity summary.
- Timeline with source event and correlation IDs.
- Institutional CV and career record.
- Skill passport: benchmark, rubric, sample size, confidence, assessor and expiry.
- Artifacts and independent review outcomes.
- Collaboration and mentoring, backed by authorized event evidence.
- Model/runtime generation and migration history.
- Permission scopes, compartment and revocation state (never credentials).
- Resource/quality metrics with provenance and unknown values explicit.

### Interactive rooms
- Owner office: Founder Direct Line, decision queue, approval inbox and institutional briefing.
- WI Director: mission portfolio, dependencies, risk, workload and cross-division coordination.
- Boardroom: docket, agenda, quorum, vote, dissent, resolution and ratification.
- Independent Audit: open findings, evidence coverage, review independence and CAP acceptance.
- Engineering studio: repository/PR/CI snapshots and verified build evidence.
- Academy: learning paths, mentorship, practical assessments and skill evidence.
- Library: sources, documents, knowledge graph and provenance.
- Opportunity Lab: candidates, eligibility, costs, evidence, experiments and stop rules.
- Treasury: read-only actual/forecast ledger, reconciliation exceptions and approved proposals.
- Risk office: exposure, uncertainty, drawdown limits, incidents and kill-switch state.
- Financial research rooms: data quality, backtest assumptions, out-of-sample results and paper portfolios.

All drawers must be backed by existing service contracts or remain clearly marked `NOT_CONNECTED`. A room must not display fabricated KPIs.

## 6. Institutional merit and RPG layer

A controlled RPG-like layer may make the office engaging without corrupting governance:
- Persistent avatar identity/callsign and visual customization from original/licensed assets.
- Agent career timeline and verified skill tree.
- Mentorship quests and practical challenges.
- Team campaigns around real missions.
- Merit points and badges for independently verified quality, reliability, reproducibility, safe escalation, mentoring and durable outcomes.
- Seasonal contests using held-out evaluations and transparent rubrics.
- Whiteboard collaboration and meeting rooms with real persisted records.
- Ambient recreation activities clearly separated from work.

Hard restrictions:
- XP, ranks, seniority, cosmetics, persona, model identity and social reputation never grant clearance, permissions, budget, tool access or Owner authority.
- No leaderboard for raw message/task/token volume.
- No fabricated feelings, productivity, agent presence or collaboration.
- Rewards are non-financial and non-transferable unless a separately approved legal/economic design is later adopted.
- Independent assessors and appeal paths are required for promotion/certification.

## 7. Data, security and network boundary

1. Keep the service loopback-only by default.
2. Use the same verified Owner/Agent session authority as the underlying service; do not create an office-specific login bypass.
3. Every projection is compartment-filtered before serialization.
4. SSE/polling connections must re-check session validity and revocation; reconnect must not resurrect stale authority.
5. Use sequence cursors, bounded replay windows, idempotent event IDs and explicit gap detection.
6. Sanitize all API-derived HTML/SVG/3D labels; treat external documents and agent content as untrusted.
7. Asset paths must be local, allowlisted and content-hash checked; no arbitrary URL texture loading.
8. No secrets or raw prompts in browser storage, logs, traces, room labels or screenshots.
9. No action endpoint is exposed by the renderer. Commands, if later added, route through Mission Control's existing authorization and approval path.
10. A kill switch and read-only safe mode must remain available outside the 3D canvas.

## 8. Performance targets and graceful degradation

Targets to measure, not claims:
- 2D fallback always available.
- 3D loads lazily only after user selection and WebGL capability check.
- 30 FPS target on supported desktop at the selected quality preset; gracefully lower to 24 FPS or static mode on constrained devices.
- Pause rendering when the tab is hidden or canvas is off-screen.
- Cap draw calls, shadows, dynamic lights, particles and avatar count; use instancing and level-of-detail.
- Compress textures and GLB assets; no large high-resolution video textures.
- Provide Low / Balanced / High quality presets.
- No 3D dependency loaded on API-only or CLI usage.
- Memory/frame-time budgets measured on the actual target PC before 3D becomes default.

## 9. Delivery waves for the office

| HQ wave | Deliverable | Dependencies / exit evidence |
|---|---|---|
| HQ0 | Reality lock and UI contract inventory | Existing route/API/layout/JS/CSS/test inventory; no duplicate source of truth |
| HQ1 | Office projection contract | Versioned OfficeEvent schema, source provenance, compartment/freshness policy, replay tests |
| HQ2 | 2D operational hardening | Exact same state semantics, sequence cursor, gap/stale/unknown states, route/auth tests |
| HQ3 | 3D technical spike | Three.js locally bundled, two representative rooms, static fixture mode clearly marked, no runtime dependency on cloud |
| HQ4 | 3D campus | Three zones, floors, rooms, camera, minimap, cutaway and 2D parity |
| HQ5 | Agent/desk interactions | Inspector, verified movement, timeline replay, room-specific drawers |
| HQ6 | Live operations feed | Authenticated incremental updates, reconnect/replay, revocation and event-gap handling |
| HQ7 | Merit and Academy integration | Verified skill/achievement records, independent assessment and appeal |
| HQ8 | Digital twin and business intelligence | Source-backed operational KPIs, resources, scenarios and explicit simulation boundaries |
| HQ9 | Quality, accessibility and performance | Browser tests, security tests, accessibility audit, memory/FPS profiles, fallback and recovery |
| HQ10 | Owner acceptance | End-to-end evidence, rollback, docs, independent review; optional 3D enabled only after gates |

Office waves are an implementation sub-roadmap, not new WI transformation waves and not accepted WI CAPs.

## 10. Verification matrix

Required before the 3D view can be considered operational:
- Same ledger snapshot and cursor produce identical 2D/3D state.
- Duplicate, missing, delayed, out-of-order and replayed events are handled deterministically.
- Revoked Owner/Agent sessions lose access immediately, including reconnect.
- Agent A cannot inspect Agent B's restricted compartment.
- Profile registration and stale presence never display LIVE.
- Unknown resource/health metrics never render as zero.
- Uncertain actions never animate as successful.
- No direct tool, mission, approval, financial or external action can be triggered by clicking a scene object.
- XSS/content-injection tests cover all agent, room, artifact and event strings.
- WebGL unavailable, context lost, low memory and renderer exceptions return to 2D safely.
- Keyboard, focus, reduced-motion, contrast and screen-reader behavior pass.
- Performance and memory are measured at each quality preset.
- Asset licenses and dependency lockfile are reviewed.
- Snapshot/replay and reconnect reproduce the same visual state.

## 11. Technology adoption and license gates

- Three.js: pin exact version; retain package license and notices; scan dependency tree; keep local assets; record bundle size and security advisories.
- glTF assets: original WI assets preferred; external assets require exact license, attribution and provenance record.
- Blender: authoring tool only; generated assets remain source-controlled and optimized.
- OpenTelemetry: adopt field conventions first; do not deploy collector or hosted SaaS as a prerequisite.
- Third-party office repositories are UX/architecture references only. No copying code/assets until exact repository license, asset licenses, dependencies and security are reviewed.
- AGPL projects are not code dependencies without explicit legal decision. Unknown-license projects are not copied.

## 12. Immediate implementation order

1. Complete HQ0 from the existing 2D code and tests.
2. Harden the event projection and replay contract before movement animation.
3. Keep the existing UI as the 2D production baseline.
4. Build a minimal Three.js spike behind an opt-in feature flag; use original geometric assets and two rooms only.
5. Measure performance and memory before expanding.
6. Add floor/department/room interactions and live data only after API security and event replay tests pass.
7. Expand to full campus and RPG/merit features only when the authoritative underlying service exists.

## 13. Explicit non-goals

- No replacement of WI Python core, EventLedger, Mission Control or current 2D interface.
- No React migration solely to support 3D.
- No public cloud office, multiplayer SaaS, paid telemetry or hosted model.
- No autonomous browser access, network access, wallet, signing or external action from the renderer.
- No simulated agents presented as real employees.
- No visual polish counted as wave acceptance.
