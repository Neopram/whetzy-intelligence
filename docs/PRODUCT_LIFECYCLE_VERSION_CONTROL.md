# Product Lifecycle & Version Control

**Status:** Implemented as an Owner-gated, append-only version metadata catalogue. Tests authored, not executed. No artifact is created or changed by this service.

## Scope

Records an already-existing product artifact against an approved institutional asset and an existing development plan. Each version binds to the asset registry version, development plan ID, artifact reference and SHA-256 digest. Metadata includes changelog, dependency references, license status/evidence, provenance references and rollback reference.

## Admission

- Live OwnerSessionAuthority session matching configured Owner.
- Asset must be Owner-owned and in `APPROVED` state.
- Network, publication and deployment permissions must explicitly be false.
- Development plan must be Owner-readable, belong to the same asset and remain `PLANNED` with execution `NOT_AUTHORIZED`.
- Product version uses MAJOR.MINOR.PATCH with optional prerelease and monotonically increasing numeric core.
- Artifact reference, lowercase SHA-256, changelog, dependencies, license evidence, provenance and rollback references are mandatory and bounded.
- No claim is made that the digest has been independently recomputed from artifact bytes; the artifact store is not opened by this metadata service.

## Immutability and verification

Version rows and events are protected by SQLite triggers against update/delete. Canonical metadata and event payloads receive SHA-256 digests. Owner-only read/list/verification methods are provided.

## Release boundary

Every version is recorded as `RECORDED_NOT_RELEASE_APPROVED`; publication, deployment and distribution remain false. This is not a release approval, license opinion, legal title determination, artifact malware scan or independent quality review.

## Explicit non-capabilities

No source generation, file writes, repository changes, code execution, dependency installation, network access, reviewer assignment, publishing, deployment, distribution, customer contact, payment setup or external spend.
