# WI ↔ Whetzy Boundary and Connector Reality Audit — Batch 08

**Date:** 2026-11-26  
**Code baseline:** PR #14 implementation branch at `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Scope:** WI repository only. The separate Whetzy repository, production environment and credentials were not accessed.

## 1. What is implemented

### Whetzy governance gateway
`src/wi/whetzy_gateway.py` implements a fail-closed authorization primitive:
- fixed target repository `Neopram/whetzy`;
- immutable 40-character commit SHA required;
- only `github.repository.metadata` and `github.repository.source`;
- only `github_read_only` environment;
- data class limited to public/internal;
- exact agent/repository/ref/resource/environment/purpose/data-class binding;
- expiry capped at 24 hours and quota capped at 1,000;
- owner administration requires an authenticated FGT session;
- runtime read requires a verified runtime agent session;
- request replay and quota checks are enforced;
- old unbound grants are invalidated by policy-version checks.

### GitHub source reader
`src/wi/whetzy_github_reader.py` implements a narrow reader:
- repository fixed to `Neopram/whetzy`;
- paths restricted to `backend/app/` and `frontend/src/`;
- fixed suffix allowlist; tests, docs, infra, workflows and secret-bearing paths are not part of the current read scope;
- branch/tag refs are denied; immutable commit SHA required;
- 256 KiB source cap (512 KiB transport cap);
- no redirects for credential-bearing requests;
- credential envelope requires exact repository and `contents:read` + `metadata:read`;
- credential expiry bounded to 30 days;
- secret and personal-data patterns are quarantined;
- source content is returned as untrusted external data and model ingestion is not allowed.

### Stewardship proposals
`src/wi/whetzy_stewardship.py` implements a local proposal lifecycle from PROPOSED through evidence review, specification, sandbox validation, independent review, Owner decision, implementation proposal and release review. It does not write to Whetzy, publish, merge, change paywalls or deploy.

### Honest integration status
`src/wi/whetzy_integration_status.py` reports:
- gateway available vs reader injected;
- observed source-read ledger event;
- current connectivity always unverified;
- live Whetzy data/business metrics/active agents not inferred;
- effective autonomy level 1 / observer-only;
- write, production, financial and model-ingestion access disabled.

This is consistent with the user's read-only-first mandate.

## 2. WHT-01 — Historical finding CLOSED in merged PR #44 (2026-11-30)

**Original evidence (superseded):** the pre-PR #44 implementation treated `reason_ref` as an opaque approval reference.

**Current source reality:** merged PR #44 (`4231a6d`) now requires a live FGT Owner session verified in the same SQLite transaction that creates the grant and appends the approval event. The grant stores that EventLedger event ID and a SHA-256 digest binding the exact principal, repository, immutable commit, resource, operation, environment, purpose, data class, expiry, quota, Owner, rationale reference and policy version. Every authorization resolves and validates the referenced event and digest before recording a request or incrementing quota. `reason_ref` is supporting rationale only; it is not the authority.

**Residual limitation:** the gateway verifies the referenced event and its immediate predecessor link; it does not perform a full historical EventLedger scan or claim tamper-proof storage against a database administrator. Regression tests are authored but not executed, so WHT-01 is source-remediated, not independently accepted.

## 3. WHT-02 — Gateway state transitions and ledger append are not atomic

**Evidence:**
- `create_read_grant` commits the grant row, then appends the ledger event separately; on append failure it disables the grant in a second transaction.
- `revoke_read_grant` commits the revoked state, then appends the event separately.
- `authorize_read` commits request/quota use before appending the authorization event.

**Reality:** these paths are fail-closed with respect to access: failed grant-creation audit disables the grant; failed revoke audit leaves it revoked; failed authorization audit prevents the caller from receiving a successful authorization result. However, the domain row/quota and append-only ledger can diverge after an audit failure. Revocation can succeed without its expected ledger event; failed authorization can consume quota without a corresponding event.

