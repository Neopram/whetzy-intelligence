# GDI-00B — KnowledgeStore live-rights revalidation for evidence use — 2026-11-29

**Canonical line:** PR #25 — `integration/wi-single-release-2026-11-28`  
**Status:** code and regression sources added; tests NOT EXECUTED; GDI-00B remains IN_PROGRESS.

## 1. Finding

KnowledgeStore ingestion and document review already rechecked source state and rights inside their own write transactions. However, the subsequent evidence lifecycle had a stale-rights gap:

- `attach_evidence()` checked only whether the document was marked `REVIEWED`; it did not recheck current source enablement or current source/document rights.
- `assess_claim()` counted every stored claim-evidence row without joining back to the current document and source state. A source could be disabled or a license/document right changed after evidence attachment, yet an Owner assessment could still count that historical row as currently eligible support/refutation.

This is a check/use problem across domain stages: a review decision at attachment time must not permanently freeze legal/content eligibility for later claim assessment.

## 2. Code change

### Shared transaction-local eligibility check

Added a common KnowledgeStore check that requires all of the following at the time of use:
- document review status remains `REVIEWED`;
- source remains enabled;
- current source license status is not `unknown` or `permission_required`;
- current document rights status is not `unknown` or `permission_required`.

The same helper is reused by:
- raw internal reviewed-byte retrieval;
- the persistent-Owner-session authenticated reviewed-byte facade;
- evidence attachment;
- claim evidence assessment;
- publisher/source perspective evidence validation.

`record_source_perspective()` now also validates every cited document using the same helper within its write transaction. A disabled/restricted source cannot be used to create a new publisher perspective. This keeps the source/document eligibility conditions aligned rather than allowing each consumer to drift.

### Evidence attachment

`attach_evidence()` now reads the document and its current source state on the same `BEGIN IMMEDIATE` transaction used for evidence insertion and EventLedger append. Disabled sources, restricted/unknown source rights, non-reviewed documents and restricted/unknown document rights are denied before any evidence row or event is written.

The `actor_id` remains caller attribution, not an authenticated researcher identity. This change does not invent a connector/research principal.

### Claim assessment

`assess_claim()` now joins every attached claim-evidence row to its current document and source within the same write transaction. Every referenced item must still satisfy the shared review/right eligibility check before support/contradiction counts are calculated. Stale or restricted evidence blocks assessment before claim state, review rows or EventLedger events are mutated.

This is deliberately fail-closed. It does not silently count stale evidence, and it does not rewrite the historical evidence attachment or review records. An Owner can restore a source only through the existing rights-governance path after a fresh rights review.

## 3. Regression coverage added

Five tests were added to `tests/test_knowledge.py`:

1. `test_attach_evidence_rechecks_current_source_rights` — after source disablement, evidence attachment is denied, with no evidence row or evidence-attached event.
2. `test_assess_claim_rejects_evidence_after_source_disablement` — after a source is disabled, claim assessment is denied; claim status remains `UNVERIFIED`, with no review row or assessment event.
3. `test_assess_claim_rejects_evidence_after_source_license_restriction` — a source license changed to `permission_required` prevents assessment; no state or audit write occurs.
4. `test_assess_claim_rejects_evidence_after_document_rights_restriction` — a document changed to `permission_required` prevents assessment; no state or audit write occurs.
5. `test_source_perspective_rejects_evidence_after_source_disablement` — a document remains REVIEWED but its source is disabled; source-perspective creation is denied with no perspective row or EventLedger event.

These are AUTHORED / NOT EXECUTED. They cover attachment, claim assessment and publisher-perspective use after source/document rights change.

## 4. Explicit non-goals and remaining boundaries

- No new principal or reviewer authority was added. Research/connector `actor_id` fields remain attribution, not authentication.
- No ingestion provider, source connector, worker, agent capability or intake HTTP route was added.
- The Mission Control KnowledgeStore namespace remains Owner-read-only; all POST paths are rejected by the separate route guard.
- Historical document reviews, claim-evidence rows, source records and EventLedger events are not rewritten when rights change. The new check prevents them from being used as currently eligible evidence until the rights state is restored.
- Full caller inventory and independent review remain open.

## 5. Changed files

| Path | Change |
|---|---|
| `src/wi/knowledge.py` | Shared live review/rights eligibility check; revalidation at attachment, assessment and source-perspective creation; byte-read helper reuses the same check |
| `tests/test_knowledge.py` | Five negative regressions for disabled/restricted sources and documents across attachment, assessment and perspective creation |
| `docs/WI_GDI_00B_KNOWLEDGE_EVIDENCE_LIVE_RIGHTS_REVALIDATION_2026-11-29.md` | This report |
| `docs/WI_GDI_00B_KNOWLEDGE_STORE_WRITE_CALLER_BOUNDARIES_2026-11-29.md` | Evidence lifecycle boundary addendum |
| `docs/INDEX.md` | Report index |
| `docs/WI_CURRENT_CONTINUATION_HANDOFF_2026-11-29.md` | Continuation section 42 |

## 6. Verification and safety

- All five regressions are AUTHORED / NOT EXECUTED.
- No tests, scripts, AST inventories, Actions, runtime processes or HTTP services were executed or started.
- No database, migration, historical evidence row, review record or EventLedger event was modified by this source-only tranche.
- No connector, external ingestion, worker, agent, provider, paid service, financial operation, wallet, signing, trading, external publication, merge, external deployment or Whetzy repository write occurred.
- GDI-00B remains IN_PROGRESS pending exact-SHA tests, full caller inventory, independent security review and final acceptance.
