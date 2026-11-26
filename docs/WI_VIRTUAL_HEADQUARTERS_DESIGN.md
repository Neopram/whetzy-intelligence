# WI Virtual Headquarters — Premium Interactive Office Design
Status: design proposal for implementation in WI. No office runtime is claimed to exist yet.

## 1. Product vision
WI Virtual Headquarters is the spatial interface for a real multi-department organization. It is not a decorative game and not a replacement for Mission Control. It is a live, inspectable 3D/2D view over WI's authoritative agents, missions, events, approvals, career records and evidence.

Two principal business towers:
- Whetzy Headquarters: product, engineering, learning science, research, QA/security, content, cinematic studio, marketing/growth, customer operations and business administration.
- Financial Headquarters: market research, crypto, FX, equities/ETFs, commodities, quant research, strategy lab, portfolio/risk, paper trading and (only after separate authorization) execution operations.

WI Core is shared infrastructure and the Director's office, not a third business competing with its divisions.

## 2. Visual direction
Premium cinematic architectural visualization:
- Deep navy/graphite, restrained electric-blue accents, warm indirect lighting, smoked glass, dark timber, brushed metal, stone and soft reflections.
- High-end architectural visualization, not cartoon pixel art. Stylized professional avatars with restrained movement and distinct silhouettes; no realistic human identity claims.
- Two modes share one semantic world model:
  - Headquarters 3D: isometric/third-person architectural diorama, walkable floors, camera orbit, zoom, cutaway walls, elevator transitions and department portals.
  - Operations 2D: low-resource top-down floor plan with identical agents, rooms, states and interactions.
- Accessibility: reduced motion, static mode, color-blind-safe status shapes, keyboard navigation, captions, scalable UI, optional sound off.
- No flashy gradients, particles or motion as substitute for information.

## 3. Navigation and spatial map
Global shell:
- Top rail: WI identity, division, global health, runtime/model, resource use, notifications and owner emergency stop.
- Left rail: Headquarters, Whetzy, Financial, WI Core, Agent Society, Opportunity Lab, Reports, System Health, Owner Desk.
- Main canvas: interactive building/floor.
- Right inspector: selected agent/desk/room/mission.
- Bottom event rail: live events, filters, pause/replay, time cursor and evidence links.

Building:
- Central atrium and reception.
- Executive floor: Owner's Office, WI Director, Global Council, Treasury/Capital Allocation, Independent Audit and Risk Committee.
- Whetzy tower with departmental floors and rooms.
- Financial tower with research floors and a physically/logically separate risk-controlled trading floor.
- Shared access-controlled facilities: library/knowledge archive, Academy, training gym, simulation theatre, incident room, boardroom and secure connector vault.
- Separate recreation and Opportunity Lab zone with internet access only through its own policy-controlled gateway.

## 4. Department rooms and desks
Every department has an entrance/live summary board, department head office, role desks, collaboration table, research wall, delivery wall, archive, decisions and metrics (quality, reliability, cycle time, evidence coverage, rework, resource cost and risk).

Whetzy floors:
1. Product & Executive: Bugs Bunny (internal callsign), Lola Bunny, product strategy, UX and product analytics.
2. Engineering: Road Runner, architecture, frontend/backend, data, DevEx and reliability.
3. Learning Science: curriculum, adaptive engine, assessment and research.
4. QA, Security & Independent Review: Wile E. Coyote, Daffy Duck, Marvin the Martian and independent evaluators.
5. Growth & Distribution: Sylvester, acquisition, SEO, partnerships, lifecycle and community.
6. Creative Studio: writing, story development, storyboard, cinematic planning, video, voice, sound and localization.
7. Customer & Business Operations: support, finance operations, documentation and business continuity.

Financial floors:
1. Market Intelligence: crypto, FX, equities/ETFs, commodities and macro.
2. Quant Research: data quality, statistics, strategy design, validation and backtesting.
3. Portfolio & Risk: exposure, scenario analysis, limits and independent risk.
4. Trading Operations: paper trading first; demo connectors later; live operations disabled by default.
Financial agents keep separate identities, profiles, accounts, data stores and permissions from Whetzy.