**Closure:** use a shared database transaction for gateway state and event-ledger append if both stores can share the same SQLite database/connection, or implement a transactional outbox/reconciliation record. Add failure-injection tests for grant, revoke and authorize paths. Preserve fail-closed access behavior while making audit state reconcilable.

## 4. WHT-03 — Credential permissions are trusted from an injected envelope, not independently attested

**Evidence:** `GitHubRESTContentsClient` accepts a `GitHubTokenProvider` protocol and trusts the returned `GitHubReadOnlyCredential.permissions` and repository fields. No concrete token-provider implementation is present in the inspected source. RuntimeHost accepts an optional injected `whetzy_github_client`.

**Reality:** the reader verifies that the injected credential envelope claims exactly `contents:read` and `metadata:read`; it does not query GitHub to independently prove the actual token permissions or token identity. The interface is a contract, not an active credential integration.

**Closure:** implement a secret-manager-backed provider that can attest token provenance and configured fine-grained permissions, validate repository binding and expiry, never expose token material, and provide rotation/revocation. Add an authorized staging read test using a dedicated minimum-scope service principal before calling the connector connected.

## 5. WHT-04 — Reader is not wired to a Mission Control route or live client

**Evidence:**
- `build_runtime_host` constructs the reader only when both the gateway and `whetzy_github_client` are injected.
- Mission Control's runtime preparation call does not inject a Whetzy GitHub client.
- The inspected Mission Control handler exposes Whetzy status and stewardship projections but no route calling `read_source_file`.
- `tests/test_whetzy_integration_status.py` explicitly distinguishes a gateway without reader (authorization only) from an injected reader (still not verified connectivity).

**Reality:** gateway and adapter classes exist and are tested with fake clients. No end-to-end Mission Control → Owner approval → runtime principal → GitHub client → exact commit read → quarantine/audit workflow is operational.

**Closure:** keep the connector unconnected. If later authorized, add a dedicated Owner-invoked read endpoint, bind all scope and purpose fields server-side, inject the approved client through a secret manager, return only sanitized metadata/content reference, quarantine raw content, and test with a synthetic staging repository. Never enable broad repository browsing.

## 6. WHT-05 — Manifest advertises draft-write scope unsupported by the gateway

`config/whetzy_integration_manifest.json` includes `improvement_proposals:draft_write` in allowed scopes while disabled. The gateway's actual allowlist is read-only GitHub metadata/source. The local stewardship proposal service is not the same as a Whetzy API draft-write permission.

**Closure:** choose one explicit meaning:
- local WI-only proposal records: label them local and remove the Whetzy remote `draft_write` scope; or
- remote Whetzy proposal drafts: define a separate exact API contract, endpoint, principal, payload, approval, audit and staging test.
Do not implement remote writes merely to make the manifest and code agree. The read-only-first boundary remains authoritative.

## 7. WHT-06 — Stewardship service is a local record primitive, not a connected write path

`WhetzyStewardship.create` accepts proposal metadata and a `created_by` identity string; the local service itself does not verify a session. No Whetzy repository write or production route is exposed by this service in the inspected Mission Control handler. Its current role is a local proposal record. Any future API wrapper must authenticate FGT/agent sessions and derive actor identity server-side rather than trusting `created_by`.

## 8. Required acceptance sequence — refreshed after PRs #43–#45

