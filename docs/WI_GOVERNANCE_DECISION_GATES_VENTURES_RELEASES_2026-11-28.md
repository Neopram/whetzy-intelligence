# WI Governance Decision Gates — Ventures and Product Releases — 2026-11-28

**Status:** implementation integrated; exact-SHA testing and independent review remain pending.  
**Owner:** FGT.  
**Control:** master acceptance G6-16.

## 1. Decision principle

A vote is deliberative evidence, not execution authority. A sensitive venture-stage transition or product release approval must consume a canonical resolution that is:
1. created within InstitutionalGovernanceEngine;
2. closed through its policy-driven quorum and vote rules;
3. explicitly ratified by an authenticated FGT Owner session;
4. represented by a stable docket ID and 64-character decision digest.

A draft, a convened docket, a vote count, an unratified resolution, a rejected decision or an arbitrary text reference cannot satisfy the gate.

## 2. Canonical verification

InstitutionalGovernanceEngine.require_owner_ratified_resolution(owner_token, docket_id) verifies the FGT session and resolves the docket's canonical resolution. It returns the docket ID, decision digest, Owner decision, rationale reference, resolution state and timestamp only when:
- outcome is RATIFIED;
- owner_decision is RATIFY;
- decision digest exists and is well-formed.

The proof is read-only. It does not create an AgentPrincipal, action grant, budget reservation, payment or deployment authorization.

## 3. Venture Foundry gate

VentureStudioService is wired to the same InstitutionalGovernanceEngine instance provisioned by RuntimeHost.

Technical pipeline steps may progress with their own evidence:
- EVIDENCE_DOSSIER
- VALIDATION_DESIGNED
- SANDBOX_PROTOTYPE
- INDEPENDENT_REVIEW

Sensitive decisions require a separate ratified docket:
- OWNER_DECISION
- APPROVED_PILOT
- REJECTED
- PARKED

VentureFoundry persists each sensitive transition in venture_governance_decisions with:
- venture ID and from/to stages;
- governance docket ID and decision digest;
- transition evidence reference;
- actor and timestamp.

The table has no-update/no-delete triggers and a unique venture/stage and docket binding. A transition cannot be accepted by supplying a free-form decision reference alone. APPROVED_PILOT remains Owner-only and remains constrained by the zero-budget cost ceiling.

## 4. Product release gate

ReleaseReadinessService also receives the canonical governance verifier from RuntimeHost. New release approvals require a FGT-ratified governance docket and persist its ID/digest beside:
- asset/version;
- artifact reference and SHA-256;
- independent QA review case;
- rights evidence;
- canonical release manifest and digest;
- Owner session identity and approval time.

The database migration adds governance_docket_id and governance_decision_digest to existing approval tables only when absent. Existing historical approvals remain readable with NULL governance fields; no new approval may omit the ratification proof. Approval remains APPROVED_NOT_PUBLISHED; a separate publication/deployment decision and FGT authorization remain mandatory.

## 5. Mission Control user flows

- Venture stage transition form accepts an optional governance docket ID. It is required by the service for sensitive decisions; early technical stages may send null.
- Product release approval form requires the governance docket ID.
- The backend re-verifies the docket and digest; the browser cannot assert that a docket is ratified.
- Both flows continue to require their existing technical, QA, rights, budget and FGT session controls.

## 6. Tests authored, not executed

- tests/test_institutional_governance.py covers the FGT ratification proof helper.
- tests/test_venture.py covers required proof, persisted stage/docket/digest history and append-only triggers.
- tests/test_venture_studio.py covers the owner-session wrapper, early technical stages and denial of an unratified decision.
- tests/test_release_readiness.py covers missing/unratified proof, proof persistence and legacy approval-table migration.
- Mission Control UI payloads include the governance docket field; exact HTTP/browser coverage remains pending.

All tests are reserved for the final clean local verification pass requested by FGT.

## 7. Remaining acceptance boundary

