# WI Headquarters — owner and developer guide

## Current prototype boundary
WI Headquarters is the observational spatial interface served by wi-mission-control. Its office map, room/desk/agent inspectors and office projections are read-only: they do not start agent runtimes, dispatch tasks, create meetings, change permissions, or perform external actions. The broader Mission Control application also contains separate Owner-authenticated operational consoles and mutation endpoints; do not describe the entire Mission Control application as read-only.

## Start
From the repository root, after installing the package in editable mode:

```powershell
python -m pip install -e .
wi init
wi-mission-control
```

Open http://127.0.0.1:8765. Keep the service bound to loopback. Do not expose this prototype to a LAN, reverse proxy or public network. Owner-protected Mission Control APIs, including /api/office-layout, /api/presence, /api/agents, /api/missions, /api/tasks and /api/events, require a verified Owner principal. Static UI assets and /api/health have separate public-local behavior; do not infer that Host/origin checks authenticate a caller.

## Interface
- Choose Whetzy HQ, Financial HQ or WI Core from the division switcher.
- Select a room to inspect its department area and associated registered profiles.
- Select a workstation or agent marker to inspect identity, role, runtime version and matching event evidence.
- Open the agent record to request up to 100 matching ledger events.
- Use the mission board and activity timeline for organization-wide recorded state.
- Refresh is automatic every ten seconds and can also be requested manually.

## Layout customization (configuration-level)
Edit config/office_layout.json to change floor names, department mapping, room names, room types and coordinates. Validate it against config/office_layout.schema.json. Coordinates use a 1000 × 610 viewBox. Keep room rectangles within those bounds and use unique room IDs per floor.

This is configuration-file editing, not yet a graphical drag-and-drop builder. The Owner Configuration Center is a later phase and will add previews, validation, change history and rollback.

## Activity truthfulness
A registered profile is not a running agent. The current prototype displays static identity markers at their assigned visual workstations. It does not show walking or animate work. Actual presence and movement require a future authenticated runtime event contract, including agent ID, runtime generation, mission/correlation ID, location, timestamp and provenance. Stale connections must show last-confirmed state, never continue to imply live activity.

## API contract
- GET /api/health: read-only runtime and ledger-integrity status.
- GET /api/agents: registered profile projection.
- GET /api/missions: persisted mission projection.
- GET /api/tasks: sanitized durable task queue projection; payload and checkpoint contents are never exposed.
- GET /api/events: latest 100 ledger events.
- GET /api/agents/{agent_id}/events: up to 100 matching agent/aggregate events, without event payloads.
- GET /api/office-layout: versioned office layout configuration.
- GET /api/presence: latest explicit, valid agent location events; only configured rooms and known presence statuses are projected.
- Presence event producer: src/wi/presence.py (PresenceService.record), called only after the runtime authenticates its session. The ledger envelope binds agent identity and runtime version; the payload contract is config/agent_presence_event.schema.json.
- The default freshness window is 90 seconds and is configured in office_layout.json; stale events remain visible as last-confirmed location but are not labeled live. PresenceService validates payloads but is not an authentication mechanism.
- GET /, /app.js, /style.css: static interface assets.
- The office projection itself exposes no office-mutation endpoint. Mission Control has other POST routes for Owner/Agent workflows; each route must enforce its own verified principal, scope and approval contract. The Origin/Host checks in the POST handler are request-origin/host defenses, not authentication. The server rejects non-loopback Host headers.

## Evolution requirements
Before adding 3D movement, meetings or direct actions:
1. Define and version the event schema and runtime authentication.
2. Add event provenance and stale-state behavior.
3. Add tests for unauthorized, malformed, replayed and out-of-order events.
4. Add browser interaction/accessibility and reduced-motion tests.
5. Keep 2D and list views operational.
6. Preserve model/runtime generation in every agent action record.


## V2 departmental campus
The Whetzy floor now reserves named work areas for Product Excellence & Gamification (Pixel) and Whetzy Independent Audit. The Financial floor reserves the Chief of Global Markets suite (Vegeta) alongside market intelligence, quant, strategy/portfolio, independent risk, trading research and the research war room. The WI Core floor includes the Felix Treasury Office, WI Congress & Chambers and Regulatory & Licensing Office.

These are configured office locations and role assignments, not proof that an agent process is running or physically active. Presence is still driven only by authenticated runtime events; unassigned or stale agents remain visibly offline/last-confirmed. Agent avatar IDs are registry references until original or licensed artwork is supplied and verified.

