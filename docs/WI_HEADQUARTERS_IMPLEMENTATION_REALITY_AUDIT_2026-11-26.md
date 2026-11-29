# WI Headquarters — implementation reality audit
Date: 2026-11-26  
Audit type: static source, API, UI, configuration and test-inventory review  
Source snapshot: PR #14 branch at `92ebebbc5a0a4a8bf793e68b3c3eedd0f150b3c4`  
Follow-up documentation correction: PR #14 commit `5b8907227e884697a60d864754e4d059f3043b33`  
Budget: EUR 0 new spend

## Executive finding

The existing WI Headquarters is a meaningful interactive 2D office projection, not merely a mockup, but it is not a full 3D virtual institution or an operational live multi-agent workplace.

It already has:
- Three configured divisions/floors: Whetzy, Financial and WI Core.
- Declarative room geometry and JSON Schema.
- Interactive SVG room, desk and profile inspectors.
- Event-ledger-backed mission/task/event projections.
- An explicit presence-event schema and a PresenceService producer primitive.
- Freshness classification and a limited event-backed travel animation.
- Owner-protected office-data GET routes in Mission Control.
- Tests for layout structure, presence producer validation and HTTP access boundaries.

It does not yet have:
- A Three.js/WebGL scene, GLB asset pipeline or real 3D geometry.
- A graphical drag-and-drop layout editor.
- A verified end-to-end authenticated runtime → PresenceService → ledger → office producer integration.
- A demonstrated multi-agent live workforce or 39 active agents.
- SSE/WebSocket event streaming, replay cursors or event-gap recovery for the office.
- Full room dashboards, authoritative meeting/whiteboard workflows or complete room-specific operational drawers.
- Browser/E2E/accessibility/performance verification.
- Executed tests on the exact source SHA.

## 1. Source truth and exact evidence

| Area | Exact source | Static finding |
|---|---|---|
| Office guide | `docs/WI_HEADQUARTERS_GUIDE.md` blob `1f333a81...` | Previously contained stale security/read-only claims; corrected on PR #14 |
| Office layout | `config/office_layout.json` blob `c2e36af9...` | Three declarative divisions; non-authoritative layout |
| Layout schema | `config/office_layout.schema.json` blob `e53f39cc...` | Version 1.0.0, required floors and bounded room geometry |
| Presence producer | `src/wi/presence.py` blob `77563010...` | Validates and appends explicit presence events; explicitly not an authentication mechanism |
| Mission Control | `src/wi/mission_control.py` blob `306bb2a3...` | Host restriction, Owner auth for office data, read projections, separate POST workflows |
| RuntimeHost | `src/wi/runtime_host.py` blob `0f764d55...` | Reviewed file does not attach or reference PresenceService |
| Frontend | `ui/app.js` blob `9f68859a...` | SVG renderer, inspectors, status/freshness logic and event-based transition animation |
| Layout tests | `tests/test_office_layout.py` blob `f0e9395a...` | Structural configuration assertions |
| Presence tests | `tests/test_presence.py` blob `c3e3f4c9...` | Producer validation and ledger append assertions |
| HTTP tests | `tests/test_mission_control.py` blob `21344f27...` | Owner-protected route assertions and office projection checks |

The source references above are from the pinned PR #14 tree. They are static evidence, not execution evidence.

## 2. Important documentation correction

The old guide claimed:
- the prototype had no Owner authentication;
- the API was deliberately read-only;
- all POST requests returned 405.

Those statements were inaccurate for the wider Mission Control application.

The reviewed implementation shows:
- `/api/office-layout`, `/api/presence`, `/api/agents`, `/api/tasks`, `/api/missions`, `/api/events` and per-agent event history are Owner-only GET routes.
- Mission Control includes other Owner/Agent POST workflows. The office map itself remains observational, but the wider application is not globally read-only.
- Host and same-origin Origin validation are not authentication. Each action endpoint still needs its own verified principal, scope and approval checks.
- The service must remain loopback-only.

The guide was corrected in PR #14 commit `5b8907227e884697a60d864754e4d059f3043b33`. This was a documentation-only correction; no API or runtime behavior was changed.

## 3. Presence truth and integration gap

`PresenceService.record` validates non-empty agent/runtime/session references, rejects unknown/unassigned runtime versions, checks status and configured room IDs, then appends `agent.location.changed` to EventLedger.

Its own module documentation states that the caller must authenticate the runtime session first; the service is not an authentication mechanism.

Mission Control's `GET /api/presence`:
- reads the latest 10,000 ledger events;
- accepts only known event types and statuses;
- requires actor ID to equal aggregate ID;
- rejects unknown/unassigned actor versions;
- requires schema version 1.0.0 and a non-empty session reference;
- checks the floor/room against the current layout;
- returns the latest accepted event per agent.

The frontend applies a 90-second default freshness window and distinguishes fresh presence, stale last-confirmed presence, assigned runtime with no presence, and registered profile not running.