## 5. Agent avatars and interaction
A click/tap opens an Agent Inspector, not an uncontrolled command surface:
- Overview: identity, department, role, current state, assignment and runtime.
- Live Activity: current tool/action category, event timestamp, safe summary and correlation ID.
- Work History: completed/failed missions, artifacts, PRs, tests, reports and review outcomes.
- Institutional CV: career timeline, promotions, positions, runtime generations and verified achievements.
- Skill Passport: skills, level, benchmark, rubric, sample size, confidence, evidence and revalidation date.
- Collaboration: handoffs, mentorship, co-authorship, peer reviews and meeting records.
- Performance: calibrated quality, reliability, efficiency, error rate, rework, uncertainty and resource cost.
- Model & Runtime: provider/model/version, adapter version, context budget and migration status; never expose secrets or private chain-of-thought.
- Audit: policy decisions, clearance compartment, approved capability scopes, expiry and revocations. Never expose credentials.

Observation-only mode is the default. The owner can inspect what an agent is doing and has done. Chat or mission assignment is a separate explicit action; clicking an avatar never executes anything.

## 6. Truthful animation and state model
The renderer consumes a versioned OfficeEvent contract derived from WI's event ledger. Event families include:
- agent presence changed
- mission assigned/started/paused/blocked/completed/failed
- tool started/completed/failed
- handoff sent/received
- meeting started/ended
- approval requested/granted/denied
- artifact created/review requested/review completed
- achievement recorded/skill verified
- runtime migrated/agent offline/reconnected

Rules:
- Agent walks to research library only when a real research mission starts; to server room only for an actual infrastructure/tool event; to meeting only when a meeting event exists.
- Desk screens show sanitized tool/action metadata, not prompt secrets or sensitive output.
- Never pretend to expose hidden reasoning. Show model processing only if runtime reports it; otherwise use a neutral active state.
- Idle agents can have subtle idle animations, clearly labelled ambient. Coffee break animation is not proof of cognition or work.
- No random task generation, fake collaboration, fake meetings or invented celebrations.
- Reconnect/replay from event sequence IDs; recover missed events from ledger.

## 7. Interactive spaces
- Desk: agent inspector, assignment, output artifacts, tool timeline and performance.
- Monitor: safe live preview, diff, terminal summary or source panel.
- Whiteboard: mission graph, dependencies, hypotheses and review state.
- Meeting table: attendees, agenda, summary, decisions, dissent and actions.
- Library: sources, evidence graph, documents and knowledge versions.
- Academy: skill paths, practical exercises, mentoring and assessments.
- Simulator: Whetzy scenarios, market stress tests, incident drills and business digital twin.
- Treasury: cash ledger, obligations, reserves, forecast and approved allocation proposals; no payment control by default.
- Risk room: exposure, drawdown limits, unresolved alerts and kill-switch state.
- Opportunity Lab: candidate revenue ideas, eligibility, terms, expected effort, uncertainty, costs and evidence.
- Owner's office: decision queue, capital approvals, high-risk authorizations and global reports.

## 8. Rewards: WI Merit System
A transparent, non-manipulative achievement system rewards demonstrated institutional value, not activity volume, token consumption, simulated emotions or hours online.

Reward dimensions:
- Verified quality/correctness.
- Reproducibility and evidence quality.
- Reliability, low regression rate and safe operation.
- Independent error detection and responsible escalation.
- Collaboration, mentoring and knowledge transfer.
- Resource efficiency and measurable business impact.
- Calibration: probability estimates versus observed outcomes.
- Durability: work remains useful after model/runtime migrations.

Mechanics:
- Merit points: non-financial, non-transferable recognition.
- Skill badges only after benchmark and independent assessment.
- Team awards for shared outcomes; credit by verified contribution.
- Research grants are simulated priority allocations, not money, and remain within owner-approved resource budgets.
- Promotions require evidence and council process; awards do not grant clearance or tool permissions.
- Monthly/quarterly competitions; permanent CV history.
- Anti-gaming: held-out tests, random audits, adversarial review, duplicate detection, recency decay for stale skills and penalties for fabricated evidence.
- Appeals allowed; dissent preserved.
- No leaderboard based on raw tasks, messages, hours, tokens or tool calls.

## 9. Free Revenue Opportunity Lab / Recreation Zone
A separate supervised internet-research environment for agents during idle capacity. It is not an unrestricted crypto-income engine.

Permitted discovery:
- Public bug-bounty programs with explicit scope and authorization.
- Public grants, hackathons, open-source bounties and paid issue programs.
- Legitimate airdrop/reward programs after terms, jurisdiction, sybil and wallet rules are checked.
- Open-source sponsorship, content contests, research competitions and benchmark challenges.
- Free-to-enter creator/affiliate opportunities only when platform terms allow.
- Public crypto/market research without placing trades or moving funds.

