# WI verification — static-only until the final readiness gate opens

**Current entry point:** scripts/verify_wi.py  
**Windows wrapper:** scripts/verify_wi.ps1  
**Compatibility alias:** scripts/verify_local.py  
**Evidence directory:** .wi-verification/ (ignored by Git)

## Owner execution order

The Owner's 2026-12-09 instruction is to author the complete test system now and defer behavioral test execution until WI is complete in documentation, code, integration and operational reality. This applies to local commands as well as GitHub Actions.

Do not run unittest, browser, renderer, integration, security, recovery, load, fault-injection or model-evaluation suites during the implementation phase. Author and review them; record them as AUTHORED_NOT_EXECUTED.

## Safe checks during implementation

The default command:

    python scripts/verify_wi.py

is static-only. It records exact Git identity, compiles source/test files without importing or executing test cases, validates JSON syntax, checks frontend syntax, and generates read-only repository, scheduler, roster, release-contract and closure inventories. The isometric renderer JavaScript test, Python unittest discovery and Playwright are deferred.

Push and pull-request workflows run static inventories, schema validation and a private Docker image build only. They include a read-only AST inventory of EventLedger writers, SQLite domain-write/ledger transaction boundaries and actor metadata. The transaction audit is triage output: REVIEW_SPLIT_TRANSACTION_RISK records require manual review and are not automatically treated as proven defects. The two machine-readable inventories are retained as a 30-day GitHub Actions artifact named wi-static-ledger-audit-<SHA>. The workflows do not install Playwright, launch a browser, invoke unittest discovery or execute the renderer contract test. The Dockerfile builds an image but does not publish or start it.

The static-only workflow checks source/AST/configuration structure; it is not a behavioral test pass, runtime acceptance or production certification.

## Final execution gate

config/wi_final_verification_gate.json is the single fail-closed readiness gate. All readiness booleans default false, automatic_test_execution is hard-false, final_suite_authorized is false and no candidate SHA is frozen.

The gate requires:
- reconciled scope, acceptance IDs and authoritative documentation;
- all mandatory code implemented and cross-component contracts integrated;
- actual authorized runtime operation;
- backup, restore and rollback evidence;
- complete security/privacy review and independent technical acceptance;
- a recorded Owner approval reference;
- a separate explicit Owner confirmation at the manual GitHub workflow dispatch.

The policy checker is read-only:

    python scripts/check_final_verification_gate.py

It reports DEFERRED while any gate remains false. Its optional --require-authorized mode is used only by the manual final workflow. A failed gate stops the workflow before any behavioral tests can start.

## Final local command — do not use until the Owner opens every gate

    python scripts/verify_wi.py --execute-final-suite --owner-confirmation-received --require-browser-e2e

This command rechecks the machine-readable gate before running the suite. A direct invocation without both flags remains static-only. A missing, malformed or unsatisfied gate blocks execution. A dirty checkout or mismatched frozen SHA blocks final acceptance.

## GitHub Actions

Automatic triggers: pull_request to main/audit/** and push to main/execution/**. These run static-audit plus a private Docker build only.

workflow_dispatch defaults to STATIC_ONLY. FINAL_FULL_SUITE additionally requires the gate file to show every readiness condition true, a non-empty Owner approval reference, final_suite_authorized=true and the dispatch input owner_final_authorization=true. The final job runs Python 3.12/3.13 and Chromium only after both static-audit and final-gate jobs succeed.

The push run's head SHA is the source-branch evidence. A pull_request run may test GitHub's synthetic merge commit; never substitute its SHA for the source-branch candidate.

## Test evidence vocabulary

- AUTHORED_NOT_EXECUTED: source exists and is mapped to acceptance IDs; no behavioral command has run.
- EXECUTED: a specific command ran against a recorded SHA and its output/exit code was retained.
- PASSED / FAILED: the executed result, never inferred from file presence.
- INDEPENDENTLY_REVIEWED: a reviewer separate from the author assessed the evidence.
- OPERATIONAL: behavior was observed in an authorized runtime with real persisted state.
- RESILIENT: failure, backup/restore and rollback behavior were exercised and accepted.

Existing historical CI runs are retained as historical evidence only. On 2026-12-08, the pre-deferral SHA 21a06908cb0f72b3223bee1441b985b418a9a691 reported 1,915 Python tests and the Headquarters Chromium smoke test passing. That run does not authorize further test execution or certify the entire application.

A CI static PASS does not prove browser E2E, multi-agent workflows, provider invoices, multi-process reliability, deployment, backup restoration or production readiness. See docs/WI_AUTOMATED_COMPLETION_AND_FINAL_TEST_PLAN_2026-12-09.md for the complete deferred test portfolio and dependency order.
