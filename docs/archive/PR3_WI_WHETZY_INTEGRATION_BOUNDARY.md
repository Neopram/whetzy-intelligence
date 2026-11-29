> Historical source preserved from the original Headquarters branch (PR #3/#4). This document is retained for architectural provenance. The active runtime, Whetzy boundary and completion baseline are governed by the current PR #24 integration and WI 2.0 master transformation document. Do not treat this historical document as proof of production readiness.

# WI ↔ Whetzy — integration boundary contract (proposal)

Status: design-only · read-only-first · not connected
Repositories: WI and Whetzy remain independently deployable and independently authorized.

## Security invariants

- WI never impersonates the Whetzy owner and never stores or reuses an owner's browser session, personal access token, JWT, cookies, 2FA recovery codes or API key.
- A dedicated service principal is required. It has no interactive login and no wildcard scope.
- Default policy is deny. Missing identity, scope, purpose, freshness, target, rate budget or approval means deny.
- Department, agent name, reputation, skill rank, mentor status, model confidence and clearance labels are descriptive metadata, never grants.
- Read-only access is the first integration milestone. Write capabilities are not included in this contract.
- No production credentials are stored in the repository or demo.

## Proposed read-only scopes

- `whetzy.admin.overview.read`: aggregate health and module availability, excluding personal data.
- `whetzy.admin.contract.read`: schema/contract metadata and version.
- `whetzy.admin.audit.read`: only if separately approved; strict purpose, retention and privacy controls.
- `whetzy.content.catalog.read`: published catalog metadata only, no student submissions or private drafts.
- `whetzy.release.status.read`: release metadata and test status.

Each scope must be mapped to an exact endpoint, response schema, data classification, allowed fields, rate limit, retention and owner.

## Request envelope

Every future request should include:
- service identity and key ID;
- requested scope and exact endpoint;
- purpose and correlation ID;
- issued-at, expiry and nonce;
- bounded rate/quota;
- policy version.

The server independently authenticates and authorizes every request. Client-side checks are UX only.

## Write proposal envelope (future, disabled)

Any future mutation must first exist as a proposal containing:
- exact operation, resource identifier and expected version;
- reason, impact, reversible/irreversible classification;
- dry-run result and before/after diff;
- requesting agent/service identity;
- explicit owner approval bound to the proposal hash;
- short expiry, one-time nonce and operation quota.

Approval of one proposal does not authorize similar operations. The execution service rechecks policy and revocation immediately before commit. No agent can approve its own proposal.

## Audit events

Record request, decision, denial reason, approver, execution result, correlation ID, timestamps, policy version and hashes. Do not copy unnecessary student data, credentials, or raw sensitive payloads into WI. Apply retention and deletion requirements to personal data; append-only application records are not claimed to be cryptographically immutable unless the storage layer proves it.

## Rollout gates

1. Threat model and endpoint inventory.
2. Dedicated service identity in non-production.
3. Read-only contract tests and deny-by-default authorization tests.
4. Staging E2E and owner review.
5. Explicit approval before any production connectivity.
6. Write capabilities remain disabled until a separate reviewed proposal and authorization.

This document is a proposal, not evidence that a Whetzy integration exists.
