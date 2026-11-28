# Founder-Gated Release Readiness

**Status:** Implemented as a separate Owner approval record; not a publication or deployment capability.  
**Wave mapping:** W6/W9/W11; cross-cutting rights, assurance and governance.  
**External effects:** None.

## Gate

A release approval requires:
- a currently authenticated Owner session for the configured Owner;
- an independent QA case whose four distinct categories (FUNCTIONAL, TECHNICAL, SECURITY, LICENSE) are all APPROVED;
- exact match between review case, product version and artifact SHA-256;
- successful content-addressed artifact retrieval/integrity check;
- explicit chain-of-title and rights evidence references;
- a complete release manifest with package/dependency hashes, build provenance, rollback and release notes.

The approval is immutable and version-bound. Duplicate approval for the same version is rejected by a unique constraint.

## Result and non-goals

The only resulting status is `OWNER_RELEASE_APPROVED_NOT_PUBLISHED`. This does not upload, list, publish, deploy, advertise, distribute, contact customers, create a payment account, charge a buyer or transfer funds. A separate future distribution authorization and execution adapter is required. No release is automatically approved by agent reputation, QA status alone or a simulation.


## Institutional governance prerequisite — 2026-11-28

A new product release approval must reference a canonical FGT-ratified governance docket. ReleaseReadinessService independently resolves that docket through InstitutionalGovernanceEngine and stores the docket ID and decision digest beside artifact, QA, rights and release-manifest evidence. The approval remains NOT_PUBLISHED; a separate publication/deployment decision and Owner authorization are still required. Existing approval rows are preserved by additive nullable-column migration; all new approvals must include the verified governance proof.


## Ratification freshness and atomic consumption — 2026-11-28

Every new approval now consumes a fresh FGT ratification proof. The default policy is 30 days, with a 60-second maximum future-skew tolerance and an inclusive expiry boundary. Legacy approvals remain readable, but a legacy docket without a recorded Owner ratification timestamp cannot be reused as a new approval proof.

The exact version and canonical manifest digest are verified inside the same SQLite BEGIN IMMEDIATE transaction that inserts the append-only release approval. This serializes the approval against a concurrent permanent Owner invalidation in the shared WI database. The governance proof remains an approval prerequisite only: the resulting state is OWNER_RELEASE_APPROVED_NOT_PUBLISHED and does not publish or deploy.

Tests for expiry, migration and atomic proof consumption are authored but NOT EXECUTED. See docs/WI_GOVERNANCE_RATIFICATION_FRESHNESS_2026-11-28.md and acceptance control GOV-13.
