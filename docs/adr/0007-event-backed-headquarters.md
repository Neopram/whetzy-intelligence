# ADR 0007: Event-backed, configurable WI Headquarters

Status: Accepted for incremental implementation.

## Context
WI needs a premium, conventional virtual office that makes the organization inspectable without fabricating activity. The office must remain usable on a resource-constrained local machine and survive future model/runtime changes.

## Decision
- Keep WI Core and the append-only event ledger authoritative.
- Treat the office as a read-only projection of versioned organization, mission and event records.
- Store floor/room geometry in versioned declarative configuration (config/office_layout.json) with a JSON Schema contract.
- Provide separate Whetzy, Financial and WI Core floor views.
- Make room, workstation and registered-agent markers selectable; expose only sanitized event metadata in the dedicated agent-history endpoint.
- Do not animate walking, meetings or task progress until authenticated runtime events explicitly establish those states.
- Preserve a conventional floor-plan view and operations list as the low-resource/accessibility fallback.
- Keep office editing, live agent presence, real-time movement and mutation controls behind later independently tested phases.

## Consequences
The first office prototype is lightweight and does not require a 3D engine or paid service. The layout is easy to revise as data, while a future Owner Configuration Center can provide validated editing and rollback. It is not yet a realistic 3D simulation and does not claim agents are running.