Pipeline:
1. Discover public opportunity.
2. Capture source URL/date, organizer identity, official rules, eligibility, geography, scope, deadline and proof requirements.
3. Verify legitimacy and terms; classify scams, deposits, fees, paid upgrades, KYC, prohibited jurisdictions and sybil restrictions.
4. Estimate expected value net of fees, time, taxes and failure probability; disclose uncertainty.
5. Create proposal with reproducible plan and risk class.
6. Owner approves participation if it involves accounts, identity, submissions, outreach, funds, code outside sandbox or legal commitments.
7. Work in isolated sandbox; follow responsible disclosure and program scope.
8. Submit only after explicit approval where an external commitment is created.
9. Record receipts and outcomes in institutional ledger.
10. Treasury reconciles proceeds; wallets remain owner-controlled.

Prohibited:
- Agent wallet/seed generation, key custody, signing, transfers or withdrawals.
- Sybil accounts, fake identities, referral abuse, wash trading, spam, fake engagement, scraping against terms, unauthorized vulnerability testing, malware or evasion of platform restrictions.
- Any opportunity requiring deposit, purchase, subscription, gas fee or paid API under zero-budget mode.
- Claiming expected/simulated rewards as earned revenue.

The recreation area may host opt-in tournaments, puzzles, internal knowledge games and collaborative learning. It must never silently launch paid or external work.

## 10. Model/provider evolution
- WI Director gets the strongest eligible zero-cost model under current hardware and verified provider terms, but model is not hardcoded in UI.
- Model Gateway keeps a capability registry: context, tools, vision, structured output, latency, memory use, terms, rate limits and data policy.
- Model routing is benchmarked, not a prestige title.
- Agent identity persists independently of provider. Each task stores provider/model/version, prompt-template version, skill profile version, tool versions, event sequence and output/evidence hashes.
- Before migration: snapshot state, export compact CV/skill transcript, run golden tasks and adversarial suite, compare quality/cost/latency/safety, record regressions and support rollback.
- New models inherit history as attributed evidence, not as their own achievements.
- Office remains functional across model changes because event contract and agent IDs remain stable.

## 11. Architecture
- Frontend: React + TypeScript; Three.js/React Three Fiber for 3D; PixiJS/canvas fallback for 2D.
- Backend: existing WI Python core and SQLite append-only event ledger.
- Live transport: authenticated loopback WebSocket/SSE, sequence numbers and reconnect cursors.
- Event projector converts domain events into office states and spatial transitions. It has no authority to start tools or missions.
- Layout registry: versioned JSON for buildings, floors, rooms, desks, lighting, accessibility and camera bookmarks.
- Assets: original WI assets or explicitly licensed assets; no trademark logos or unlicensed character art.
- Performance: target 30–60 FPS on capable desktop, dynamic resolution/LOD, capped effects, pause when hidden, 2D fallback for weak hardware.
- Data minimization: no secrets, PII or full terminal output in public room surfaces; access-controlled artifact views.

## 12. Delivery plan
H0 — Design system and interaction prototype: static building, two departments, original avatar placeholders, floor navigation and inspector with fixtures clearly marked DEMO.
H1 — Event contract and 2D map: connect to real ledger events, replay and verify fidelity.
H2 — 3D headquarters: same scene-state model, camera, floors, rooms, desks and agents.
H3 — Agent inspectors/desks: CV, activity, skills, artifacts, metrics and audit.
H4 — Department dashboards, boardrooms, Academy, library, treasury and risk rooms.
H5 — Merit and achievement engine, independent evaluation and anti-gaming.
H6 — Opportunity Lab read-only discovery with provenance and owner-gated submissions.
H7 — Model migration continuity and performance optimization.
H8 — Acceptance, accessibility, security review and release.

Acceptance gates:
- No fake agent activity in live mode.
- Every visible status links to a real event or is clearly marked ambient.
- Agent click never triggers a tool action.
- 3D and 2D show identical underlying state.
- Room access respects department/compartment policies.
- Zero paid external services in zero-budget mode.
- No agent wallet keys or autonomous money movement.
- Event replay reproduces the same office state.
- Model migration does not change agent identity or erase history.
- UI performance/memory measured on target PC before 3D is default.

## 13. Non-goals
Not a game pretending to be a company; not a claim of consciousness or human emotion; not a surface exposing secrets/private prompts/learner data; not live trading; not a guaranteed crypto faucet; not a direct clone of third-party office repositories.
