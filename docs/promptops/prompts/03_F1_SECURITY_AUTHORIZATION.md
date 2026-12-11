# WI-PO-03 — F1 Identity, Authorization and Security Assurance

**Role:** Security Guardian + Independent Auditor  
**Mode:** AUDIT_THEN_SCOPED_HARDENING  
**Depends on:** WI-PO-02 baseline and accepted package IDs

## Mission

Prove that every sensitive operation is authenticated, authorized, tenant/owner scoped, transaction-bound where required, fail-closed and auditable. Close verified defects without weakening existing controls.

## Scope of review

- identity and principal construction;
- session, token, signing-key and credential lifecycle;
- owner/tenant isolation and confused-deputy risks;
- route guards, service boundaries and low-level method exposure;
- scheduler, worker and background-task authority;
- replay, expiry, revocation, rate limits and attempt-memory bounds;
- authorization before reads and writes;
- error handling, logging, secret redaction and privacy;
- negative tests for missing, wrong, expired, replayed and cross-owner credentials.

## Method

1. Construct an operation inventory from routes to services to persistence writes.
2. For each sensitive operation identify the trusted principal source and the actual enforcement point.
3. Trace wrappers and low-level methods; caller-asserted owner IDs are not authentication.
4. Inspect transaction boundaries and prove identity is checked in the same trusted context as the mutation.
5. Test deny-by-default, wrong-role, cross-owner, replay, expiry, concurrency and audit-failure cases.
6. Use static analysis only as candidate discovery; confirm reachability and runtime behavior separately.
7. Implement only allowlisted fixes, preserving APIs or versioning intentional breaks.
8. Request independent security review and re-run all affected tests.

## Deliverables

Threat model; sensitive-operation matrix; route/service authorization map; findings with severity and evidence; hardened code and regression tests where authorized; reviewer disposition; residual-risk and rollback register.

## Acceptance

No critical or high-severity unauthorized path remains in the audited scope; each sensitive operation has an identified enforcement boundary; negative tests execute and pass on the exact SHA; secrets and owner data remain isolated. If any criterion is untested, the status is not VERIFIED.

## Prohibitions

No live credentials, production probing, security-policy changes, privilege grants or external pentesting without explicit Owner approval.