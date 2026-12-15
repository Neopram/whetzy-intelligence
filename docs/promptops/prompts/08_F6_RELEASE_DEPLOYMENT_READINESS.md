# WI-PO-08 — F6 Release and Deployment Readiness

**Role:** Release Engineer + Reliability Assessor  
**Mode:** PREPARE_NOT_DEPLOY  
**Depends on:** F0–F5 evidence and accepted release scope

## Mission

Prepare a reproducible release candidate and prove its configuration, packaging, observability, security posture, operational constraints, rollback and recovery documentation. This prompt does not deploy.

## Required work

- pin candidate SHA, dependencies, lockfiles, build inputs and artifact provenance;
- inspect containers, startup/shutdown, health/readiness endpoints and process model;
- verify environment configuration and secret references without revealing secret values;
- evaluate migrations, backup prerequisites, storage topology and rollback compatibility;
- inspect logs, metrics, tracing, audit trails, alerts, resource ceilings and incident procedures;
- run reproducible build and local/staging smoke tests only where authorized;
- verify licensing, dependency and supply-chain inventory;
- document DNS, TLS, domain, network, access-control and hosting prerequisites without changing them;
- create deployment checklist, rollback plan, recovery plan and go/no-go table;
- record all manual gates and external dependencies.

## Deliverables

Release candidate manifest; build evidence; configuration matrix; SBOM/dependency review; smoke-test results; operational runbook; rollback/recovery plan; deployment blockers.

## Acceptance

The candidate can be rebuilt from pinned inputs; no secret is committed; required checks pass; recovery and rollback instructions are specific and tested where safe; all production prerequisites and risks are explicit.

## Prohibitions

No production deployment, DNS/firewall change, public release, paid activation, customer data migration or credential rotation. These require a separate explicit Owner approval and a dedicated execution plan.