## Interacting with the new offices
- Product Excellence opens Whetzy UI findings, visual/UX proposals, accessibility evidence and FGT decision status.
- Whetzy Audit shows independent release checks and unresolved findings.
- Financial Chief Suite opens strategy coverage, mentor graph, research dossiers and chamber decisions.
- Felix Treasury opens read-only actual/forecast reconciliation, runway and exceptions.
- Congress opens chamber dockets, votes, audit results, dissent and FGT ratification.
- Regulatory & Licensing opens source/license registers and jurisdictional review queues.

The current prototype is primarily observational and read-only. These descriptions are target workspace contracts; not every drawer or live data integration is implemented yet.


## Current visual implementation state
The UI is an interactive 2D architectural floor plan with individual workstations, an angled perspective toggle, room/desk/agent inspectors and event-backed travel animation. It loads versioned profile metadata including mentor proposals, declared interests, career seeds, office assignments and avatar status. The angled view is a visual perspective treatment, not a full 3D scene. All 39 agents are registered profiles, not running processes; their avatar entries are briefs, not rendered assets.


## Security and route-scope correction (2026-11-26)

This section supersedes earlier statements in this guide that the prototype has no Owner authentication or that all POST requests return 405. Those statements were stale relative to the current Mission Control implementation.

- The office UI is observational: selecting rooms, desks and profiles only opens inspectors. The map itself does not mutate institutional state.
- The office data routes `/api/office-layout`, `/api/presence`, `/api/agents`, `/api/missions`, `/api/tasks`, `/api/events` and per-agent event history are included in the Owner-only GET set and require a verified Owner principal.
- Static assets and `/api/health` have separate local behavior; keep the server bound to loopback.
- Mission Control as a whole contains separate POST workflows. The handler's same-origin Origin/Host validation is not authentication; each endpoint must validate the appropriate Owner or Agent session and any additional approval/scope requirements.
- PresenceService validates an event payload but is not itself an authentication mechanism. RuntimeHost attaches it to the prepared host, and POST /api/agent/presence resolves identity from a verified AGENT session and the registered runtime principal. WorkerSupervisor can project trusted worker states through HeadquartersWorkerHeartbeat. This is source-integrated; exact-SHA tests remain unexecuted.
- The existing 2D perspective toggle is a CSS transform, not a 3D engine. Presence events can animate a transition in the SVG map, but the UI is not a full 3D scene.
- The 39 configured profiles are not 39 running agents. Presence status is event-backed and freshness-limited; absent, stale or unknown telemetry must never be shown as live.

Verified against PR #14 source SHA `92ebebbc5a0a4a8bf793e68b3c3eedd0f150b3c4`, including `src/wi/mission_control.py`, `src/wi/presence.py`, `src/wi/runtime_host.py`, `ui/app.js`, `tests/test_mission_control.py`, `tests/test_presence.py` and `tests/test_office_layout.py`. This was a static source review; tests were not executed as part of this correction.


## Runtime-backed room inspector integration — 2026-11-27

The room inspector now composes the existing authenticated Mission Control projections into a department-level operational view:

- Registered profiles assigned to the room/department are shown separately from occupancy.
- Explicit room presence is counted only when a valid presence projection matches the room and passes the configured freshness window. Stale presence is counted separately.
- Persisted task rows are associated by assigned agent or matching department; mission records are associated through those task mission IDs or the room's department mapping.
- Recent ledger events for associated agents are displayed as evidence.
- The room view remains observational. It makes no fetch or mutation request of its own, does not create meetings, does not start workers, and does not infer that a profile is currently working.

Regression contract: `tests/test_headquarters_runtime_projection.py` checks the task/mission/presence bindings, the occupancy distinction and the absence of room-level execution calls.

Mission Control also includes an Owner-only runtime recovery panel. It inventories unresolved external actions and outstanding/estimated budget reservations, allows explicit evidence-reference decisions, and does not replay actions or auto-release capacity. The current evidence reference is an Owner-supplied pointer; external receipt verification is not yet automated.

Remaining Headquarters work: the visual floor plan is still 2D with a CSS perspective treatment; there is no true 3D scene, drag-and-drop editor or room-scoped command workflow. Authenticated presence production and worker heartbeat projection are now source-integrated, but remain unverified until the exact-SHA test suite runs.
