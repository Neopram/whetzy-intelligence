# WI External License & Dependency Audit — 2026-11-29

## Findings
- LangGraph: top-level LICENSE inspected; MIT.
- Pydantic AI: top-level LICENSE inspected; MIT.
- Graphiti: top-level LICENSE inspected; Apache-2.0.
- Cognee: top-level LICENSE inspected; Apache-2.0.
- Temporal: top-level LICENSE inspected; MIT.
- DuckDB: top-level LICENSE inspected; MIT.
- OpenBB: canonical repository openbb-org/OpenBB; top-level LICENSE inspected; Apache-2.0.
- Langfuse: MIT base LICENSE, but enterprise directories and named third-party components refer to separately licensed material. Do not infer the whole tree is MIT.
- Restate: BUSL-1.1 with an additional-use grant; exact permitted-use scope, change date and legal consequences require legal review.
- Microsoft Agent Framework: exact guessed repository path returned 404; license UNKNOWN.

## Not established
No complete transitive dependency/SBOM review, path-by-path SPDX inventory, license compatibility opinion, patent/notice audit, trademark review or commercial redistribution analysis was performed. No dependencies were installed. No code was copied or forked.

## WI policy
1. Inspect the license at the exact pinned commit, not only default branch.
2. Review every distributed component and transitive dependency.
3. Separate code license from data-provider terms, API terms, model licenses and dataset rights.
4. Unknown, mixed, source-available or custom license scope blocks adoption until reviewed.
5. Preserve attribution, NOTICE files and source-offer obligations where applicable.
6. No legal conclusion is inferred from repository visibility or GitHub stars.

See `WI_REPOSITORY_DISCOVERY_CATALOG_2026-11-29.json` and `WI_RESEARCH_EVIDENCE_LEDGER_2026-11-29.json`.


## Wave B license observations — 2026-11-29
- MCP Python SDK: MIT.
- OpenTelemetry Python: Apache-2.0.
- Inspect AI: MIT.
- Promptfoo: MIT-style grant observed; dependency/path scope still pending.
- OPA: Apache-2.0.
- OpenBao: MPL-2.0.
- Polars: MIT top-level LICENSE.
- Foundry: dual MIT / Apache-2.0 files observed; per-package dependency scope remains pending.
- Qlib: MIT.
- QuantConnect LEAN: Apache-2.0.
- Freqtrade: GPL-3.0; legal review before reuse/derivative distribution.
- ERPNext: GPL-3.0; do not assume an internal deployment or derivative integration is free of obligations.
- n8n: Sustainable Use License with separate EE code and third-party component terms; source-available, not treated as OSI-approved open source.
- Blockscout: custom Blockscout Software Licence v1.1, effective 2026-11-20; LEGAL_REVIEW_REQUIRED.
- Google A2A: exact license remains UNKNOWN.

These are top-level/license-file observations, not a complete dependency-tree or legal review. See `WI_GLOBAL_OPEN_SOURCE_DISCOVERY_WAVE_B_2026-11-29.md`.
