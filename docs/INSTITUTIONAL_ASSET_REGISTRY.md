# WI Institutional Asset Registry

**Status:** local SQLite registry implemented and included in the explicitly invoked runtime host. No asset is automatically connected or provisioned.

## Scope

Registry types: PRODUCT, SERVICE, TOOL, PROVIDER, DATASET, TECH_RESOURCE and DIVISION.

Lifecycle:
`PROPOSED → UNDER_REVIEW → APPROVED → CONNECTED → HEALTHY`

Exceptions:
- UNDER_REVIEW can return to PROPOSED.
- CONNECTED/HEALTHY can become DEGRADED or DISABLED.
- DEGRADED can recover to HEALTHY or become DISABLED.
- DISABLED can return to APPROVED after renewed Owner approval, or become RETIRED.
- RETIRED is terminal.

## Required metadata

Every record includes an accountable owner, purpose, license, cost model, quota, data classification, permissions, dependencies, SLA, risk level, evidence references and rollback plan. A metadata SHA-256 is stored and verified by `verify()`.

## Governance

- Only the configured Owner can register assets or authorize lifecycle transitions.
- APPROVED and CONNECTED require an Owner approval reference and evidence.
- HEALTHY/DEGRADED states require a health-check evidence reference.
- The trusted health-monitor identity may record a check only after an asset has reached CONNECTED.
- Asset records cannot be deleted; use DISABLED and RETIRED states.
- Lifecycle events are append-only and store evidence references plus metadata hashes, not credentials.
- This registry records claims and evidence; a state label is not proof of external provider availability. The trusted health monitor must supply a genuine check result.

## Runtime host

An explicitly built runtime host now returns an `asset_registry` handle backed by the same local database. The host is still `PREPARED_NOT_STARTED`; no principals or assets are auto-registered.

## Usage sketch

```python
asset = host["asset_registry"].register(
    actor_id="owner",
    asset_id="tool:example",
    asset_type="TOOL",
    name="Example tool",
    owner_id="technology",
    purpose="Bounded local processing",
    license="License reference pending verification",
    cost_model="EUR 0 initial; confirm actual operating cost",
    quota={"daily_calls": 100},
    data_class="PUBLIC",
    permissions={"network": False},
    dependencies=[],
    sla={"target": "best-effort"},
    risk_level="R0",
    evidence_refs=["review:license-check"],
    rollback_plan="Disable the adapter and restore the prior configuration",
)
```

The example registers a PROPOSED asset only. It does not approve, connect or enable it.

## Tests

`tests/test_asset_registry.py` covers default PROPOSED state, Owner-only registration/transitions, evidence/approval gates, health degradation/recovery, terminal retirement, append-only events and filtered listing. Tests remain unverified until CI executes them.

## Not implemented

No provider probing, automatic health monitoring, cost billing, license crawler, external integrations, credentials, procurement, provisioning, deletion of source data or decommission automation. Encryption at rest, access-control integration, retention and independent security review remain required before production use.
