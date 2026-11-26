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
