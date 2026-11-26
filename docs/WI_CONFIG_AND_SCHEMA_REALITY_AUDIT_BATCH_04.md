# WI Configuration and Schema Reality Audit — Batch 04

**Date:** 2026-11-26  
**Baseline:** PR #14 implementation branch `feature/master-continuation-execution-program`, SHA `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Method:** fetched and parsed all 51 `config/**/*.json` files in the pinned tree; compared selected registries and tests. No configuration was changed.

## 1. Inventory result

All **51 JSON files** in the inspected `config/` tree were fetched and parsed successfully as JSON. This confirms syntax only. The CI workflow likewise parses JSON but does not validate all files against their JSON Schemas or validate cross-file references.

Key configuration inventory:
- 39 agent roster records in `agents.json`.
- 22 departments in `departments.json`.
- 15 records in `department_controls.json`.
- 39 avatar records in `avatar_registry.json`; their 39 identity IDs match the 39 roster IDs.
- 20 skill taxonomy domains.
- 3 model catalog candidates.
- 0 enabled runtime principals.
- 205 legacy acceptance controls.
- 10 entries in `ten_leap_status.json`.
- 12 Whetzy integration wave-mapping entries.
- 22 divisions in `wi_division_asset_inventory.json`.

## 2. CFG-01 — Department controls do not cover the department registry

**Severity:** HIGH — predicted failing test / governance coverage defect.

Observed identifiers:
- `departments.json`: 22 department IDs.
- `department_controls.json`: 15 control entries.
- Eight registered departments have no control record:
  - `knowledge-source`
  - `data-science`
  - `business-automation`
  - `micro-saas`
  - `technology-intelligence`
  - `security-trust`
  - `market-intelligence`
  - `academy`
- One control record is orphaned: `aqil`, which is not a department ID in `departments.json`.

**Direct test contradiction:** `tests/test_department_controls.py::DepartmentControlTests.test_every_department_has_an_independent_audit_owner_and_backup` builds the set of control department IDs and asserts it equals the set of all department IDs. The observed sets differ. Therefore this test is expected to fail deterministically if executed against this exact SHA. This is a static prediction from the test assertion and config values, not an executed test result.

**Closure:** decide whether AQIL should become a formal department or be represented as a research division under the financial department; reconcile the 8 missing IDs and 1 orphan; then validate independent audit owner/backup eligibility for every department and add a cross-registry consistency test. Do not invent owners or backups.

## 3. CFG-02 — Agent and avatar catalogue is internally aligned, but runtime activation is empty

- `agents.json` contains 39 configured profiles.
- `avatar_registry.json` contains 39 matching agent identity IDs.
- `runtime_principals.json` contains an empty `principals` array and `default_enabled=false`.

**Reality:** the organization/avatar roster is a configuration catalogue; it is not an active runtime workforce. No runtime principal is enabled by the inspected manifest.

**Closure:** preserve the roster and avatar alignment; activate agents only through Owner-approved runtime-principal records after profile, assigned runtime version, independently assessed skills, compartment grants, resource limits and encryption readiness are verified.

## 4. CFG-03 — No active model provider or research source is configured

- `model_catalog.json` has three entries (OpenRouter/NVIDIA, Gemini, Ollama Local); all are `enabled=false`, `available=false`, with no current quota evidence and no benchmark evidence.
- `research_provider_catalog.json` has Tavily marked `DISABLED_UNTIL_OWNER_SETUP`.
- `knowledge_sources.json` has an empty allowlist and empty approved-host list.
- `market_coverage.json` has 39 asset classes and 41 strategy families but an empty `data_sources` array.

**Reality:** adapters and research policies exist, but there is no configured verified provider/data-source path. The market/strategy catalogue is a scope taxonomy, not market coverage or data availability.

**Closure:** maintain default-deny. For any future provider, record current terms, data retention, region, account quota, cost, data class, evidence hash and independent benchmark. Enable only the exact provider/model/source after Owner approval. Never infer a live provider from its presence in a catalogue.

## 5. CFG-04 — Whetzy integration contract has a declared draft-write scope that code does not allow

- `whetzy_integration_manifest.json` is disabled and `read_only_first`, but `allowed_scopes` includes `improvement_proposals:draft_write`.
- The inspected `WhetzyGovernanceGateway.ALLOWED_RESOURCES` only allows GitHub repository metadata and source reads in the `github_read_only` environment.
- Mission Control exposes Whetzy integration status and stewardship projections but no route invoking the GitHub read adapter or proposal-draft write path.