**Unclosed integration question:** the reviewed RuntimeHost source contains no PresenceService reference, and no call site was found in the reviewed RuntimeHost/PresenceService pair. The current evidence therefore supports a standalone event producer and a consumer projection, but does not prove that the production runtime actually emits authenticated presence events. This must be traced across all runtime entrypoints before enabling the office's live movement claims.

The session reference is only an opaque audit reference; it is not a bearer token. A non-empty string is not itself proof that the producer authenticated the runtime.

## 4. UI reality

- The floor map is SVG generated by `ui/app.js`.
- The perspective toggle uses a CSS perspective/rotate/scale transform; it is not a 3D engine.
- Room, workstation and agent markers are keyboard-focusable and open inspectors.
- Profile markers may be placed at assigned desks even without runtime presence; the UI labels this as registered/not running or assigned runtime/no presence.
- A travel marker animates only when two distinct presence events show a changed room on the same displayed floor.
- Profile metadata includes career, interests, mentorship, clearance labels and avatar briefs. A clearance label is explicitly not a permission; avatar briefs are not rendered assets.
- The UI includes a wider Owner console and direct-conversation selection surface. Those are not evidence of office command execution or a spatially-authoritative chat system.
- The guide describes a ten-second refresh cycle; the reviewed frontend loads multiple API projections together. There is no verified streaming/replay cursor contract in the reviewed office implementation.

## 5. Current tests versus missing tests

### Authored tests visible in the tree
- Layout version/floor/room geometry checks.
- Presence event producer validation and EventLedger append.
- Mission Control route authorization for office data.
- Office layout GET and presence projection checks.

### Missing acceptance evidence
1. Authenticated runtime-session integration test invoking PresenceService from the actual runtime lifecycle.
2. Spoofed actor/session reference, expired session and revoked principal negative tests.
3. Duplicate, delayed, out-of-order, replayed and missing presence event behavior.
4. Event cursor/replay/gap recovery and restart consistency.
5. Agent/department/compartment isolation across all office projections.
6. Browser interaction, XSS, CSP, keyboard, screen-reader, reduced-motion and mobile layout tests.
7. Deterministic parity between a ledger snapshot and its rendered state.
8. WebGL fallback, renderer context loss, frame-time and memory measurements for future 3D.
9. Independent review of the route policy and all UI-derived data boundaries.

None of these tests were executed in this audit. The repository-wide verification baseline remains BLOCKED as recorded in the verification report.

## 6. Office implementation plan refined by source reality

| HQ stage | Concrete work | Exit condition |
|---|---|---|
| HQ0 — reality lock | Corrected guide, source/API inventory, config and route/test map | Documentation and source agree |
| HQ1 — presence producer integration | Trace runtime entrypoints; inject authenticated principal; append presence events only after verified lifecycle transitions | End-to-end auth, revoke, replay and stale tests |
| HQ2 — projection hardening | Central read-only projection service, explicit schema version, sequence cursor, gap detection, compartment filtering | Deterministic replay and route security tests |
| HQ3 — 2D operational hardening | Error, stale, unknown, offline and no-presence states; keyboard/accessibility parity | Browser and accessibility suite |
| HQ4 — 3D spike | Optional locally bundled Three.js; two rooms; static fixture mode visibly distinguished | No core dependency; WebGL fallback and measured target-PC performance |
| HQ5 — 3D campus | Floors, rooms, cutaway, camera, inspector parity | 2D/3D same-state conformance |
| HQ6 — live event transport | Only if polling is insufficient; authenticated SSE first, WebSocket deferred | Reconnect/replay/revocation tests |
| HQ7 — room/workforce surfaces | Mission, Academy, library, boardroom, audit and treasury projections | Every metric/source is traceable and authorized |
| HQ8 — digital twin | Resource/quality/capacity models and scenario simulation | Simulation clearly separated from actual events |
| HQ9 — RPG and merit | Verified skills, missions, mentoring and non-financial rewards | Independent assessor and appeals; no permissions from rank |
| HQ10 — acceptance | Security, performance, accessibility, backup/recovery and independent review | FGT acceptance; no visual-only closure |

## 7. Immediate technical decisions

- Preserve the existing SVG/2D interface as a first-class mode.
- Do not introduce React or React Three Fiber solely for the 3D renderer.
- Use Three.js as an optional presentation layer only after HQ1/HQ2.
- Keep layout configuration non-authoritative; layout never grants access or establishes presence.
- Do not animate an agent as active from profile metadata or an assigned runtime version.
- Keep the office projection incapable of dispatching missions, calling tools, changing policy, approving decisions or moving funds.
- Do not expose the office to LAN/public network until a separate security architecture and Owner decision exist.

## 8. Scope and status

- Documentation correction committed only to PR #14 branch.
- This audit report is on PR #23 audit branch.
- No main changes, merge, rebase, retarget, deployment or external activation.
- No 3D library installed, no new provider or service activated.
- No tests executed or PASS claims.
- Headquarters remains **2D interactive projection — partially implemented, not accepted as production virtual office**.
