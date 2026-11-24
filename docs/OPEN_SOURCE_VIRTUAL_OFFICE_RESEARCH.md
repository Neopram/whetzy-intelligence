# Open-Source Research: WI Virtual Headquarters
Research snapshot: 2026-11-24. This is a design review, not a security audit or production-readiness certification.

## Decision
Build a WI-owned visualization layer. Do not embed a third-party office as the product core. WI's append-only event ledger, identity, policy engine and mission records remain authoritative; the office is a projection of those records.

## Visual-office references

| Project | Repository | Useful ideas | Constraints / decision |
|---|---|---|---|
| Hermes3D | https://github.com/dhikoh/Hermes-Virtual-Office3D | 3D shared office, 2D low-resource alternative, layout builder, runtime adapter seam, standups and QA/PR panels | MIT declared in package and LICENSE. Very new/small; inspect security, runtime protocol and assets before borrowing. Best reference for 3D + 2D mode and provider-neutral adapter. |
| Pixel Office | https://github.com/gonzalonicolasr/pixel-office | Three.js 2.5D, procedural movement, desk monitors, event-driven animation, click inspection, permission prompts, multi-provider adapters | MIT. Small early project. Strong implementation reference for translating events into visible actions. Do not copy its pixel-art identity. |
| Agent Office | https://github.com/whoamnesia/agent-office | Isometric glass-tower floors, department mapping, worker states, event replay, task wall, minimap, day/night, reduced motion | MIT. Strong reference for building/floor/department mental model and replay. Ambient NPC effects are decorative; WI must separate operational state from decoration. |
| My Virtual Office | https://github.com/eliautobot/my-virtual-office | 2D/3D toggle, live tool indicators, moods derived from run state, celebrations, break games, customizable furniture and layouts | AGPL-3.0. Do not copy code into WI without an explicit copyleft decision and legal review. UX reference only. |
| Tiny Office | https://github.com/iNATS/tiny-office | Three.js office, FastAPI, multi-provider concept, routing, simple persistence | License not verified in this review; no code reuse until license is confirmed. |
| AI Town | https://github.com/a16z-infra/ai-town | Persistent world simulation, shared state, simulation engine and character memory | MIT. A social-world simulation, not an enterprise observability system. Borrow selected simulation patterns only. |

## Operational references

| Project | Repository | Useful ideas | Decision |
|---|---|---|---|
| Langfuse | https://github.com/langfuse/langfuse | OpenTelemetry-oriented traces, agent observability, evaluations, prompt/skill management | Strong reference for trace schemas and evaluation. Verify exact license and deployment footprint before adoption. |
| Arize Phoenix | https://github.com/Arize-ai/phoenix | Tracing, datasets, evaluation, experiments and diagnosis | Reference for quality evidence; avoid adding another heavyweight observability stack initially. Verify license/dependencies. |
| OpenHands | https://github.com/OpenHands/OpenHands | Agent workspaces, tools, sessions and human oversight | MIT repository metadata. Useful for isolated workspaces, not as office renderer. |
| Microsoft AutoGen | https://github.com/microsoft/autogen | Multi-agent runtime and team patterns | Repository metadata declares CC-BY-4.0; not a default code dependency. |

## Conclusions
1. Best office UX is not the most animated; it is the one whose animation is driven by real agent events.
2. A visual office needs a provider-neutral adapter and stable event contract; it must not depend on one model/framework.
3. 3D can be premium mode; 2D and reduced-motion modes are essential for low-memory machines and accessibility.
4. Event replay, task wall, minimap, agent inspector and persistent timeline matter more than decorative simulation.
5. Third-party projects have mixed maturity and licenses. Do not copy assets/code until exact licenses, dependencies and security are reviewed.

## Preferred WI stack hypothesis
- React + TypeScript application shell.
- Three.js via React Three Fiber for 3D; instancing/LOD and strict frame budgets.
- PixiJS or lightweight Canvas for 2D fallback, sharing the same scene-state contract.
- Authenticated local WebSocket/SSE fed by WI event bus; reconnect with sequence cursor.
- Existing SQLite event ledger and compact materialized views; no second source of truth.
- Event-driven animation state machine; interpolate only between confirmed events.
- OpenTelemetry-compatible trace IDs and event IDs; initially minimal local storage.

## Research limits
Popularity is not a security audit. GitHub metadata can change. Missing/NOASSERTION licenses require inspection of LICENSE files. This review does not run candidates or audit dependencies.
