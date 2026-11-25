# W1 — Implementation-scope closure record

**Decision:** W1 is closed for implementation sequencing on 2026-11-25. W2 may begin.

**Closure meaning:** this is a wave-boundary decision to proceed with the next implementation wave. It is not a declaration that every G1 acceptance control has passed, that the runtime is production-ready, or that operational validation is complete.

## Delivered implementation surface

- Explicit runtime host lifecycle, managed operations supervisor and service-runner entrypoint; bounded shutdown and dormant-by-default construction.
- Process-manager adapters for fixed-argument Systemd/Windows status and restart requests, plus Owner-only read-only service status in Mission Control.
- DPAPI-backed versioned secret staging/activation/rollback interfaces and secret-free readiness status; no key store provisioned or activated.
- Model evidence archive, immutable evidence membership checks, encrypted Owner evidence intake and bounded metadata inventory; no provider enabled.
- Encrypted mailbox, authenticated messaging/acknowledgement/dead-lettering, rate limits and bounded retention.
- Worker leases, fencing, interruption reconciliation, cooperative cancellation and bounded drain reporting; workers remain dormant until explicit runner configuration.
- Durable schedules, misfire policies, bounded recovery horizon and read-only schedule metrics.
- Explicit resource budgets, usage calibration evidence, warning/critical alert policies and Owner-only alert evaluation.
- Context registry ACL/provenance/expiry/compartment policy and explicit legacy-expiry migration controls.
- Encrypted artifact vault, ACLs, legal holds and backup-manifest preservation.
- Bounded Owner-only read-only pilot harness, inventory/detail inspection and independent-review evidence contract; no pilot executed.
- Owner-only retention dry-run projections for mailbox, artifacts and institutional context, aggregated through RuntimeOperationsSupervisor and Mission Control.
- W1 acceptance evidence and regression tests authored; tests remain NOT EXECUTED.

## Acceptance status preserved

The ten G1 controls remain **IN_PROGRESS** in `config/master_continuation_acceptance.json`. They are not changed to PASS or WAIVED by this closure record. Their residual gates remain explicit:

1. Target-host service registration, runner invocation, restart policy, real recovery drills and independent review.
2. Target-host key provisioning/recovery, rotation failure drills and independent security review.
3. Authorized provider terms/quota/region evidence, independent benchmarks and FGT approval.
4. Target-host encryption/key recovery, operational retention evidence and independent review.
5. Process-kill/socket fault injection, crash recovery and independent operational review.
6. Target-host scheduler recovery evidence and independent review.
7. Provider usage export calibration, FGT-configured budgets/thresholds and future non-inference compute metering.
8. Target-host key recovery and independent compartment/access-control review.
9. Backup/restore/key recovery drills and independent security review.
10. Actual 2–4-principal read-only pilot, FGT approval and independent reviewer evidence.

These are carried into the final integrated verification/release gate. They must be resolved before any claim of operational or production readiness. If a residual item requires real-world Owner action, provider evidence, target-host access or independent review, it remains blocked from PASS until that evidence exists.

## Explicitly not done

- No unit, integration, HTTP, compile, frontend or CI test execution.
- No OS service installation/start/restart, secret provisioning, key activation, provider activation or external network probe.
- No read-only pilot execution.
- No deployment, production traffic, paid service, financial action, custody, live trading or money movement.
- No PR merge, rebase, force-push or branch retargeting.

## Sequencing rule

W1 implementation scope is closed for sequencing. Its residual operational gates remain open and are carried forward; W2 must not silently waive, overwrite or represent them as passed. Final verification and merge remain deferred until all implementation waves are complete, consistent with the Owner's sequencing instruction.
