# WI Agent, Headquarters and Institutional Documentation Audit — Batch 06

**Date:** 2026-11-26  
**Code baseline:** `feature/master-continuation-execution-program`, SHA `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Method:** read-only comparison of agent, communications, headquarters, scheduler and institutional governance documents against source and tests.

## 1. Documents broadly aligned with implementation boundaries

- `AGENT_DIRECTORY.md`: correctly calls profiles proposed role seeds, not live agents or authority.
- `AGENT_SOCIETY_GOVERNANCE.md`: correctly labels the society as design-only and no agents running.
- `AGENT_CAPABILITY_ECOSYSTEM.md`: correctly states skills never grant permissions and external connectors require Owner approval.
- `AGENT_LIFETIME_CAREER_AND_CV.md`: correctly separates identity, model/runtime generation, skills, clearance and authority.
- `AGENT_MAILBOX.md`: correctly describes a local runtime-host component that remains dormant and requires enabled principals, providers, encryption and explicit worker invocation.
- `AGENT_RUNTIME_EXECUTION_KERNEL.md`: correctly states no shell/network/repository-write tools are registered by default and no eligible model means no execution.
- `WI_COMMUNICATION_AND_SYNCHRONIZATION.md`: correctly avoids exactly-once distributed execution claims and requires idempotency, compartment checks and append-only evidence.
- `WI_EXTERNAL_INTELLIGENCE_AND_SOURCE_PERSPECTIVES.md`: correctly treats external content as untrusted and requires provenance/rights review.
- `HISTORICAL_MEMORY_AND_MODEL_CONTINUITY.md`: correctly states hash chains do not prevent privileged rewriting and requires encrypted backups and restore tests.
- `WI_CONGRESS_AND_INSTITUTIONAL_PULSE.md`: a governance design, not proof of active councils or binding elections.

These documents should be retained as contracts/specifications, but their stated acceptance criteria still need code/test mapping.

## 2. DOC-17 — Headquarters guide is materially stale against the current HTTP handler

**Evidence**
- `docs/WI_HEADQUARTERS_GUIDE.md` calls Headquarters a local read-only interface, says it has no Owner authentication, says the API is deliberately read-only and states all POST requests return 405.
- Current `src/wi/mission_control.py::do_POST` implements multiple POST endpoints, including authenticated agent AQIL risk reviews, FGT-only risk decisions and paper-portfolio create/snapshot/simulate operations. The handler also contains other owner-authenticated local write routes.
- `tests/test_mission_control.py` has 72 declared methods covering authenticated Owner message queueing, academy enrollment/progress, owner memory, token readiness, paper portfolio, Whetzy stewardship, etc., and includes `test_mutations_remain_disabled` to distinguish prohibited external/production mutations from local governed records.
- Mission Control enforces loopback Host validation and same-origin checks in `do_POST`; route-level Owner/Agent bearer authentication is applied for the relevant endpoints.

**Reality:** the original guide describes an older GET-only prototype. The current surface is a loopback-local, authenticated, governed control interface with local state-changing endpoints; external, production and Whetzy mutation paths remain disabled. Calling it simply “read-only” is inaccurate.

**Closure:** rewrite the guide's status/API contract from the actual route inventory. Classify every endpoint as public-local read, Owner-authenticated local write, Agent-authenticated local write, disabled external action or absent. Document payload schemas, session role, rate/body limits, data class, persistence and audit event. Explicitly preserve the ban on LAN/reverse-proxy exposure until a separate security review.

## 3. DOC-18 — Scheduler test count is stale

`docs/WI_RUNTIME_SCHEDULER.md` says twelve scheduler tests are authored. The pinned source test file `tests/test_scheduler.py` currently contains 26 declared methods. The document also predates some runtime integration changes and must be refreshed from the exact source SHA.

**Closure:** replace hand-maintained counts with a generated inventory and state exact test filename, source SHA and execution state. The 26 declarations remain NOT EXECUTED in this audit.

## 4. DOC-19 — Institutional governance integration blueprint contains stale repository topology

`docs/WI_INSTITUTIONAL_GOVERNANCE_INTEGRATION.md` records:
- main baseline SHA `3390553a993cfed5b0e81482a9c477b0021bdc23`;
- PR #14 head `434bc134c315e1d11dd638745ce7dc551bacb301);
- older PR ancestry and status statements.

Current observed references for this audit are main `bb51d49097b9f0c00734f32b4b05570a9b5349ec`, PR #14 branch `04554478208b1ef76ea1ebb338fae092082c4ae6`, and PR #20 candidate `7977412a1ddf4e96fea48ff9f205f5a9598a6889`.

**Reality:** the blueprint is useful historical analysis, but its branch topology and baseline metadata are stale. Its governance findings must be rechecked against the current `institutional_governance.py`, `governance.py`, Mission Control and acceptance contracts rather than copied as current state.

**Closure:** preserve the old audit as a dated snapshot; create a current governance integration matrix with exact source SHA, active branch, module, API, test, missing behavior and cross-wave CAP mapping. Reconcile all five configured bodies in `chamber_governance.json` against the actual engine and authenticated seat registry.

## 5. DOC-20 — Virtual Headquarters design status must distinguish 2D implementation from 3D aspiration

`docs/WI_VIRTUAL_HEADQUARTERS_DESIGN.md` labels the office as a design proposal with no office runtime. `docs/WI_HEADQUARTERS_GUIDE.md` documents an interactive 2D floorplan, inspectors, perspective treatment and event-backed travel animation. The 2D office UI exists; that does not prove a full 3D scene, animated live agent simulation or operational runtime.

**Closure:** state three separate layers:
1. implemented 2D UI and static/record-backed projections;
2. runtime-authenticated presence and actual agent work, only where proven;
3. proposed full 3D/interactive campus, not yet accepted.
Never present configured avatars, desk locations or role seeds as live agent activity.

## 6. DOC-21 — Institutional intelligence services correctly disclose authored/not-executed tests

`docs/WI_INSTITUTIONAL_INTELLIGENCE_SERVICES.md` describes implemented foundations (graph, decision intelligence, opportunity radar, digital twin, succession and JARVIS primitives) and explicitly says tests are authored, not passing until CI assigns a runner. This aligns with the audit. Remaining semantic audit must still verify each service's call sites, authentication, durable storage, UI integration and failure behavior.

## 7. Additional exact mismatches to correct

| ID | Evidence | Required action |
|---|---|---|
| DOC-17 | Headquarters guide says no Owner auth/all POST 405; current handler has authenticated POST routes | Regenerate guide from actual route map |
| DOC-18 | Scheduler document says 12 tests; test file has 26 | Replace static count and update verification state |
| DOC-19 | Governance blueprint uses stale main/PR #14 SHAs and branch graph | Preserve historical snapshot; add current branch/SHA audit |
| DOC-20 | Virtual HQ design says no office runtime while 2D UI is implemented | Separate 2D UI, authenticated presence/runtime, 3D target |

## 8. Next document audit domains

Continue with:
- commercial, product studio, marketplace, customer success and release lifecycle;
- accounting, treasury, tax, recovery and revenue assurance;
- AQIL, quantitative research, market data and token readiness;
- Whetzy ownership, autonomy, stewardship, API boundary and content alignment;
- remaining organizational, expansion, resource, legal, licensing and operational runbooks.

No source or configuration changes are included in this batch. No tests were executed.