**Reality:** read-only governance primitives exist; draft-write is a declared contract scope without a corresponding gateway resource/route. This is a configuration/code mismatch, not a permission to implement or enable writes.

**Closure:** decide whether draft proposals are a separate local WI stewardship artifact or a Whetzy API write. If local, remove the misleading Whetzy connector scope and label it local-only. If remote, design a separate explicit Owner-approved API scope, authorization proof, audit and staging test. Preserve Whetzy's first-phase read-only boundary until that decision.

## 6. CFG-05 — Multiple registries are proposals or inventories, not activation evidence

- `quant_lab_policy.json`: `charter_proposed`; 11 teams are role/team design, not active desks.
- `wallet_connection_manifest.json`: `DISABLED_UNTIL_OWNER_SETUP`, empty chain and token allowlists.
- `market_coverage.json`: research-only; live trading, order submission, leverage and withdrawals disabled.
- `crypto_cfd_signal_policy.json`: research-only; live market data and broker connectivity disabled.
- `chart_of_accounts.template.json`: illustrative, not approved for statutory use.
- `external_notifications.json`: disabled in W2, default deny.
- `institutional_pulse.json`: disabled.
- `whetzy_product_stewardship.json`: disabled, read-only first, Whetzy repository mutation disabled.
- `wi_division_asset_inventory.json`: `catalogue_baseline_not_runtime_attestation`.

**Reality:** these files define proposed capabilities and safety boundaries. They do not prove that departments, agents, wallet connectors, market feeds, payment channels, statutory accounts or notification services are live.

## 7. CFG-06 — Ten-leap and twelve-wave registries coexist

`ten_leap_status.json` contains ten older leaps, while the Whetzy integration map contains twelve waves and PR #20's master transformation candidate defines W0–W11. The old ten-leap status includes mixed foundation labels (e.g. implemented but not activated, partial, design-only, not ready).

**Closure:** keep the ten-leap file as historical compatibility until a verified mapping is built. Establish a crosswalk from each legacy leap to one or more W0–W11 waves and CAP domains. Do not report a leap as complete because its status string contains `IMPLEMENTED`.

## 8. CFG-07 — JSON syntax validation is not schema or referential validation

The workflow parses JSON files but does not:
- validate each applicable JSON file against its schema;
- ensure every `department_controls` ID exists in `departments`;
- ensure every configured agent ID is referenced consistently by principals, avatars, department controls and role registries;
- validate model/provider credentials, current terms or quotas;
- validate Whetzy manifest scopes against gateway capabilities;
- validate 10-leap to 12-wave crosswalk completeness;
- validate acceptance IDs against code/test evidence.

**Closure:** add a deterministic configuration validator that reports syntax, schema, uniqueness, referential integrity, permission-scope compatibility, enabled/disabled consistency and crosswalk completeness. It must not auto-correct policy or grant authority.

## 9. Status

- `CONFIG_JSON_SYNTAX: 51/51 PARSED`
- `CONFIG_SCHEMA_VALIDATION: NOT RUN`
- `CROSS_REGISTRY_VALIDATION: FAILED_STATICALLY` (department controls vs department registry)
- `RUNTIME_PRINCIPALS: 0 ENABLED`
- `MODEL_PROVIDERS: 0 ENABLED`
- `KNOWLEDGE_SOURCE_ALLOWLIST: EMPTY`
- `MARKET_DATA_SOURCES: EMPTY`
- `WHETZY_INTEGRATION: DISABLED_READ_ONLY_FIRST`
- `TEST_EXECUTION: NOT PERFORMED`

No source or configuration change is included in this audit batch.

## 10. Additional referential-integrity checks

The cross-file comparison was extended beyond the initial department mismatch:
- Department IDs: 22/22 unique.
- Agent profile IDs: 39/39 unique; every agent's department reference exists in `departments.json`.
- Avatar IDs: 39/39 unique and exactly match the 39 agent profile IDs.
- Division asset IDs: 22/22 unique and exactly match the 22 department IDs.
- Existing department-control records: all referenced audit owners and backup auditors resolve to agent profile IDs; the defect is missing department coverage plus orphan `aqil`, not missing owner identities within the 15 existing rows.
- Skill taxonomy: 20 domains and 235 entries; 15 skill IDs are shared across multiple domains (18 repeated occurrences). These appear to be cross-domain shared capabilities (e.g. incident response, liquidity risk, prompt-injection defense), not duplicate agent IDs. RuntimeHost validates membership against a set, so shared skill IDs do not create duplicate-grant ambiguity; still document the intentional shared-skill model.

This narrows the defect: the department/agent/avatar/division catalogues are internally aligned, while the department-control registry is the outlier.
