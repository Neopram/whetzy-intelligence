# WI W0 — Test Method Inventory: Memory, Academy & Institutional Services — Batch 42

**Observed:** 2026-11-26  
**Implementation source:** PR #14 HEAD `5b8907227e884697a60d864754e4d059f3043b33`  
**Scope:** 13 test files covering W3 memory/evolution, W4 Academy/workforce, institutional governance, graph, career, merit and succession. Test declarations were inventoried; none were executed.

## 1. Inventory summary

- Files fetched: 13 / 13.
- Test method declarations: 117.
- Total source lines: 2,190.
- Test methods are authored coverage, not execution evidence.

| Test file | Blob SHA | Lines | Methods | Main acceptance area |
|---|---|---:|---:|---|
| `tests/test_training.py` | `446a253f338a` | 115 | 8 | CAP-03/CAP-04 |
| `tests/test_agent_memory.py` | `0c5899752457` | 318 | 16 | CAP-03 |
| `tests/test_learning_memory.py` | `833ab7dd0c46` | 33 | 3 | CAP-03 (legacy path boundary) |
| `tests/test_context_registry.py` | `963c08db5447` | 271 | 18 | CAP-03/CAP-13 |
| `tests/test_evolution_evaluator.py` | `5169d11dfe3d` | 91 | 4 | CAP-03/CAP-18 |
| `tests/test_skill_candidates.py` | `b94d9834b22b` | 101 | 6 | CAP-03/CAP-18 |
| `tests/test_reflections.py` | `f4b149533232` | 128 | 4 | CAP-03 |
| `tests/test_institutional.py` | `719b3d30c400` | 180 | 13 | CAP-05/CAP-13/CAP-16/CAP-18 |
| `tests/test_institutional_governance.py` | `3bcf993134bc` | 394 | 18 | CAP-13/CAP-16 |
| `tests/test_career.py` | `251fd6352b02` | 46 | 5 | CAP-04/CAP-18 |
| `tests/test_merit.py` | `9e7368720720` | 69 | 4 | CAP-04/CAP-18 |
| `tests/test_succession.py` | `212d2d1e7389` | 98 | 5 | CAP-04/CAP-18 |
| `tests/test_academy.py` | `f0ff72e54b69` | 346 | 13 | CAP-04/CAP-13/CAP-18 |
| **Total** |  | **2,190** | **117** | |

## 2. Test themes identified from declarations

### W3 — Memory and controlled evolution
The files declare tests for:
- quarantined, owner-reviewed and untrusted memory retrieval;
- agent/department/compartment/data-class allowlists and cross-agent denial;
- append-only memory lifecycle, export, revocation and supersession;
- semantic claim types and contradiction handling;
- runtime-result memory bound to exact mission runs and encrypted artifacts;
- ContextRegistry encryption, retention, legal hold, freshness and owner-only policy;
- reflection tied to exact run/artifact/event, with self-review denial;
- evolution candidate rejection when sandbox/preflight/run attestation is missing;
- skill candidate assignment, immutable proposals and independent review;
- legacy LearningMemory remaining separate from canonical AgentMemoryIndex/ContextRegistry.

### W4 — Academy, career, merit and succession
The files declare tests for:
- immutable curriculum versions and prerequisite gates;
- independent assessment and certificate issuance without permission elevation;
- atomic Academy assessment + KnowledgeRegistry skill projection;
- self-assessment/forged evidence denial and exact rubric dimensions;
- public-only mentor eligibility and Owner-gated assignments;
- atomic mentorship/career events and promotion/career projection;
- descriptive career progression distinct from RBAC/clearance;
- succession readiness requiring independent evidence and FGT ratification;
- transactional rollback of succession projections and EventLedger append failures;
- non-financial merit recognition, integrity invalidation and complete evidence dimensions.

### Institutional graph/governance
The files declare tests for:
- graph provenance, endpoint validation and shared EventLedger database;
- graph projection and ledger rollback in one transaction;
- FGT façade deriving actor identity from verified session;
- decision journal append-only behavior, authenticated Owner context, dissent and outcome;
- Owner ratification, one-time votes, recusal, conflict-of-interest and concurrent vote serialization;
- implementation follow-through requiring Owner ratification and independent asset review.

## 3. Important review risks

1. **Authored tests are not executed.** All 117 declarations remain unverified until run on a pinned clean checkout.
2. **File-level CAP mapping is not enough.** `tests/test_institutional.py` combines graph, decision journal and opportunity registry behaviors. Each method must map to a stable CAP criterion.
3. **Atomicity claims need failure injection review.** Inspect whether injected exceptions occur at every write boundary and whether all tables share the same database/connection.
4. **Legacy LearningMemory is a separate path.** Confirm all runtime callers and API/UI paths use AgentMemoryIndex/ContextRegistry; test presence alone does not prove non-use.
5. **Succession/career transaction scope is critical.** Inspect service call order, transaction ownership and all callers, not just helper tests.
6. **Evolution sandbox is not operational merely because a fail-closed evaluator test exists.** Attested sandbox adapter and verified execution evidence remain a separate gate.
7. **Independent review is not the same as a second test user.** Confirm test fixtures do not accidentally reuse owner/author identity or bypass principal verification.

## 4. Verification status

| Layer | Result |
|---|---|
| Exact #14 test files fetched | 13 / 13 |
| Method declarations inventoried | 117 |
| Semantic assertion review | Partial; themes classified, bodies not fully signed off |
| Source caller mapping | Pending |
| Execution | NOT EXECUTED |
| CI | No successful run established |
| CAP acceptance | No change; 0/18 accepted |

## 5. W0 task updates

- Task 10: **PARTIAL** — second tranche adds 117 declarations across W3/W4/institutional services.
- Task 9: **PARTIAL/PENDING** — source symbol/caller links remain to be built.
- Task 13: pending post-commit document verification.

## 6. Safety

No code, test, configuration or policy was modified. No test or CI workflow was executed. No merge, rebase, retarget, force-push, main write, external connection or Whetzy repository access occurred.

**Result:** Batch 42 expands the exact-SHA test inventory by 13 files and 117 methods. It does not prove tests pass or close W3/W4/CAPs.
