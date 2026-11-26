# WI Institute Configuration & Schema Audit — Batch 21

**Date:** 2026-11-26  
**Source baseline:** PR #14 continuation branch `feature/master-continuation-execution-program`  
**Audit branch:** `audit/wi-code-reality-and-closure-plan`  
**Scope:** P08 first-pass validation of Institute-related configuration, schema, runtime consumers and activation flags.  
**Mode:** static JSON/source inspection; no validation command or tests executed.

## 1. Executive result

The repository already contains meaningful configuration for agent profiles, declared/observed traits, skill taxonomy, Academy, mentorship, Institutional Pulse and Headquarters. Most of it is declarative and some has no standalone JSON Schema. Runtime code performs selected semantic validation, but P08 must verify every config consumer and startup path rather than assuming a schema file means validation is enforced.

Important current truths:
- `config/institutional_pulse.json` has `enabled=false`; human/agent survey collection must remain inactive.
- All 39 entries in `config/agents.json` have `runtime_version="unassigned"` at the inspected snapshot; their declared styles are seeds and measured dimensions are UNKNOWN. They are not evidence of running agents or measured behavioral profiles.
- `config/office_layout.json` explicitly says the layout is declarative/non-authoritative and does not imply agent presence.
- Dedicated schemas were found for Institutional Pulse and Merit Rubric; standalone schemas were not found in the inspected paths for Academy curriculum, mentorship policy, skill taxonomy, departments, agents or office layout.

## 2. Config inventory

| File | Static content | Runtime consumer / enforcement | Institute relevance | P08 result |
|---|---|---|---|---|
| `config/institutional_pulse.json` | schema 1.0.0; disabled; subjects include agent/team/department/chamber/mission/WI Director/FGT interface; abstention; anti-retaliation; no popularity/permission scoring; sample/confidence required; 365-day default retention; Owner review opt-in | Schema file exists; consumer/enforcement must be traced; no collection is authorized while disabled | Human–AI Observatory / HAPI | Safe inactive default; schema contract incomplete for some policy fields |
| `config/institutional_pulse.schema.json` | JSON Schema 2020-12; key required fields and constants; additionalProperties=true | Must be wired into startup/config validation | Pulse policy | Schema exists, enforcement not proven |
| `config/merit_rubric.json` | six non-financial dimensions; weights sum to 1; tiers; invalidating flags; no permission grant | `MeritEngine._rubric()` validates exact dimensions, numeric bounds, sum-to-one, tier and non-financial flags | Behavioral/quality evidence | Runtime validation exists |
| `config/merit_rubric.schema.json` | JSON Schema 2020-12; required dimensions, non-negative weights, tiers, flags, fixed safety constants; additionalProperties=false | Runtime validator is stronger on sum-to-one than schema; schema does not cap weights at 1 individually | Merit evidence | Schema/runtime parity gap |
| `config/academy_curriculum.json` | versioned curricula, departments, skills, prerequisites, rubrics, benchmarks, minimum scores/sample sizes, assessment definitions | `AcademyService._validate_course()` and curriculum lifecycle; no separate schema found | Learning/mentoring | Runtime validation present; standalone schema absent |
| `config/mentorship_policy.json` | mentor capacity, independent assessment, no self-certification, cross-domain electives, clearance, sanitization, workload, FGT boundaries | Loaded by AcademyService; field-by-field enforcement and defaults require full consumer trace | Mentorship and human/agent boundaries | Partial; schema absent |
| `config/skill_taxonomy.json` | versioned levels, domains, skills and assessment metadata | Academy/competency audit consumers; complete referential integrity and unknown-field rejection need audit | Skill and behavioral evidence | Schema absent; consumer validation partial |
| `config/departments.json` | 22 canonical department IDs, compartments, purpose, teams and creation policy | Org/department consumers; department-control mismatch already in Batch 18 | Society/org structure | Schema absent; control registry mismatch |
| `config/agents.json` | 39 agent identity/profile seeds, declared style, career seed, learning plan, avatars, mentorship, interests and observed_dimensions initialized UNKNOWN | Bootstrap/ProfileStore/competency audit; unassigned runtime bootstrap conflict in Batch 18 | Agent identity and behavioral baselines | Schema absent; runtime_version all unassigned in snapshot |
| `config/office_layout.json` | schema_version 1.0.0, declarative floors/rooms/department mappings, stale presence threshold | Mission Control static projection; does not prove presence | Headquarters view | Schema absent; non-authoritative by design |

