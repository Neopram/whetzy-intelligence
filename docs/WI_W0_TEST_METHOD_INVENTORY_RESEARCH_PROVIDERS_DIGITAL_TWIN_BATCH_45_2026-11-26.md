# WI W0 — Test Method Inventory: Research, Providers, Experiments & Digital Twin — Batch 45

**Observed:** 2026-11-26  
**Implementation source:** PR #14 HEAD `5b8907227e884697a60d864754e4d059f3043b33`  
**Scope:** 13 tests covering external research intake, provider identity/readiness, model gateway/probes, PDF ingestion, experiment governance, Digital Twin calculations, office layout and presence. Test declarations inventoried; none executed.

## 1. Inventory summary

- Files fetched: 13 / 13.
- Test method declarations: 74.
- Source lines: 1,065.

| Test file | Blob SHA | Lines | Methods | Main acceptance area |
|---|---|---:|---:|---|
| `tests/test_web_research_fetcher.py` | `aed21ad5b92d` | 22 | 4 | CAP-02/CAP-05/CAP-13 |
| `tests/test_public_web_research.py` | `fa6a3c831358` | 22 | 2 | CAP-02/CAP-05 |
| `tests/test_research_intelligence.py` | `a6834e329455` | 40 | 3 | CAP-02/CAP-05/CAP-13 |
| `tests/test_external_provider_registry.py` | `0ea11fcb9912` | 81 | 4 | CAP-06/CAP-07/CAP-13 |
| `tests/test_provider_readiness.py` | `5a75f42ffcac` | 24 | 2 | CAP-01/CAP-13 |
| `tests/test_providers.py` | `eb90b1fc3b62` | 104 | 11 | CAP-01/CAP-02/CAP-13 |
| `tests/test_model_gateway.py` | `b062464b9c93` | 169 | 11 | CAP-01/CAP-13 |
| `tests/test_model_probes.py` | `d52bd849ca17` | 167 | 9 | CAP-01/CAP-13 |
| `tests/test_pdf_ingestion.py` | `414df265ab90` | 89 | 5 | CAP-02/CAP-05/CAP-13 |
| `tests/test_experiment_governance.py` | `4ad86585b259` | 180 | 9 | CAP-05/CAP-12/CAP-18 |
| `tests/test_digital_twin.py` | `64fabd51bca3` | 56 | 5 | CAP-16 |
| `tests/test_office_layout.py` | `f0e9395af27e` | 53 | 5 | CAP-16/CAP-18 |
| `tests/test_presence.py` | `c3e3f4c93ca2` | 58 | 4 | CAP-01/CAP-16/CAP-18 |
| **Total** |  | **1,065** | **74** | |

## 2. Test themes indicated by declarations

### Research/source intake
- empty allowlist blocks all external hosts;
- terms, robots and license review required before source use;
- HTTPS, standard port, exact path scope, public DNS and redirect allowlist;
- source results are quarantined, deduplicated and hashed;
- claim promotion requires two independent publisher groups and a reviewer distinct from submitter;
- PDF payload MIME/size/hash constraints.

### Provider and model controls
- provider identity dossier does not equal verified identity or granted access;
- capability scope/version/revocation is exact and audited;
- secret readiness exposes presence, not secret values;
- fixed endpoints/hosts, bounded timeouts, cancellation and no arbitrary provider host;
- paid/unverified models cannot become fallback;
- terms, quota, region, data class and context are hard eligibility constraints;
- provider probes archive evidence but do not claim quota or generate content;
- disabled model catalog entries are never activated automatically.

### Experiments and Digital Twin
- experiment plans are zero-budget and immutable;
- missing measurements evaluate to UNKNOWN;
- stop rules require evidence and Owner outcome;
- budgets cannot be inferred from forecasts;
- Digital Twin subscription/capacity models expose assumptions and reject fake margin/invalid costs.

### Headquarters/presence
- office layout schema/version alignment, floor presence, unique rooms and bounded geometry;
- presence requires an assigned runtime generation and session reference;
- configured office/room data does not prove a real agent is present.

## 3. Material limitations

1. **Provider readiness is not provider activation.** The model catalog remains disabled unless the trusted Owner explicitly enables an eligible provider; no key or paid fallback was created.
2. **Research allowlists remain empty by default.** Fetcher tests do not establish that an approved source, scheduled ingestion or live research service is connected.
3. **External provider identity remains unresolved as a live marketplace capability.** Dossier/capability policy tests do not establish legal-provider onboarding, sandbox or settlement.
4. **Experiment tests are local governance primitives.** They do not prove a live scientific research pipeline, external data rights or replicated findings.
5. **Digital Twin tests are calculations/contracts.** They do not prove a live institutional graph or connected digital twin.
6. **HQ presence is event-bound in the contract.** These tests do not prove active workers, rendered 3D assets, 3D engine integration or real-time multi-agent presence.

## 4. Verification status

| Layer | Result |
|---|---|
| Exact #14 test files fetched | 13 / 13 |
| Method declarations inventoried | 74 |
| Semantic assertion review | Partial |
| Source/caller mapping | Pending |
| Execution | NOT EXECUTED |
| External network/provider activation | None |
| CAP acceptance | No change; 0/18 accepted |

## 5. W0 task updates

- Task 10: **PARTIAL** — fifth tranche adds 74 declarations for research, provider, experiment, Digital Twin and HQ.
- Task 9: source symbol and route mapping remain open.
- Task 11: source licensing, empty allowlist, provider identity and HQ runtime-presence gaps remain explicit.
- Task 13: post-commit verification pending.

## 6. Safety

No code, test, configuration or policy was changed. No tests or CI workflows were executed. No provider, API key, external data source or paid service was enabled. No merge, rebase, retarget, force-push, main write or Whetzy repository access.

**Result:** Batch 45 records the research/provider/Digital Twin test surface without treating simulated or configured state as operational reality.