G6-16 is IN_PROGRESS, not PASS. Still required:
- execute Python unit/HTTP suite on the exact final local SHA;
- exercise migration from an actual copied pre-change database and verify rollback/recovery;
- fault-injection/concurrency review of duplicate docket consumption and competing venture transitions;
- independently review Owner-session binding, digest provenance and audit-chain behavior;
- browser E2E for Venture Studio transition and product-release approval;
- verify no decision proof grants runtime privileges, external spending, customer outreach or deployment by itself.

No legal approval, commercial customer, revenue, spend or production publication is inferred from this implementation.



## 8. Exact target binding and anti-reuse

The ratification verifier accepts required evidence bindings and checks them against the canonical docket's evidence_refs before returning a proof.

Required evidence references:
- Venture transition: `venture:<venture_id>`, `venture-stage:<target_stage>` and `venture-decision-evidence:<exact_evidence_ref>`.
- Product release: `release-version:<version_id>` and `release-manifest-sha256:<manifest_sha256>`.

The Venture Foundry decision table has unique venture/stage and docket constraints plus append-only triggers. The Release Readiness approval table adds a partial unique index on non-null governance docket IDs. A generic ratified docket cannot be reused unless it explicitly binds the exact target evidence required by the service; each release docket can be consumed only once in the release approval registry.


## Release-readiness target binding correction — 2026-11-28

A source review found that ReleaseReadinessService verified that a docket was ratified but did not pass the exact release version and computed manifest digest into the governance verifier. This contradicted the documented G6-16 contract and the existing fake governance test contract.

Correction on the canonical integration branch:
- Compute the canonical manifest digest before governance verification.
- Require exact evidence bindings release-version:<version_id> and release-manifest-sha256:<manifest_sha256>.
- Validate the returned proof's docket ID, RATIFIED/RATIFY decision, exact sorted binding set and SHA-256 decision digest before persisting.
- Retain the unique docket index and unique release-version constraint; translate duplicate consumption into ReleaseReadinessError while retaining append-only rows.
- Strengthen fake governance tests to reject missing/incorrect target binding and add a negative test for a mismatched version/manifest proof.

Tests are authored but deliberately not executed in this session. This change is part of PR #25 and is not release acceptance.


## 9. Ratification freshness and atomic consumption — 2026-11-28

The previous sections describe the target-binding contract; the following is the current implementation state.

- FGT RATIFY time is stored separately in governance_resolutions.owner_ratified_at. The configured default maximum age is 2,592,000 seconds (30 days), with a 60-second future-skew tolerance and an inclusive exact-expiry boundary.
- Missing/malformed timestamps and materially future or expired proofs fail closed. Legacy rows without owner_ratified_at are not grandfathered; they require a new FGT ratification.
- FGT can permanently invalidate a docket through an evidence-backed, append-only invalidation record. The invalidation event is appended to EventLedger in the same transaction.
- InstitutionalGovernanceEngine can validate a proof using a caller-owned SQLite connection. VentureFoundry validates FGT identity and current target-bound proof under the same BEGIN IMMEDIATE transaction that records the stage transition and EventLedger event.
- ReleaseReadinessService verifies the exact version/manifest-bound proof after opening its approval transaction and before inserting the immutable approval.
- The authenticated VentureStudio façade passes the Owner token to VentureFoundry; the persistence service independently revalidates the token and proof. RuntimeHost injects the shared governance engine and OwnerSessionAuthority.

This prevents invalidation from racing between proof verification and the new venture/release record when both operations use the canonical shared WI database. A committed approval is not retroactively revoked.

Acceptance GOV-13 remains IN_PROGRESS. Tests are authored, NOT EXECUTED. Exact-SHA tests, real legacy-database migration, SQLite lock/concurrency/rollback testing, HTTP/browser coverage, invalidation route decision and independent security review remain open.


## 10. Decision evidence binding refinement

Venture decision dockets must now bind three exact references: the venture ID, the target stage and the exact decision evidence reference (namespaced as venture-decision-evidence:<evidence_ref>). VentureStudio rejects missing decision evidence before lookup, and VentureFoundry independently verifies all three inside the stage transaction. Tests are authored, NOT EXECUTED.
