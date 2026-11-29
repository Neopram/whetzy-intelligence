# GDI-00B — Real ResearchIntelligence authority integration — 2026-11-29

**Canonical line:** PR #25 — `integration/wi-single-release-2026-11-28`  
**Scope:** real authority composition regressions and broader static inventory coverage  
**Status:** source changes and test cases authored; tests NOT EXECUTED; GDI-00B remains IN_PROGRESS.

## 1. Executive result

The repository already contains the intended transaction-bound reviewer authority. This tranche does not create another authority store, principal type, database or API. It adds regression coverage across the real composition path and removes a scope omission from the static source inventories.

The implemented contract remains:
- the Founder OwnerSessionAuthority authenticates the Owner;
- RuntimeHost SessionAuthority authenticates the reviewer runtime session;
- OwnerGrantedReviewerAuthority resolves an explicit Owner-issued RESEARCH grant for the exact claim scope and verifies revocation state on the caller's active SQLite transaction;
- ResearchIntelligence uses the same database and EventLedger, and its authenticated evidence-review/promotion facades derive canonical reviewer/Owner identity from those authorities;
- Mission Control only attaches the reviewer authority after checking the exact canonical Owner authority, runtime authority, owner identity and database. Attachment is dormant and does not start workers.

## 2. Production composition inspected

The source path is:
1. Mission Control creates ResearchIntelligence on its canonical database and assigns the canonical OwnerSessionAuthority.
2. When runtime preparation is explicitly requested, Mission Control calls RuntimeHost construction with that same database and OwnerSessionAuthority.
3. RuntimeHost creates OwnerGrantedReviewerAuthority with its SessionAuthority and the same OwnerSessionAuthority.
4. attach_runtime_host() rejects mismatched database paths, Owner identity or authority object identities before mutating attachment state.
5. On successful attachment, Mission Control injects the real reviewer authority into the existing ResearchIntelligence service.

This is source-level composition evidence. It does not claim that runtime preparation is enabled in a deployment, that agents or workers are active, or that a ResearchIntelligence intake/review/promotion route is exposed.

## 3. Regression coverage added

### tests/test_research_intelligence.py

Added four RealResearchAuthorityIntegrationTests using the production implementations of OwnerSessionAuthority, SessionAuthority, OwnerGrantedReviewerAuthority, ResearchIntelligence and EventLedger over one SQLite database:

- successful evidence review and Owner-approved claim promotion using the same real reviewer session and exact claim grant;
- canonical reviewer and Owner actor attribution in EventLedger;
- reviewer-grant revocation denies promotion and leaves claim/promotion state unchanged;
- Owner-session revocation denies promotion and leaves state unchanged;
- runtime-session revocation denies evidence review and leaves evidence and ledger unchanged.

There are four test methods. The end-to-end case covers both evidence review and promotion; the three negative cases cover the separate revocation paths.

### tests/test_mission_control.py

Added a real-object attach regression that composes Mission Control attachment with actual OwnerSessionAuthority, SessionAuthority, OwnerGrantedReviewerAuthority, ResearchIntelligence and EventLedger. It asserts object identity, shared database, successful reviewer injection and PREPARED_NOT_STARTED with workers_started false.

These tests are AUTHORED / NOT EXECUTED. They are not a CI result and do not establish browser E2E, live worker reachability, multi-process revocation races or production operation.

## 4. Static inventory improvements

### scripts/wi_gdi_consumer_inventory.py

- Expanded Python roots from src/ and tests/ to src/, tests/ and scripts/.
- Added files_by_root counts to the report.
- Retains conservative candidate-only semantics: no runtime reachability, receiver type or authorization proof.

### tests/test_gdi_consumer_inventory.py

- Added a synthetic operational-script consumer fixture.
- Corrected fixture newline escaping during source review.
- Authored regression remains NOT EXECUTED.

### scripts/wi_eventledger_actor_inventory.py

- Expanded search roots to src/ and scripts/.
- Added per-root file counts.
- Broadened direct receiver matching to recognize dotted receiver components containing ledger case-insensitively, such as event_ledger or self._ledger.
- Retains manual-review requirements; does not prove a trusted actor or same-transaction identity.

### tests/test_eventledger_actor_inventory.py

- Added synthetic operational-script tests for append() and append_in_transaction(), including explicit and missing actor attribution.
- Corrected fixture newline escaping during source review.
- Authored regression remains NOT EXECUTED.

## 5. Remaining P0/P1 work

1. Generate both AST inventories at the final clean checkout and manually triage every candidate. Scripts and tests were not run in this tranche.
2. Trace all KnowledgeStore raw write/read methods and all ResearchIntelligence source/claim/evidence intake callers, including scripts, worker composition and any non-Mission-Control adapters.
3. Do not expose caller-attributed intake methods as HTTP, agent or worker tools. A bounded intake principal may only be designed after a real consumer and scope are identified.
4. Add real-authority integration coverage for KnowledgeStore Owner write methods and connector/research intake only where a genuine bounded principal exists. Do not convert connector ingestion to blanket Owner-only access.
5. Prove raw InstitutionalGraph and DecisionJournal references remain confined to trusted composition; verify compartment policy and no cross-department agent reader.
6. Reconcile all EventLedger append candidates with canonical principal derivation and transaction sharing. Keep actor strings classified as provenance unless verified by a trusted authority.
7. At final verification, run the exact-SHA complete Python/Node verification, browser E2E, concurrency/process-kill/recovery, migration and backup/restore coverage; fix all failures, then obtain independent security review and FGT acceptance.

## 6. Changed-file evidence

| Path | Change |
|---|---|
| `tests/test_research_intelligence.py` | Four real-authority ResearchIntelligence integration regressions |
| `tests/test_mission_control.py` | Real reviewer authority attachment regression |
| `scripts/wi_gdi_consumer_inventory.py` | Adds scripts/ source root and per-root counts |
| `tests/test_gdi_consumer_inventory.py` | Adds script-consumer fixture |
| `scripts/wi_eventledger_actor_inventory.py` | Adds scripts/ root and broader ledger receiver heuristic |
| `tests/test_eventledger_actor_inventory.py` | Adds script append-call fixture |
| `docs/WI_GDI_00B_RESEARCH_INTELLIGENCE_CALLER_REVIEW_BOUNDARIES_2026-11-29.md` | Records composition and real-authority test scope |
| `docs/WI_GDI_00B_REPEATABLE_CONSUMER_INVENTORY_TOOL_2026-11-29.md` | Records three-root scan |
| `docs/WI_GDI_00B_EVENTLEDGER_ACTOR_INVENTORY_2026-11-29.md` | Records script scan and receiver heuristic |

## 7. Verification and safety

- All new test methods are AUTHORED / NOT EXECUTED.
- No AST inventory script was executed and no generated inventory output is claimed.
- No GitHub Actions workflow was triggered.
- No production runtime, worker, agent, provider, connector, external ingestion, paid service, wallet, signing, trading, financial operation or external publication was activated.
- No database or historical ledger data was modified by this source-only tranche.
- No merge, external deployment or Whetzy repository write occurred.
- GDI-00B remains IN_PROGRESS; this tranche closes the real-authority test-source gap only, not the complete callsite or production acceptance gates.
