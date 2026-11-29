# ResearchIntelligence caller and review authorization boundary — 2026-11-29

**Scope:** static source inspection of ResearchIntelligence, its tests and Mission Control route.  
**Status:** partial GDI-00B crosswalk; no claim of repository-wide caller completeness.

## Executive finding

ResearchIntelligence has transaction-bound authenticated facades for evidence review and claim promotion, but its intake and legacy review methods accept free-form actor/reviewer strings. Those strings are persisted as attribution and ledger metadata; they do not prove that the caller is the named principal.

The service must not be exposed as an agent/worker capability until a bounded research-intake principal and adapter are identified. No generic service principal was invented in this tranche.

## Method classification

| Method | Identity / authorization behavior | Disposition |
|---|---|---|
| `register_source(... registered_by)` | Persists caller-provided string; no authentication | Trusted intake only |
| `create_claim(... created_by)` | Persists caller-provided string; no authentication | Trusted intake only |
| `add_evidence(... reviewer_id)` | Persists caller-provided string as submitter attribution; no authentication | Trusted intake only |
| `review_evidence(... reviewer_id)` | Rejects self-review and enforces PENDING transition, but reviewer ID is caller-supplied | Legacy internal primitive; not an authenticated reviewer decision |
| `review_evidence_authenticated(... reviewer_session)` | Requires reviewer authority and verifies live claim-scoped RESEARCH grant in the same write transaction; rejects submitter self-review | Authenticated review facade |
| `assess_claim(claim_id)` | Deterministic two-independent-publisher-group rules; actor is fixed `research-assessor/rules-v1` | Automated assessment, not human reviewer identity |
| `promote_claim(... owner_id, independent_reviewer_id)` | Compares supplied Owner ID with configured ID; calls deterministic assessment separately; reviewer ID is not verified | Legacy ID-based trusted-internal primitive; do not expose |
| `promote_claim_authenticated(... owner_token, reviewer_session)` | Requires persistent OwnerSessionAuthority and claim-scoped reviewer authority; verifies both on same write connection, recomputes evidence eligibility, rejects reused promotion and reviewer participation | Authenticated promotion facade |
| `summary_authenticated(owner_token)` | Verifies Owner in the read transaction | Mission Control Owner read facade |
| `summary()`, `get_source()`, `get_claim()` | No service-level authentication | Internal only |

## Mission Control route finding

The inspected Mission Control ResearchIntelligence route exposes `summary_authenticated(owner_token=...)`. No source, claim, evidence, review or promotion write route was found in the inspected Mission Control handler.

This is a scoped route inspection. It does not prove that no script, internal caller, test helper or future adapter invokes the raw service methods.

## Important distinctions

- Evidence submitter/reviewer identifiers are stored as caller-provided attribution unless the authenticated reviewer facade is used.
- Self-review prevention based on comparing two supplied strings is a useful domain invariant, but it does not authenticate either person.
- The deterministic assessor is a rules engine. Its fixed actor label must not be interpreted as a human or agent principal.
- The authenticated promotion facade has a materially stronger contract than the legacy method: it checks live Owner and reviewer sessions, current claim evidence and promotion uniqueness in one transaction.
- ResearchIntelligence records metadata and evidence hashes; it does not fetch URLs. No automatic memory ingestion is enabled by the service summary.

## Changes in this tranche

- Clarified the module security contract and method docstrings in `src/wi/research_intelligence.py`.
- Explicitly marked source/claim/evidence intake attribution, legacy reviewer IDs, deterministic assessment and legacy ID-based promotion as non-authenticating.
- Marked raw summary as internal-only.
- No runtime behavior, schema, migration, database, route, provider or intake adapter changed.

## Required next work

1. Trace every repository caller of the intake, legacy review and promotion methods; identify the real execution boundary and owning service.
2. Define a bounded intake principal only after the actual consumer is known, with department/scope, allowed methods, source limits, revocation and same-transaction identity verification.
3. Keep the authenticated reviewer facade claim-scoped; add negative tests for expired/revoked grants, wrong claim scope, submitter self-review and cross-database authority.
4. Decide whether raw source/claim reads have any non-Owner consumer. Do not expose them by assumption.
5. Reconcile ResearchIntelligence source IDs and claim/evidence references with KnowledgeStore and InstitutionalGraph without creating duplicate canonical entities or silently merging different rights/provenance semantics.
6. Run the exact-SHA tests and repository-wide caller inventory only during the authorized local verification phase.

## Verification and safety

- Static source inspection and documentation only. No tests, scripts, AST inventory or Actions were executed.
- No test-pass claim is made.
- No worker, provider, runtime, paid service, external ingestion, financial operation, deployment or merge was activated.
- Whetzy remains untouched and isolated.
- GDI-00B remains IN PROGRESS; no universal gateway or external research-intake capability is authorized by this report.


## Real-authority composition and regression coverage — 2026-11-29

A further integration tranche now records and exercises the intended production composition at source level, without activating the runtime:

- RuntimeHost constructs the existing OwnerGrantedReviewerAuthority with the canonical OwnerSessionAuthority and SessionAuthority over the RuntimeHost database.
- Mission Control.attach_runtime_host() checks the exact canonical Owner authority, runtime session authority, owner identity and shared database before attaching the reviewer authority to the existing ResearchIntelligence instance.
- tests/test_mission_control.py now contains a real-object composition regression for this attachment, including the shared database/session objects and the dormant PREPARED_NOT_STARTED state.
- tests/test_research_intelligence.py now contains four real-authority integration regressions. They compose the production Owner, runtime and reviewer authority implementations with ResearchIntelligence and EventLedger; cover evidence review, promotion, canonical EventLedger actor attribution, and denial/no-mutation after reviewer-grant, Owner-session or runtime-session revocation.

These are authored regression tests, not execution evidence. They do not prove worker or agent tool reachability, and they do not activate any worker. The inspected Mission Control application still exposes only the authenticated ResearchIntelligence summary; no source/claim/evidence intake, review or promotion HTTP route was added. Raw intake methods that accept caller-supplied actor strings remain trusted internal primitives.

The real-authority tests also do not replace the required source-to-caller inventory. scripts/wi_gdi_consumer_inventory.py has separately been expanded to scan src/, tests/ and scripts/; its output must still be generated and manually reconciled in the final verification phase.

**Verification:** all new tests remain AUTHORED / NOT EXECUTED. No script, test suite, workflow, provider, worker, runtime loop, external ingestion, paid service, financial operation, merge, deployment or Whetzy write was activated. GDI-00B remains IN_PROGRESS.
