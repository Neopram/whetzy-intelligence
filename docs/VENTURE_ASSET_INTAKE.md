# WI Venture-to-Asset Intake

**Status:** implemented as an authenticated, evidence-gated intake service; tests authored but not executed. The service is available only through explicit runtime-host construction and does not expose a public route.

## Flow

An existing VentureFoundry dossier may enter the institutional asset registry only when:
- a live Owner session verifies and its identity matches the configured Owner;
- the venture is at `APPROVED_PILOT`;
- prototype and independent audit references exist;
- the venture cost ceiling remains EUR 0;
- a distinct Owner pilot-approval evidence reference is supplied.

The service registers a `PRODUCT` in `PROPOSED` state. It never advances the asset to UNDER_REVIEW or APPROVED, never connects or publishes it, and never provisions infrastructure. Publication, network, payment and deployment permissions are explicitly false. Asset purpose records founder-owned intent, not established legal title.

## Rights and evidence

The asset carries references to the venture dossier, source evidence, prototype, independent audit and Owner approval. `license_status` must be a non-empty status/reference; use `RIGHTS_REVIEW_REQUIRED` until license and chain-of-title evidence are independently verified. A metadata/evidence reference is not itself proof of copyright, assignment, trademark clearance or other legal ownership.

## Runtime boundary

The explicitly built runtime host exposes `host["venture_asset_intake"]` when a live `OwnerSessionAuthority` is supplied. Mission Control passes its configured authority into `build_runtime_host`; if Owner sessions are not configured, the intake service remains unavailable (`None`) rather than falling back to caller-supplied identity. No Mission Control endpoint exposes the intake service. The host remains opt-in and dormant; no agents start.

## Tests

`tests/test_venture_asset_intake.py` covers authenticated Owner identity, approved-stage gating, required prototype/audit/approval evidence and default-unpublished registration. Tests are authored and remain unexecuted until the agreed final validation phase.

## Not implemented

No automatic asset creation, code generation, legal rights determination, reviewer assignment, publishing, customer contact, payments, deployment, paid spend or revenue collection.


## Ratified decision requirement for venture stages — 2026-11-28

The Venture Foundry stage transitions OWNER_DECISION, APPROVED_PILOT, REJECTED and PARKED require a canonical FGT-ratified governance docket. VentureStudioService verifies the Owner session and resolution through InstitutionalGovernanceEngine; VentureFoundry stores the docket ID and decision digest in its append-only venture_governance_decisions history. Technical stages remain evidence-gated but do not require a separate governance docket. The ratification itself grants no spend, runtime or deployment permission.
