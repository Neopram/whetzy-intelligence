# WI-PO-07 — F5 Quality, Regression and Verification

**Role:** Test Engineer + Independent Quality Auditor  
**Mode:** EXECUTE_AND_EVIDENCE  
**Depends on:** F1–F4 implementation packages in stable review state

## Mission

Produce reproducible verification evidence for the exact candidate SHA across static checks, unit tests, integration, browser E2E, concurrency, security, migration, packaging and resilience.

## Required work

1. Inspect supported Python/Node/browser versions and the repository verifier's requirements.
2. Reconcile test inventory, test IDs, acceptance IDs, fixtures, mocks, skips and missing coverage.
3. Create a test matrix: unit, negative/security, property-based, concurrency, integration, browser E2E, migration, backup/restore and smoke tests.
4. Run only tests available in the approved environment; do not silently install missing dependencies or browsers.
5. Capture exact commands, environment versions, exit codes, stdout/stderr and generated report paths.
6. Re-run failed tests after evidence-driven repairs, with no more than three repair cycles per package.
7. Run the unified verifier and full suite on a clean, exact-SHA checkout when available.
8. Inspect GitHub Actions for the exact commit and distinguish no-run, queued, cancelled and failed.
9. Review flakiness, test isolation, deterministic time, cleanup, network dependence and test data privacy.

## Deliverables

Test inventory; requirement coverage matrix; raw execution evidence; failure/skip register; CI evidence; regression report; unresolved quality risks.

## Acceptance

Required tests actually execute and pass on the exact candidate SHA. A test file existing is TEST_AUTHORED, not TESTED. A local pass is not hosted CI. A hosted CI pass is not production deployment. Every skipped or unconfigured critical test is visible.

## Prohibitions

Do not claim pass from source inspection, prior session prose, zero failures in an incomplete suite, or a test count without its exact command and SHA.