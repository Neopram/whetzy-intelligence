# AXIOM-147 — Database path resolution and route-to-store assurance

Date: 2026-12-14  
Branch: `execution/wi-code-config-closure-2026-12-04`  
Source snapshot reviewed: `88ca5c5a243ea4ea57c34e7bb9980c40506446ea`  
Mode: static source review only

## Scope and result

This pass resolves the primary Mission Control → RuntimeHost database composition and the two known cross-store authority attachments. It does **not** resolve the repository-wide SQLite candidate set or the full route-to-store graph. The machine-readable record is `config/wi_database_path_resolution_2026-12-14.json`.

## Confirmed path relationships

| Store | Source-derived path expression | Status |
|---|---|---|
| WI-OPS | `Path(args.data_dir) / "wi.sqlite3"`; default data dir `.wi-data` | Confirmed Mission Control path |
| RuntimeHost | Receives the same WI-OPS `database` argument from Mission Control | Confirmed primary composition wiring |
| Founder personal | `database.parent / "founder_personal" / "founder_personal.sqlite3"` | Conditional on Owner sessions and Owner ID FGT |
| Founder artifacts | `database.parent / "founder_personal" / "artifacts"` | Conditional Founder vault root |
| AQIL market data | `database.parent / "institutional_research" / "aqil_market_data.sqlite3"` | Conditional on Owner sessions and Owner ID FGT |

Evidence:
- `src/wi/mission_control.py:5464-5474` derives the Mission Control database from `--data-dir` (default `.wi-data`) and constructs direct services with it.
- `src/wi/mission_control.py:5525-5529` passes that exact database path to `build_runtime_host` when the explicit preparation environment flag is true.
- `src/wi/runtime_host.py:523-542` normalizes the supplied database and builds the primary EventLedger/profile/knowledge stores on it.
- `src/wi/runtime_host.py:767-791` derives Founder personal and AQIL databases from the WI-OPS database parent and wires their domain services.
- `src/wi/cli.py:9-16` declares a separate `wi` CLI path convention, also `<data-dir>/wi.sqlite3`, defaulting to `.wi-data`. Its working directory and `--data-dir` can differ; this does not prove it targets the Mission Control host's physical file.

## Cross-store transaction edges

1. **Founder → WI-OPS:** `FounderPortfolioSnapshotRegistry._authorized_connection` opens Founder personal SQLite as `main`, attaches WI-OPS as `wi_owner_auth`, then starts the Owner-authorized transaction on that connection (`src/wi/founder_portfolio_snapshots.py:48-72`). Constructor validation confirms that the two resolved paths must be distinct and that Owner authority must use canonical WI-OPS (`:84-99`).
2. **AQIL → WI-OPS:** `connect_aqil_authorized` opens AQIL market data as `main`, resolves a single canonical authority DB from Owner/Runtime authorities, attaches WI-OPS as `wi_operating_auth` when distinct, and begins either a write or read transaction (`src/wi/aqil_authorization.py:14-25, 38-69`).

Both attached transactions must be included in any future cross-store drain. The two relationships are source-level paths and transaction semantics, not evidence that either connection is currently open.

## What remains unresolved

The CI scanner reported 483 SQLite connection candidates across 110 files on source snapshot `9fc5a40546afe6ebbd0bfb4f409269a5f572bd97`. This pass does not resolve those 483 candidates individually. It also does not resolve all 255 route blocks with service-call candidates to exact methods, stores, roots, authorization boundaries and transaction scopes; nor the 39 route guards without literal paths.

The CLI may point to a different physical database depending on process working directory and `--data-dir`. Source alone cannot establish the Owner host's actual path, active processes, installed scheduled tasks, untracked data roots, WAL/SHM files or backup destinations.

## Decision

**Database-path resolution is PARTIAL.** Do not mark the writer registry complete. Do not design or implement global quiescence from this partial map. Continue with per-candidate path/caller resolution, then service-method tracing and artifact-root reconciliation. Host topology requires separate Owner-attested evidence.

## Safety

No database was opened. No live host, filesystem, process, scheduled task or deployment was inspected. No tests were discovered or executed. No runtime, worker, provider, backup, restore, migration or deployment action occurred. The final execution gate remains closed.
