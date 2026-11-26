# W1 — Department Controls & Bootstrap Contract Remediation
**Date:** 2026-11-26  
**Implementation branch:** `feature/master-continuation-execution-program`  
**Pre-change head:** `7fcddc1e44982c465640d137125a5c16dd96548f`

## Defects addressed

1. `departments.json` contains 22 top-level departments and one nested AQIL research lab. `department_controls.json` had 15 rows: eight departments were missing, while the AQIL lab row was treated as an orphan by a test that counted departments only.
2. The AQIL object is a lab under `financial`, not a 23rd top-level department. Its independent lab-specific audit row is preserved. The invariant now covers 22 departments plus one declared research lab (23 audited organizational units).
3. All 39 roster profiles intentionally use runtime version `unassigned`. ProfileStore.create had rejected that valid dormant sentinel, so the first bootstrap could not create the configured profiles.
4. The bootstrap's existing-profile path called the disabled legacy `set_metadata` method. Re-running bootstrap against changed metadata could not be completed safely.
5. The roster carries proposed `clearance` labels and `career_seed.permissions` text. Profile metadata explicitly rejects authority-shaped keys, so these labels must not be copied into the descriptive profile store.

## Implementation

- Added all eight missing department audit-control rows with distinct, existing auditor identities outside the audited department; retained the separate AQIL lab row and its `whis` audit owner.
- Updated the exact-set test to validate 22 departments plus nested lab IDs, reject duplicate control IDs, and verify auditor identity, non-self-audit and non-running status.
- Allowed `unassigned` as a non-empty descriptive profile runtime sentinel. Runtime assignment remains a separate authenticated FGT/approval-bound profile-version transition; this change does not create an AgentPrincipal or activate an agent.
- Reworked bootstrap validation to reject malformed/duplicate rosters, reject runtime assignments from roster data, preserve already assigned runtime versions, and fail closed on immutable identity/style drift.
- Excluded `clearance` and nested `career_seed.permissions` from persisted metadata while retaining the rest of the descriptive roster fields. ProfileStore's strict forbidden-key validation remains intact.
- Existing metadata changes now require a supplied trusted OwnerSessionAuthority and valid FGT Owner token; unchanged metadata remains idempotent without mutation.
- Added tests for dormant unassigned profile creation, idempotent bootstrap, authority-gated metadata updates, reserved-field filtering, rejection of roster-driven runtime assignment and duplicate identities.

## Expected invariant counts

- Departments: 22.
- Declared nested research labs: 1 (`aqil`).
- Audit-control rows: 23.
- Agent profile definitions in roster: 39.
- Profiles marked runtime `unassigned`: 39/39 in the inspected roster.
- Active principals created or activated by this work: 0.

## Verification status

Tests are **AUTHORED — NOT EXECUTED**. The GitHub connector can inspect and write repository content but this session has not run the Python test suite or `scripts/verify_local.py`. JSON text is parsed during generation and the exact changed blobs are verified after commit; those checks do not substitute for Python tests.

Required commands in a clean checkout of the exact resulting commit:

```bash
python -m unittest tests.test_department_controls tests.test_bootstrap tests.test_profiles
python scripts/verify_local.py
```

Record interpreter version, environment, command, exit code, stdout/stderr and immutable commit SHA. Do not mark the controls VERIFIED or close W1 until those commands execute, all failures are repaired, and an independent reviewer checks the final diff.

## Safety

No agent profile was activated; no runtime principal, permission, clearance, worker or provider was created. No production service or external connector was enabled. No merge, rebase, force-push, main write or Whetzy repository change was performed.
