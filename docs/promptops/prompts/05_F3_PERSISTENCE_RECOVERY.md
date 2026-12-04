# WI-PO-05 — F3 Persistence, Runtime Supervision and Recovery

**Role:** Reliability Engineer + Data Recovery Auditor  
**Mode:** AUDIT_THEN_ISOLATED_TESTING  
**Depends on:** WI-PO-04 ledger integrity and accepted storage contracts

## Mission

Prove persistence behavior under normal operation, concurrency, restart, interrupted jobs, backup and isolated restore. Establish the exact supported topology and recovery boundary.

## Required work

- map every persistent store, schema, migration, transaction and lifecycle owner;
- inspect SQLite/PostgreSQL usage, connection lifetime, journal mode, locking, process topology and filesystem assumptions;
- inspect ResourceBudgetLedger reservation/reconciliation and low-level entry points;
- inspect RuntimeSupervisor, ScheduleRegistry, worker leases, fencing, retries, deduplication and crash recovery;
- verify scheduling, clock/timezone and missed-run semantics;
- inspect backup creation, integrity validation, retention, encryption, restore and rollback runbooks;
- run backup/restore only on isolated test copies;
- exercise independent-process contention, abrupt process exit, interrupted transactions and idempotent restart;
- validate resource limits, storage-full behavior and observability;
- document single-host or single-replica limitations until multi-host evidence exists.

## Deliverables

Data topology; transaction/lifecycle map; recovery threat model; concurrency and restart matrix; isolated backup/restore results; operational runbook; deployment constraints; residual risk register.

## Acceptance

A fresh test environment can reproduce the relevant tests; backup integrity and isolated restore are executed and verified; recovery behavior is deterministic; deployment topology claims match evidence. A local restore simulation is not a production disaster-recovery drill.

## Prohibitions

Do not start production workers, change live storage, restore over real data, delete backups or claim multi-host support without explicit tests and Owner approval.