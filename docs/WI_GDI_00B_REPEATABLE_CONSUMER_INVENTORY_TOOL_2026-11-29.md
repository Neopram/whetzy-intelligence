# WI GDI-00B — Repeatable consumer inventory tooling
**Date:** 2026-11-29  
**Repository:** `Neopram/whetzy-intelligence`  
**Canonical line:** PR #25 — `integration/wi-single-release-2026-11-28`  
**Work type:** static-audit tooling and regression source; no runtime behavior change.

## 1. Why this tranche was added

The GDI-00B handoff requires a complete method-to-caller and object-construction inventory for KnowledgeStore, ResearchIntelligence, InstitutionalGraph, InstitutionalGraphOwnerAccess and DecisionJournal. A prose-only audit is difficult to repeat after subsequent commits and can silently become stale.

This tranche adds a deterministic, standard-library-only AST discovery tool so future audits can regenerate a candidate inventory from the exact checkout being reviewed.

## 2. Files added

- `scripts/wi_gdi_consumer_inventory.py`
- `tests/test_gdi_consumer_inventory.py`

The tool scans Python files under `src/`, `tests/` and `scripts/`, records target class definitions, imported constructor aliases, constructor calls and method-name call candidates, and reports syntax/read errors instead of silently omitting those files.

Target services:
- KnowledgeStore
- ResearchIntelligence
- InstitutionalGraph
- InstitutionalGraphOwnerAccess
- DecisionJournal

## 3. Reproduction

From the repository root:

```powershell
python scripts/wi_gdi_consumer_inventory.py --output .wi-verification/gdi-consumer-inventory.json
```

The output path is an optional local artifact and is not committed by the script. It is not a production database, runtime activation or provider operation.

The regression source can be run with:

```powershell
python -m unittest discover -s tests -p test_gdi_consumer_inventory.py -v
```

**Neither command was executed in this continuation.** The tests are AUTHORED / NOT EXECUTED; no pass claim is made.

## 4. Interpretation contract and limitations

The report intentionally calls its results *candidate* method calls. AST matching does not prove that a call is reachable, that a receiver is an instance of the named service, or that a route/worker/agent can invoke it. Method-name matches can include unrelated objects.

The tool does not fully resolve:
- dynamic imports, reflection or runtime monkey-patching;
- dependency injection and service aliases stored through object attributes;
- indirect wrappers, decorators or callbacks;
- calls outside `src/`, `tests/` and `scripts/`;
- runtime reachability, authentication state, transaction ownership or compartment authorization.

A missing candidate is not evidence that a method has no caller. The output must be manually triaged against imports, constructors, RuntimeHost composition, Mission Control routes, worker registration, agent tools and tests. The tool is a repeatable discovery aid, not a substitute for the security audit or integration tests.

## 5. Existing security boundary preserved

No service API, schema, migration, database, dependency, provider setting, credential, allowlist, worker, runtime state, agent assignment, financial operation or Whetzy repository was changed. No ingestion or external request was initiated. No Actions workflow, test suite, script or deployment was run.

No acceptance control or wave is promoted. GDI-00B remains IN_PROGRESS; PR #25 remains Draft and must not be merged or deployed without exact-SHA verification and explicit FGT approval.

## 6. Next implementation order

1. Run this inventory on the exact candidate SHA and triage every constructor/call candidate.
2. Add explicit object-identity maps for Mission Control and RuntimeHost dependencies; trace each route to the exact service method.
3. Distinguish authenticated public/service facades from trusted internal primitives; do not break legacy internal callers before their inventory is complete.
4. Verify ResearchIntelligence actor attribution and ReviewerAuthority scope/revocation against the real RuntimeHost composition.
5. Verify KnowledgeStore's six Owner-governance write paths, connector ingestion identity, reviewed-byte retrieval and read projections.
6. Verify InstitutionalGraph/DecisionJournal raw primitive confinement and departmental compartment policy.
7. Reconcile EventLedger actor identity, transaction boundaries and cross-store outbox/inbox requirements.
8. Add exact negative tests for revoked sessions, wrong database/authority objects, unauthorized compartments, rollback and concurrent revocation.
9. Execute only in the separately planned clean local verification phase; preserve exact-SHA reports.

This tranche makes the caller audit repeatable. The KnowledgeStore target list now includes the Owner-authenticated get_reviewed_document_bytes_authenticated facade; the synthetic fixture asserts its discovery. It does not close GDI-00B.


## DecisionJournal target-map correction — 2026-11-29

The AST inventory's DecisionJournal method set previously contained obsolete names (`record_forecast`, `record_outcome`, `list_decisions`, `get_decision`, `resolve_outcome`) and omitted the live service surface. Updated the target set to include:
- legacy write primitives: `create`, `create_from_envelope`, `add_forecast`;
- authenticated write facades: `create_authenticated`, `create_from_envelope_authenticated`, `add_forecast_authenticated`;
- Owner outcome/read and scoring methods: `resolve`, `get`, `get_authenticated`, `brier_scores`, `brier_scores_authenticated`.

