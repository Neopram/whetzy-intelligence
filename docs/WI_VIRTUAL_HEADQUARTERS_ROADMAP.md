# WI Virtual Headquarters — implementation roadmap

Status: active implementation plan · 2026-11-24
Scope: UI and governed read models. This document does not declare any runtime agent active.

## Product objective

A navigable institutional campus that makes departments, offices, registered profiles, work, mentoring, research, governance and institutional memory inspectable. Visual activity must be a projection of persisted evidence, never generated theater.

## Architecture principles

1. **Evidence-backed presence.** A profile is not a process. Only authenticated, fresh presence events may mark an agent as present or moving.
2. **Identity is not authority.** Titles, rank, skill scores, clearance labels and mentor relationships never grant permissions.
3. **Read-only by default.** Campus controls inspect records. They do not execute tasks, modify business systems, publish content, move money or change Whetzy.
4. **Model independence.** Profiles, skills, evidence, policies, task histories and knowledge artifacts are versioned independently from model providers.
5. **Zero-cost first.** No paid rendering library, hosted database, model API, telemetry, or cloud runtime is required for the interface.
6. **Graceful degradation.** The 2D floor plan remains available when the isometric renderer is unavailable.

## Delivery phases

### Phase 0 — Isometric campus foundation (current branch)
- Isometric SVG projection, 2D fallback, floor switching, room/profile/workstation inspection.
- Camera yaw controls and zoom.
- Automated syntax and renderer regression checks.
- No new runtime or external dependencies.

Acceptance: JavaScript syntax checks pass; renderer test validates room labels, profile markers and camera projection; existing Python suite passes; visual browser review completed at desktop and mobile widths.

### Phase 1 — Walkable campus
- Camera pan, orbit and zoom with pointer, touch and keyboard.
- Connected multi-floor navigation with stairs/elevators and a minimap.
- Room entrances and meaningful room-to-room transitions.
- Accessible 2D fallback and reduced-motion behavior.
- Stable scene graph keyed by versioned room IDs, not hardcoded agent names.

Acceptance: keyboard and touch navigation; no inaccessible controls; all floor links resolve; no visual presence without a valid event.

### Phase 2 — Office interactions
- Selectable workstations, meeting rooms, department spaces and shared areas.
- Inspector views for profiles, skills, mentors, career evidence, tasks, missions, decisions and activity.
- Meeting room view shows only persisted attendance, agenda, notes and outputs.
- Profile avatars are original assets or neutral generated initials; no trademarked or protected characters.

Acceptance: every displayed metric traces to a record; stale data is visibly stale; empty states are explicit.

### Phase 3 — Agent society and continuous development
- Versioned skills and specializations with evidence rubrics.
- Mentorship relationships, learning plans and cross-department rotations.
- Competitions reward verified outcomes, reproducibility, collaboration, review quality, corrections and efficiency—not activity volume.
- Peer challenges and independent auditors can contest claims.
- Leadership succession is a proposal/evaluation process; owner-reserved authority remains outside agent control.

Acceptance: no self-awarded mastery; independent evidence review; conflicts of interest recorded; authority never inferred from performance.

### Phase 4 — Research and knowledge operations
- Allowlisted live research and HTTPS PDF ingestion with size, MIME, redirect, DNS/IP and hash checks.
- Every source is untrusted input; extracted text is quarantined from instructions and secrets.
- Provenance, source date, version, extraction method, claims, citations and confidence are stored.
- Research outputs are reviewable dossiers, not autonomous external actions.

Acceptance: source provenance is reproducible; prompt-injection tests; no arbitrary URL fetch or private-network access.

### Phase 5 — Whetzy integration (separate project boundary)
- Dedicated WI service identity; no reuse of owner browser session, JWT, cookies or 2FA state.
- Read-only scopes first, explicit endpoint allowlist, tenant/data minimization and rate limits.
- Draft proposals for any write action; owner approval bound to exact action, target, reason, expiry and quota.
- Separate immutable-ish event trail with actor, approver, policy decision, before/after hashes and correlation ID.
- Emergency revocation and credential rotation.

Acceptance: authorization tests for allow/deny, scope, expiry, replay, quota and revocation; staging E2E; no production writes in initial rollout.

### Phase 6 — Production readiness
- Threat model, privacy review, accessibility review, browser matrix, load and failure testing.
- CI green with evidence; dependency and secret scans; backup/restore drills.
- Operational runbooks, incident response, retention and deletion policies.
- Deploy only a public, synthetic preview or an explicitly approved production environment.

## Current exclusions

No live financial trading, payments, wallet custody, key signing, public posting, external messaging, account creation, production administration or unsupervised Whetzy writes. Financial research may produce reproducible analyses and paper-trading signals only.
