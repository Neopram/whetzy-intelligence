# Trusted Reviewer & Artifact Authorship Authorities

**Status:** Implemented as explicit authority adapters; no live reviewer grant is preconfigured.  
**Budget/external effects:** EUR 0; no network, payment, publication or deployment.

## Reviewer authority

`OwnerGrantedReviewerAuthority` accepts a reviewer only when:
1. the presented session verifies against the runtime's current HMAC session authority;
2. the same agent has an active, append-only grant created using a verified Owner session;
3. the grant names explicit review categories, exact asset scopes, clearance and Owner decision evidence;
4. the grant has not been revoked.

Wildcard asset scopes are prohibited. Conflicting clearance grants fail closed. Revocation is append-only and takes effect on the next resolution. Runtime agent IDs, profile roles, XP, skills and self-asserted labels are not sufficient authority.

## Artifact authorship

`RuntimeArtifactAuthorshipAuthority` resolves an author only from a durable `runtime_runs` row whose artifact reference and SHA-256 both match the immutable product version. The returned evidence references identify the matching runtime runs. Missing, ambiguous or mismatched provenance fails closed. Artifacts not created by the WI runtime require a future separately trusted provenance adapter; they are not attributed by guesswork.

## Boundaries

- Owner grants reviewer authority, not release authority.
- Grant evidence is a reference to the Owner decision; the authorization itself is enforced by the authenticated Owner session and append-only grant record.
- These adapters prove only the authority/provenance represented by the WI runtime database. Production security still requires database access controls, host integrity, key custody and operational tests.
- Unit tests use fakes and are not production verification.