Expanded the synthetic AST fixture to assert detection of a DecisionJournal constructor, an authenticated envelope submission candidate and a raw Brier-score projection candidate. The tests remain AUTHORED / NOT EXECUTED; the inventory script itself was not run. This improves the candidate inventory but does not prove runtime reachability or consumer authorization.


## Operational-script scope expansion — 2026-11-29

The GDI consumer inventory now traverses three Python roots: src/, tests/ and scripts/. The JSON report includes files_by_root so the final report can distinguish production source, regression source and operational scripts. The synthetic regression fixture now includes an imported/constructed ResearchIntelligence consumer located under scripts/.

This closes a source-scope omission in the discovery tool; it does not mean that all dynamic or indirect callers are discoverable. AST receiver classification remains heuristic, and every candidate still requires manual reconciliation against the owning service, actual imports, composition and authorization boundary.

The test fixture is AUTHORED / NOT EXECUTED. Neither the inventory script nor its regression suite has been run in this tranche.


## Module-alias constructor discovery follow-up — 2026-11-29

The initial visitor recognized `from wi.knowledge import KnowledgeStore as Store`, but it did not recognize an explicitly aliased module import such as `import wi.knowledge as knowledge_module` followed by `knowledge_module.KnowledgeStore(db)`. This could omit a real service-construction candidate from the report.

The visitor now records explicit aliases for the three target modules and reports constructor candidates for every target class in the imported module, including both InstitutionalGraph and InstitutionalGraphOwnerAccess. The result remains a static candidate: it does not infer the runtime type of the returned object or prove that the constructor is reachable.

A regression fixture covers the module-alias form for KnowledgeStore, InstitutionalGraph and InstitutionalGraphOwnerAccess, asserting the discovered classes, file and import style. The existing direct-import, operational-script and parse-error fixtures remain unchanged.

**Limitations:** unaliased dotted imports, aliases passed through attributes or assignments, dependency injection, reflection and runtime reachability remain unresolved. The tool still scans all Python files under `src/`, `tests/` and `scripts/`; a recursive Git tree inventory at the exact candidate SHA contained 322 Python files across those three roots (144 `src/`, 168 `tests/`, 10 `scripts/`). This is repository-tree evidence, not proof that every dynamic caller is found.

**Verification:** regression authored / not executed. No inventory report was generated. No tests, workflows, runtime, worker, provider, connector, financial service, deployment or Whetzy write was activated. No acceptance control is promoted.


## Receiver-aware consumer attribution — 2026-11-29

A further review found that the first inventory emitted every method-name match once per target class defining that method. This was intentionally broad but not sufficient for prioritizing consumers: a call on an unrelated object could look like a KnowledgeStore or ResearchIntelligence caller.

The visitor now resolves simple local receiver assignments when a variable is constructed from a recognized target class, including a direct alias assignment. Resolved calls carry `receiver_resolution=constructor_assignment` and the single target class. Unresolved name matches remain in the report as `method_name_only` candidates and are not represented as confirmed consumers.

The regression fixture checks a constructed KnowledgeStore, an alias of that instance, and an unrelated receiver using the same method name. It asserts that only the constructed alias receives a resolved KnowledgeStore attribution.

**Known limits:** this is not a full Python type or data-flow engine. Branch-sensitive reassignment, nested attributes, dependency injection, factories/return values, interprocedural flow, reflection and dynamic imports are not resolved. A `self.attr` assignment is scoped to the enclosing class name, but cross-method initialization is not proven. The final manual consumer review must inspect every unresolved and resolved candidate.

**Verification:** regression authored / not executed. No inventory output generated.


### Fixture source integrity correction

The receiver-aware regression fixture was re-fetched after commit and its Python source string literals were corrected to contain actual newline escape sequences (`\\n` in the test source), rather than a literal backslash followed by the letter n. The exact-HEAD excerpt now shows valid Python string-literal structure. This is source inspection only; the test has still not been executed.


## DecisionJournal module-alias coverage correction — 2026-11-29

Reviewing the scanner against the target registry exposed one additional omission: `DecisionJournal` was included in the method target registry and direct-import constructor detection, but was absent from the module-alias class map for `wi.institutional`. Thus `import wi.institutional as institutional_module; institutional_module.DecisionJournal(...)` would not be recognized as a constructor, and its receiver would remain unresolved.

Added DecisionJournal to the institutional module's recognized constructor classes and expanded the module-alias regression fixture to require all four institutional/knowledge service constructors. The module-alias path now covers KnowledgeStore, InstitutionalGraph, InstitutionalGraphOwnerAccess and DecisionJournal.

**Verification:** regression authored / not executed. This is a scanner coverage correction only; it does not prove any runtime call path or authorization.


## Cross-method service-attribute attribution regression — 2026-11-29

Added a fixture for the common composition pattern where a service is constructed into `self.journal` in a class initializer and invoked from a separate instance method. The scanner uses a class-scoped receiver key for `self.<attribute>`, allowing this simple cross-method binding to resolve as DecisionJournal without claiming general interprocedural type inference.

The fixture asserts that `self.journal.create_from_envelope_authenticated(...)` resolves to DecisionJournal with `constructor_assignment`. Tests remain authored / not executed.
