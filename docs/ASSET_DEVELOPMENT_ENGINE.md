# Asset Development Engine

**Status:** Owner-gated development planning is implemented. Execution, code generation, worker assignment, deployment and publication are not implemented or authorized. Tests authored, not executed.

## Purpose

Create a durable, version-linked development plan for an institutional asset already in the Asset Registry's `APPROVED` state. This is a planning boundary, not an autonomous build runner.

## Admission

- A live OwnerSessionAuthority token must verify and resolve to the configured Owner.
- Asset owner must equal the configured Owner and lifecycle state must be `APPROVED`.
- Network and publication permissions must explicitly be false.
- Objective, scope, acceptance criteria and evidence references are bounded and non-empty.
- The plan binds to the current asset registry version.
- Approved budget is EUR 0; execution is NOT_AUTHORIZED and no worker is assigned.

## Auditability

Each plan receives a unique identifier, canonical JSON representation, SHA-256 digest, creation timestamp and append-only event. The plan stores acceptance criteria and evidence references. It does not assert that source code has been generated or tested.

## Review separation

Every plan requires independent review; reviewer identity must differ from author. This release records the requirement but does not implement reviewer assignment or approval.

## Runtime

The service is available only in an explicitly prepared runtime host with a configured OwnerSessionAuthority. There is no public HTTP route and no background worker starts.

## Explicit non-capabilities

No repository writes, code execution, package installation, model invocation, agent assignment, network access, deployment, publication, customer contact, payment setup or external spend.
