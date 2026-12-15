# AXIOM-161 — Dynamic DDL candidate reconciliation

Date: 2026-12-15  
Repository: Neopram/whetzy-intelligence  
Branch: `execution/wi-code-config-closure-2026-12-04`  
Reviewed source snapshot: `29abce8fffce64b6ec33e77e829c9a5ee4c17e2c`  
Input artifact: `16907832275` (Push run `49598031677`, SUCCESS)

## 1. Result

The AXIOM-160 scanner reported eight DDL candidates with interpolated object identifiers. Manual source review resolves all eight to finite, explicit target sets. One separate `PRAGMA user_version` assignment was also resolved to a component constant of **2**.

| Source module | Dynamic candidate templates | Finite target set | Source resolution |
|---|---:|---|---|
| `academy.py` | 2 | 10 fixed tables | UPDATE + DELETE triggers across the tuple |
| `aqil_paper_portfolio.py` | 1 | 5 fixed tables | UPDATE + DELETE triggers; includes `aqil_paper_events` |
| `customer_success.py` | 1 | `support_cases` | Five explicit `_ensure_column` calls |
| `reflections.py` | 2 | 2 fixed tables | UPDATE + DELETE triggers |
| `skill_candidates.py` | 2 | 2 fixed tables | UPDATE + DELETE triggers |

No DDL identifier remains unresolved **within these eight scanner candidates after source inspection**. This does not claim that every possible dynamically generated or external schema operation has been discovered.

## 2. Detailed resolutions

### Academy — `src/wi/academy.py:97-102`

The two dynamic trigger statements iterate the same fixed ten-table tuple:

`academy_curriculum_versions`, `academy_enrollments`, `academy_assessment_attempts`, `academy_certifications`, `academy_promotion_proposals`, `academy_enrollment_events`, `academy_certification_events`, `academy_mentorship_events`, `academy_promotion_events`, `academy_succession_events`.

One statement creates `*_no_update` triggers and the other `*_no_delete` triggers. The table set and action types are closed in source.

### AQIL Paper Portfolio — `src/wi/aqil_paper_portfolio.py:65-70`

The dynamic trigger template iterates five fixed tables:
`aqil_paper_portfolios`, `aqil_paper_market_snapshots`, `aqil_paper_orders`, `aqil_paper_fills`, and `aqil_paper_events`. It also iterates the fixed actions `UPDATE` and `DELETE`. This resolves the scanner's dynamic marker: **`aqil_paper_events` is included in both immutability protections**.

This is distinct from the confirmed source-bootstrap omission on `aqil_market_catalog_events`.

### Customer Success — `src/wi/customer_success.py:73-89`

`_ensure_column` accepts a table parameter, but the reviewed constructor calls it five times and always supplies `support_cases`. The finite additive column set is `purpose_ref`, `intake_actor_id`, `retention_until`, `legal_hold`, and `redacted_at`. The dynamic SQL is therefore a single-table migration helper, not an unresolved set of table targets.

### Reflection Journal — `src/wi/reflections.py:50-54`

The trigger loop's fixed tuple is `agent_reflections` and `agent_reflection_events`. Both tables receive UPDATE and DELETE rejection triggers.

### Skill Candidate Registry — `src/wi/skill_candidates.py:75-79`

The trigger loop's fixed tuple is `skill_candidates` and `skill_candidate_events`. Both tables receive UPDATE and DELETE rejection triggers.

## 3. Component-local schema version

`src/wi/accounting.py` declares `DoubleEntryBook.SCHEMA_VERSION = 2` at line 51. Initialization accepts existing versions 0, 1 or 2 and writes `PRAGMA user_version = self.SCHEMA_VERSION` at line 150.

The scanner correctly found the PRAGMA assignment but represented its interpolated value as dynamic. Source review resolves the assigned value to integer 2. This is a **component-local versioning convention**, not evidence of a central WI-wide migration registry. SQLite `user_version` is database-file scoped; confirm database ownership and other writers before treating this value as authoritative for a shared file.

## 4. Relationship to AXIOM-160 and EV-02

AXIOM-160 remains validated at source SHA `29abce8fffce64b6ec33e77e829c9a5ee4c17e2c` by Push and PR CI SUCCESS. The exact artifact contains 662 per-object DDL candidates and eight dynamic identifier candidates, all eight now manually resolved to fixed source targets.

The remaining AQIL source defect is unchanged: `aqil_market_catalog_events` is created but no UPDATE/DELETE trigger targets it in the reviewed source bootstrap. This remains `CONFIRMED_SOURCE_BOOTSTRAP_OMISSION_RUNTIME_DB_SCHEMA_UNVERIFIED`. No historical or deployed database schema was opened, so existing triggers in those files remain unknown.

## 5. Evidence limits

This tranche is source-only. The finite target sets were read from literal tuples and call sites; no statement was executed and no SQLite `sqlite_master`/`sqlite_schema` content was queried. It does not prove that all historical database files were initialized by the current constructors or contain these triggers/columns.

The three AXIOM-160 synthetic tests remain AUTHORED / NOT_RUN. No test discovery, collection or execution; no database open; no DDL/migration; no runtime, worker, provider, backup or restore activity.

## 6. Next

1. Preserve EV-02 and decide the source-level trigger remediation only after confirming retention/lifecycle expectations for catalog-event history.
2. With separate Owner authority, inspect supported AQIL database schemas read-only to distinguish bootstrap omission from actual deployed DB state.
3. Review the Accounting DB file's ownership before defining any shared schema-version policy.
4. Proceed to the AQIL durable outbox and idempotent WI-OPS projector design only after event-store and DDL crosswalk are reconciled.


## 7. Subsequent AXIOM-162 remediation

The source-bootstrap omission for `aqil_market_catalog_events` identified during this reconciliation was subsequently fixed in `284344e4bc2aaac3ff7212e2a1c6c0a0cf7fb3fa` by adding idempotent UPDATE and DELETE rejection triggers. EV-02 is now `SOURCE_BOOTSTRAP_REMEDIATED_RUNTIME_DB_SCHEMA_UNVERIFIED`. The historical deployed database state remains unknown; the new append-only regression remains AUTHORED / NOT_RUN.
