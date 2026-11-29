# Global Open-Source Discovery — Wave B (AI protocols, evaluation, policy, data, quant, blockchain and ERP)
**Review date:** 2026-11-29  
**Mode:** source discovery and license inspection only; no external code executed or installed.

## Newly verified repositories

| Project | Repository / default branch | License observation | WI disposition |
|---|---|---|---|
| Google A2A | [google/A2A](https://github.com/google/A2A) / main | UNKNOWN; exact LICENSE path was not retrievable in this pass | REFERENCE pending license verification |
| MCP Python SDK | [modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk) / main | MIT | REFERENCE/ADAPT protocol adapter patterns; WI policy remains external |
| OpenTelemetry Python | [open-telemetry/opentelemetry-python](https://github.com/open-telemetry/opentelemetry-python) / main | Apache-2.0 | ADAPT standard trace/metric propagation |
| Inspect AI | [UKGovernmentBEIS/inspect_ai](https://github.com/UKGovernmentBEIS/inspect_ai) / main | MIT | ADAPT evaluation harness ideas; offline benchmark first |
| Promptfoo | [promptfoo/promptfoo](https://github.com/promptfoo/promptfoo) / main | MIT-style grant observed in LICENSE | ADAPT prompt/model regression ideas; verify dependency/license scope |
| Open Policy Agent | [open-policy-agent/opa](https://github.com/open-policy-agent/opa) / main | Apache-2.0 | REFERENCE/EXPERIMENT policy evaluation; must not become a parallel authority |
| OpenBao | [openbao/openbao](https://github.com/openbao/openbao) / main | MPL-2.0 | REFERENCE for secret-management boundary; no secrets integration authorized |
| Polars | [pola-rs/polars](https://github.com/pola-rs/polars) / main | MIT top-level LICENSE observed | ADAPT for local analytical transforms if benchmarks justify |
| Blockscout | [blockscout/blockscout](https://github.com/blockscout/blockscout) / master | Custom Blockscout Software Licence v1.1, effective 2026-11-20 | LEGAL_REVIEW_REQUIRED; source-available, not treated as permissive OSS |
| Foundry | [foundry-rs/foundry](https://github.com/foundry-rs/foundry) / master | Dual MIT / Apache-2.0 files observed | ADAPT security-test toolchain; sandbox only |
| Freqtrade | [freqtrade/freqtrade](https://github.com/freqtrade/freqtrade) / develop | GPL-3.0 | REFERENCE; legal review before code/dependency use |
| Qlib | [microsoft/qlib](https://github.com/microsoft/qlib) / main | MIT | ADAPT quant research/evaluation patterns; validate datasets and leakage controls |
| QuantConnect LEAN | [QuantConnect/Lean](https://github.com/QuantConnect/Lean) / master | Apache-2.0 | EXPERIMENT as isolated backtest reference; not execution authority |
| ERPNext | [frappe/erpnext](https://github.com/frappe/erpnext) / develop | GPL-3.0 | REFERENCE; avoid importing ERP wholesale; legal review before derivative distribution |
| n8n | [n8n-io/n8n](https://github.com/n8n-io/n8n) / master | Sustainable Use License with separate EE code; source-available, not OSI-approved open source | LEGAL_REVIEW_REQUIRED; internal-use and redistribution restrictions must be reviewed |

## Findings with strategic implications
1. **A2A and MCP are interoperability protocols, not governance systems.** They can standardize agent/tool communication but do not grant trust, identity, clearance or permission. WI must wrap all inbound/outbound protocol calls with its own principal, compartment and action policy.
2. **OpenTelemetry is a strong neutral foundation.** Standardized trace context can connect agent run → mission → tool call → artifact → decision → ledger event without locking WI to one observability vendor.
3. **Inspect AI and Promptfoo complement the proposed Cognitive Council.** Use them to evaluate tool behavior, prompt regression and model quality; never equate a benchmark score with real-world authority or correctness.
4. **OPA is a policy engine, not a replacement constitution.** If evaluated, it should evaluate a WI-issued policy decision request and return a bounded result. The WI kernel remains the only authority for permissions.
5. **OpenBao is a useful secrets-management reference.** Secret-manager adapters must preserve the uncertain-outcome semantics already built into key rotation; no secret values should enter agent context, traces or EventLedger.
6. **Polars and Qlib can improve local-first data science.** Evaluate against current NumPy/pandas stack on representative workloads and available RAM; do not introduce a distributed cluster for a laptop-scale workload.
7. **Foundry provides smart-contract testing tools; Blockscout is an explorer.** They are complementary, not alternatives. Blockscout's newly effective custom license is a hard legal review gate.
8. **Freqtrade, ERPNext and n8n have non-permissive or source-available license obligations.** Their functionality may be studied as architecture, but code reuse or deployment must be separately reviewed.
9. **LEAN is a research/backtest engine, not a broker entitlement or proof of strategy profitability.** It remains isolated paper/research only.

## Not verified in this wave
No pinned release or commit SHA, SBOM, transitive dependency inventory, CVE/advisory review, test suite, benchmark, runtime behavior or complete path-by-path license map was completed. QuantLib and Beancount were not added because their license files were not verified in this pass. The scorecard retains null values where evidence is incomplete.

## Sources
- https://github.com/google/A2A
- https://github.com/modelcontextprotocol/python-sdk
- https://github.com/open-telemetry/opentelemetry-python
- https://github.com/UKGovernmentBEIS/inspect_ai
- https://github.com/promptfoo/promptfoo
- https://github.com/open-policy-agent/opa
- https://github.com/openbao/openbao
- https://github.com/pola-rs/polars
- https://github.com/blockscout/blockscout
- https://github.com/foundry-rs/foundry
- https://github.com/freqtrade/freqtrade
- https://github.com/microsoft/qlib
- https://github.com/QuantConnect/Lean
- https://github.com/frappe/erpnext
- https://github.com/n8n-io/n8n
