# WI GDI-00B — EventLedger actor attribution inventory
**Date:** 2026-11-29  
**Repository:** `Neopram/whetzy-intelligence`  
**Canonical line:** PR #25 — `integration/wi-single-release-2026-11-28`

## Purpose

Add a repeatable static inventory for the source-level EventLedger write boundary. The audit needs to classify each event actor by provenance, not infer authentication from an actor string.

## Implementation

Added:
- `scripts/wi_eventledger_actor_inventory.py`
- `tests/test_eventledger_actor_inventory.py`

The script parses Python files under `src/` and records candidate `append_in_transaction` calls and `append` calls on receivers named as a ledger. For each candidate it records file, line, class/function scope, receiver expression, actor ID expression, actor version expression, domain, event type and aggregate ID. Missing actor fields are explicit rather than silently inferred.

The regression source checks:
- canonical runtime principal expressions are retained as source expressions;
- missing actor metadata is reported as `MISSING`;
- class/function scope is preserved;
- syntax errors are reported rather than silently dropping a file.

## Interpretation

This is static discovery, not proof:
- actor expressions are not evaluated and are not considered authenticated merely because they mention `principal`;
- transaction sharing with a projection must be inspected at the callsite;
- dynamic dispatch, reflection, aliases, calls outside `src/` and non-Python writers may be missed;
- a missing candidate does not prove that no ledger write exists.

The next audit must manually classify every candidate as one of:
1. Owner session verified on the active transaction;
2. runtime session verified on the active transaction;
3. trusted bounded system principal;
4. legacy caller-asserted identity requiring confinement or replacement.

Historical EventLedger records must not be rewritten. Corrections are append-only and must preserve provenance.

## Verification and safety

The tests are AUTHORED / NOT EXECUTED; the inventory script was not run. No runtime, worker, provider, financial operation, schema migration, deployment, merge or Whetzy write occurred. GDI-00B remains IN_PROGRESS.