1. **Closed in source:** reconcile manifest scopes with the actual gateway allowlist (PR #43).
2. **Closed in source:** bind each FGT read grant to exact-scope Owner EventLedger evidence and make grant/authorize/revoke audit transitions transactional or recoverable (PR #44). Full exact-SHA tests and independent review remain outstanding.
3. **Implemented in source, not configured:** least-privilege GitHub App token provider and isolated Windows DPAPI vault (PR #45). No App, installation, key or token configured.
4. **Open P0:** add a dedicated Owner-invoked Mission Control read endpoint; bind scope/purpose server-side, quarantine raw content and return only sanitized output.
5. **Open P0:** create a synthetic staging repository/tenant and record a real read, audit, revocation and no-write proof after explicit Owner setup.
6. Verify path allowlist, immutable ref, redirect/SSRF, secret/PII and prompt-injection quarantine, audit failure and revocation on exact SHA.
7. Preserve level 1 observer-only until the full chain is independently verified and FGT separately grants any higher level.

## 9. Status — current source disposition at main `d9b7c07`

- `Whetzy gateway source: IMPLEMENTED_POLICY_V2_OWNER_APPROVAL_BOUND_AND_TRANSACTIONALLY_AUDITED`
- `GitHub reader source: IMPLEMENTED_FOUNDATION`
- `Fake-client tests: PRESENT_NOT_EXECUTED`
- `Concrete GitHub App credential provider: IMPLEMENTED_SOURCE_NOT_CONFIGURED`
- `Windows DPAPI credential vault: IMPLEMENTED_SOURCE_NOT_CONFIGURED`
- `Mission Control end-to-end read route: NOT_IMPLEMENTED`
- `Synthetic staging read: NOT_EXECUTED`
- `Remote proposal draft-write: NOT_IMPLEMENTED; explicitly deferred`
- `Whetzy production connection: DISABLED / NOT_CONNECTED`
- `Effective autonomy: LEVEL 1 / OBSERVER_ONLY`

Source-level closure of WHT-01/WHT-02 and implementation of WHT-03 do not imply external connection, executed tests or production acceptance.

No Whetzy repository access, code write, credential, production API, staging test, merge or deployment occurred in this audit.


## 10. WHT-05 disposition update — 2026-11-30

The manifest discrepancy identified in this audit has been reconciled in the current integration branch:

- Manifest/schema contract version is now `1.1.0`.
- `allowed_scopes` contains only `github.repository.metadata:read` and `github.repository.source:read`, exactly matching `WhetzyGovernanceGateway.ALLOWED_RESOURCES` with operation `read`.
- Proposed future product/curriculum/aggregate/quality/release/redacted-admin reads are moved to `future_scopes`; they are not current grants.
- `improvement_proposals:draft_write` is moved to `deferred_mutation_scopes`. No remote proposal write route or gateway permission is implied.
- `enabled` remains `false`; no connection, grant, credential or staging action is enabled.
- Configuration regressions now assert that manifest scopes exactly match the gateway allowlist, remain disjoint from future/forbidden scopes, and preserve the deferred mutation boundary.

This supersedes only the WHT-05 manifest mismatch. At this historical checkpoint WHT-01 and WHT-02 were still open; their source remediation is recorded in section 11 and merged by PR #44. WHT-03, WHT-04 and WHT-06 remained open at this checkpoint. The tests were authored but not executed; no PASS was claimed.


## 11. WHT-01/WHT-02 disposition — Owner grant evidence and transaction consistency — 2026-11-30

The read gateway was upgraded to policy version `whetzy-read-v2`:

- `create_read_grant` requires a live FGT Owner session verified inside the same SQLite transaction that inserts the grant and appends `whetzy.read_grant_created`.
- The returned EventLedger event ID is persisted as `owner_approval_event_id`; a SHA-256 digest binds the exact grant identity, repository, immutable commit, resource, read operation, environment, purpose, data class, quota, expiry, Owner identity, rationale reference and policy version.
- `reason_ref` is now explicitly supporting rationale, not proof of approval. The authoritative approval evidence is the Owner-authenticated EventLedger event ID plus the exact-scope digest.
- Each `authorize_read` rechecks the persisted grant and resolves the referenced ledger event in the same transaction before recording a request or incrementing quota. It checks Owner actor identity, event type/domain/aggregate/correlation, exact payload equality, digest, event hash and immediate predecessor link.
- The grant table migration adds `owner_approval_event_id` and `approval_digest`. Existing/legacy rows receive unbound defaults and are denied; policy version v2 also invalidates v1 grants. They must be recreated through an authenticated Owner action.
- Revoke remains fail-closed: the disabled grant and its pending audit outbox intent commit together when direct audit append fails.
- Authorization request, quota increment and `whetzy.read_authorized` ledger append share one database transaction.

Regression tests added for exact event/digest binding, missing approval event, digest tampering, event payload tampering, migration compatibility and transaction rollback. The test that previously referenced an undefined `self.root` in the split-database case now uses the test's temporary directory.

**Verification:** tests authored, NOT EXECUTED. Exact-SHA tests and independent review remain outstanding. This is local authorization-gateway hardening only: it does not configure credentials, expose a Mission Control read route, access Whetzy, create a staging tenant or connect the external repository.

**Disposition at this historical checkpoint:** WHT-01 and WHT-02 had source-level remediation on a review branch. PR #44 subsequently merged that remediation into main as `4231a6d`; source-level closure is integrated, but exact-SHA test execution and independent security review remain required before acceptance. WHT-03, WHT-04 and WHT-06 remained open at this checkpoint.


Additional negative regressions now also reject approval-event ID substitution between two grants and direct tampering of the referenced event hash. The verifier checks the referenced event and its immediate predecessor link; this is not a full historical EventLedger scan or a claim of tamper-proof storage against a database administrator.


## 12. WHT-03 implementation update — GitHub App token provider and isolated DPAPI vault — 2026-11-30

Source-level implementation now exists on a separate review branch:

- `GitHubAppInstallationTokenProvider` signs a short-lived RS256 JWT with a private key read by reference from a named secret vault. The App client ID is the JWT issuer.
- It requests an installation token only for repository name `whetzy` and only `contents:read` plus `metadata:read`, using the pinned GitHub REST API version `2026-03-10`.
- It accepts a credential only when GitHub's response confirms the exact `Neopram/whetzy` repository, exact permissions, a non-empty bounded token and an expiry within the one-hour token window. No fixed 40-character token assumption is used.
- Tokens are cached in memory only, refreshed near expiry, and never written to disk by this provider.
- `WindowsDPAPICredentialVault` is separate from the existing runtime-signing-key store and uses a distinct DPAPI purpose/entropy domain. The local import scripts validate an unencrypted RSA PEM, encrypt it into the current-user vault, verify read-back without printing the key, and restrict the vault directory/file ACLs.
- `build_runtime_host` supports explicit provider injection and a separate explicit GitHub App profile opt-in. The profile loader returns no provider when disabled; an enabled profile must be `READY_TO_CONNECT`, match the exact repository and read-only permissions, and run on Windows DPAPI. Constructing the provider makes no network call.
- `config/whetzy_github_app.json` remains `enabled=false`, `NOT_CONFIGURED`, with null App client/installation identifiers.

The provider's request contract follows GitHub's documented installation token endpoint: repository and permissions can be narrowed in the request, installation tokens last one hour, and the current documented API version is `2026-03-10`. GitHub's 2026 rollout includes stateless `ghs_APPID_JWT` installation tokens, so the reader intentionally does not assume a 40-character format.

**Still open:** no GitHub App has been created or installed; no private key has been provided/imported; no installation ID is configured; no token has been issued; no Whetzy source-read route exists in Mission Control; no synthetic staging read has occurred. Provider revocation/rotation workflow and a dedicated Owner-invoked read endpoint remain later integration work.

**Verification:** provider, vault and runtime-injection regression tests are authored, NOT EXECUTED. No Whetzy credential or data was accessed. This is a prepared provider implementation, not a connected integration.


## 13. WHT-03 credential provider continuation — 2026-11-30

The dedicated GitHub App provider implementation now also includes:
- explicit in-memory cache invalidation for Owner-controlled key rotation;
- a strict profile loader that checks the exact token request, the 120-second clock-skew tolerance, current-user DPAPI purpose, and that the vault path resolves outside the repository;
- an explicit RuntimeHost opt-in flag; merely setting the local profile cannot cause provider construction;
- source PEM ACL restriction before import, plus the DPAPI vault directory/file ACLs;
- regression cases for missing vault secrets, cache invalidation, disabled profiles and rejection of extra/write permissions.

GitHub App configuration remains disabled and NOT_CONFIGURED in the repository. No token, App, installation, key or live connection exists. WHT-04 remains open because Mission Control does not yet expose a dedicated Owner-invoked source-read path. WHT-03 is implemented in source but not externally configured, connected or independently verified.


## 14. WHT-03 — GitHub App credential provider merged, still disconnected — 2026-11-30

PR #45, `feat(whetzy): add disabled GitHub App read-only credential provider`, was merged into main as `fb911f835606c5fb243af73c59e73a2acfe83dab`.

The current source now contains:
- `GitHubAppInstallationTokenProvider` using an App JWT signed with RS256 and the App client ID as issuer.
- Installation-token request downscoped to the single `whetzy` repository and exactly `contents:read` plus `metadata:read`.
- Response validation for repository identity, exact permission map, bounded token and one-hour expiry with 120-second clock-skew tolerance; no fixed token-length assumption.
- In-memory token cache, explicit cache invalidation and no token persistence.
- A separate Windows current-user DPAPI named-secret vault and local import tools that validate RSA private-key material, restrict source/vault ACLs and never print/commit key material.
- Explicit RuntimeHost opt-in and profile checks; the provider is not auto-created or invoked by default.

**Current App profile remains disabled:** `enabled=false`, `status=NOT_CONFIGURED`, null App Client ID and null installation ID. No App/installation/PEM/token was created or configured. No Whetzy source read or staging connection took place.

**WHT-03 disposition:** provider source implementation integrated, but external credential configuration and connectivity are NOT CONFIGURED / NOT CONNECTED. WHT-04 remains OPEN: no dedicated Owner-invoked Mission Control read route exists; a synthetic staging read, quarantine and read-audit end-to-end proof are still missing.

**Verification:** tests are AUTHORED / NOT EXECUTED. Actions run `46322339507` for the PR head and `46322420282` for merged main both failed before any step with `runner_id=0`, blank runner name and empty steps. No test PASS is claimed.

## 15. Exact-main status after PRs #43–#46 — 2026-11-30

The historical findings in sections 2–14 are retained as audit history, but the current disposition is:

| Finding | Current disposition at main `d9b7c07` | Remaining evidence |
|---|---|---|
| WHT-01 — Owner approval reference | Source-remediated and integrated by PR #44; exact-scope Owner EventLedger event ID + digest | Exact-SHA tests and independent security review not executed |
| WHT-02 — gateway/audit transaction consistency | Source-remediated and integrated by PR #44 using shared transactions and revocation audit outbox | Failure-injection tests and independent review not executed |
| WHT-03 — concrete token provider | Source implementation integrated by PR #45; one-repository, read-only GitHub App provider + Windows DPAPI vault | App/installation/PEM/token not configured; no external connectivity proof |
| WHT-04 — Mission Control read route | OPEN | Owner-invoked, server-scoped read route; sanitized output; quarantine and audit E2E |
| WHT-05 — manifest scope mismatch | Source-remediated by PR #43 | Exact-SHA tests not executed |
| WHT-06 — local stewardship actor binding | OPEN for any future API wrapper | Current service remains a local proposal primitive; wrapper must derive actor from authenticated session |

No Whetzy repository or customer data was accessed in these changes. The connector remains disabled/disconnected at autonomy level 1. No source write, deployment, provider invocation, staging read, wallet or financial action is authorized by this audit.