## 3. Specific configuration findings

### CFG-BS-01 — Institutional Pulse is disabled (correctly)

`enabled=false` and `owner_review_opt_in=true`. No survey or human interaction collection should be activated as part of the Institute until a purpose-specific consent/legal-basis, privacy, retention and ethics review exists. HAPI remains a research design proposal.

### CFG-BS-02 — Agent profiles distinguish declared from observed, but bootstrap is blocked

The 39 agent entries carry declared styles and observed dimensions with null value, UNKNOWN status, zero samples and null confidence. This is the correct epistemic default. However, every inspected profile uses `runtime_version="unassigned"`, conflicting with ProfileStore.create's rejection of unassigned runtime versions and bootstrap's pass-through behavior (Batch 18). Do not fill in measured traits or assign fake runtime versions to make dashboards look populated.

### CFG-BS-03 — Merit schema and runtime validation differ

The JSON Schema constrains weights to non-negative numbers but does not constrain each weight to <=1 or enforce that the sum equals 1. MeritEngine runtime validation enforces numeric bounds and exact sum-to-one. The runtime rule is authoritative today; schema/runtime parity and a single validation entry point remain P08 work.

### CFG-BS-04 — Pulse schema allows undeclared properties

The Pulse schema uses `additionalProperties=true`. For a privacy-sensitive survey policy, unknown fields should be rejected or explicitly versioned. The schema also does not express all policy constants in the JSON file (e.g. popularity scoring false, no permission changes, optional abstention, retention range, sample-size/confidence policy) as required constraints. Align schema and runtime validation before any future activation.

### CFG-BS-05 — Core registry schemas are absent from inspected paths

No dedicated JSON Schema was found for agents, departments, Academy curricula, mentorship policy, skill taxonomy or office layout. This does not mean they are unvalidated: Academy has runtime validation. It does mean P08 must document consumer validation and fail-closed behavior for every field and relationship, or add schemas only where they provide value.

### CFG-BS-06 — Office layout is presentation-only

The config explicitly states that room/department layout does not grant permissions or imply presence. The Institute Observatory and Virtual Headquarters must keep this boundary: room occupancy must derive from authenticated runtime/presence events, never from configured agent IDs or avatars.

### CFG-BS-07 — Department control registry remains inconsistent

Batch 18 confirmed 22 departments and 15 control records, with eight missing department controls and orphan top-level `aqil`. The Institute should not create a new department for itself until the canonical organization/control ownership decision is resolved under CAP-16/W0. It can be a capability/program under CAP-18 without a new department.

## 4. Validation requirements

For every config file, P08 must record:
- schema version and exact schema path, if any;
- canonical consumer classes/functions;
- startup/load validation and whether it is always executed;
- unknown-field behavior;
- environment overrides and secret references;
- cross-file referential integrity;
- default and disabled behavior;
- fail-closed behavior on missing/malformed/inconsistent values;
- migration/version compatibility;
- tests that exercise valid, invalid, missing, stale and cross-reference cases.

For the Institute-specific configs, add/verify:
1. Pulse remains disabled unless an Owner-approved, privacy-reviewed activation exists.
2. Human interaction records cannot be collected without consent/purpose/retention metadata.
3. Declared style is never promoted into observed profile without benchmark evidence.
4. Unknown observed dimensions remain UNKNOWN until a minimum sample and confidence rule is met.
5. Academy curriculum skill IDs and departments resolve against canonical registries.
6. Mentor assignment checks mentor skill evidence, compartment compatibility, workload capacity and independent evidence verification.
7. Merit schema and runtime constraints are identical.
8. Office layout cannot synthesize presence or active-agent state.
9. Department controls cover every canonical department or document an explicit inherited-control model.
10. No config value grants runtime clearance or permissions; profile/config seeds are not runtime principals.

## 5. P08 status after Batch 21

P08 advanced for Institute-related configs: Institutional Pulse, Merit Rubric, Academy curriculum, mentorship policy, skill taxonomy, departments, agent profiles and office layout. This is not a full audit of all 51 JSON files/schemas or their consumers. No schema validator was executed. No tests were run. The complete config-consumer/default/env/secret/fail-closed matrix remains pending.

P04/P06 continue as selected-module audit. P07 route matrix remains partial. P09 remains partial. P10 not executed. No source code/config changes were made in this batch.
