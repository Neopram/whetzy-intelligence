# AXIOM-158 — Domain event-stream crosswalk: AQIL, Founder-Personal and ExternalProvider

Date: 2026-12-15  
Repository: Neopram/whetzy-intelligence  
Branch: `execution/wi-code-config-closure-2026-12-04`  
Reviewed source snapshot: `b2aaf3af1c86bd88923a54ceef00e5e39dc11ed7`  
Classification: source-static crosswalk; not runtime proof.

## 1. Executive result

The crosswalk distinguishes **local domain event rows**, **immutable domain records**, and **EventLedger hash-chain entries**. They are not interchangeable.

| Source | Explicit local event tables | EventLedger relationship |
|---|---:|---|
| AQIL-MARKET-DATA | 4 | No append into a shared EventLedger found in the reviewed services |
| Founder-Personal | 2 receipt tables | Separate Founder-Personal EventLedger records encrypted artifact creation |
| WI-OPS / ExternalProviderRegistry | 1 | Shares the WI-OPS file, but the reviewed service does not append to its EventLedger |
| AQILRiskGovernance | 0 | Two immutable record tables, not an event stream |

There are **7 explicit local domain-event tables**, **2 AQIL risk immutable record tables**, and **2 EventLedger instances** in RuntimeHost composition (WI-OPS and Founder-Personal). The AQIL domain modules are attached to WI-OPS for transaction-bound authority checks, but they do not thereby become part of the WI-OPS hash chain.

## 2. Store and authority topology

- **WI-OPS** — `wi.sqlite3`; hosts the primary operational EventLedger and ExternalProviderRegistry.
- **Founder-Personal** — `founder_personal/founder_personal.sqlite3`; hosts a separate EventLedger, Founder vault metadata and the snapshot/reconciliation receipt records. Its encrypted files live under `founder_personal/artifacts`.
- **AQIL-MARKET-DATA** — `institutional_research/aqil_market_data.sqlite3`; holds the market-data, experiment, research-plan, paper-portfolio and risk-governance tables.

AQIL authorized connections use AQIL as the main database and attach the canonical WI-OPS authority file as `wi_operating_auth`. The current helper starts `BEGIN IMMEDIATE` for writes and `BEGIN` for reads. This gives the authority check access to the attached Owner/Runtime tables on the consuming connection; it is **not evidence of crash-atomic consistency across database files**. Journal mode and cross-file crash recovery were not inspected.

Founder-Personal connections similarly use the personal database as main and attach WI-OPS as `wi_owner_auth` for Owner verification. Founder domain writes remain in the personal main database.

## 3. Event-stream crosswalk

### AQIL-MARKET-DATA

| Table | Event types | SQL immutability |
|---|---|---|
| `aqil_market_catalog_events` | `PROVIDER_RIGHTS_EVIDENCE_RECORDED`, `INSTRUMENT_IDENTITY_RECORDED`, `DATASET_MANIFEST_RECORDED` | No UPDATE/DELETE trigger is declared for this event table in the reviewed module constructor. |
| `aqil_experiment_events` | `EXPERIMENT_PREREGISTERED` | UPDATE and DELETE triggers declared. |
| `aqil_research_run_events` | `RESEARCH_RUN_PLAN_RECORDED` | UPDATE and DELETE triggers declared. |
| `aqil_paper_events` | `PAPER_PORTFOLIO_CREATED`, `PAPER_MARKET_SNAPSHOT_RECORDED`, `PAPER_ORDER_SIMULATED` | UPDATE and DELETE triggers declared. |

Each event insert is made in the same AQIL authorized write transaction as its corresponding domain mutation. The source does not append these events to WI-OPS EventLedger. AQILRiskGovernance is different: it has `aqil_risk_reviews` and `aqil_owner_risk_decisions`, each with UPDATE/DELETE protection, but **no dedicated risk `*_events` table** in the reviewed source.

A precision correction is therefore required: the earlier broad description of all AQIL modules as having local append-only event tables was inaccurate for RiskGovernance, and overgeneralized the trigger coverage of the catalog event table.

### Founder-Personal

The Founder store has two local receipt-event tables:

- `founder_portfolio_events` — `FOUNDER_PORTFOLIO_SNAPSHOT_ENCRYPTED`.
- `founder_portfolio_reconciliation_events` — `FOUNDER_PORTFOLIO_RECONCILIATION_RECORDED`.

Both tables declare UPDATE/DELETE triggers. The Founder vault also uses a **separate EventLedger instance on the Founder-Personal database**. During `EncryptedArtifactVault.put`, the encrypted file is written to the Founder artifact root; the subsequent SQLite transaction inserts vault metadata and the hash-chained `artifact.encrypted.created` ledger event together. The aggregate/correlation identity is the artifact digest.

The business receipt is written later, in a distinct Founder-Personal transaction. Snapshot creation first verifies Owner authority, writes the encrypted artifact/vault metadata/ledger entry, then inserts the snapshot record and local receipt event after another Owner verification. Reconciliation follows the same broad pattern for its report artifact and receipt. If the later receipt transaction fails after the artifact transaction commits, the encrypted artifact and its vault ledger entry can remain without the corresponding snapshot/reconciliation receipt. This is a recoverable orphan candidate, not evidence that one currently exists.

The receipt rows do not store the EventLedger row ID. A digest relationship can be derived through the artifact reference/domain record, but there is no explicit `source_event_id → ledger_event_id` crosswalk in the reviewed code.

### WI-OPS / ExternalProviderRegistry

`external_provider_events` records provider dossier, capability dossier, independent review, Owner approval (still not execution authorization), and provider revocation. UPDATE/DELETE triggers are declared, and the event insert shares a WI-OPS transaction with the corresponding provider/capability mutation.

RuntimeHost constructs the service against the canonical WI-OPS database, but the reviewed constructor receives Owner and Runtime authorities—not the WI-OPS EventLedger—and the service does not append to `ledger_events`. Its physical co-location with the ledger file does not establish hash-chain coverage.

## 4. EventLedger distinctions

RuntimeHost creates two ledger instances:

1. WI-OPS EventLedger on `wi.sqlite3`.
2. Founder-Personal EventLedger on `founder_personal.sqlite3`, passed to the Founder EncryptedArtifactVault.

The reviewed AQIL composition creates no third EventLedger. The reviewed EventLedger implementation hashes and verifies the `ledger_events` chain, but its schema does not declare UPDATE/DELETE triggers for `ledger_events` itself. It is tamper-evident when verified, not storage-level immutable.

There is also a schema-targeting constraint: `EventLedger.append_in_transaction` uses an unqualified `ledger_events` table name. Passing an AQIL-main connection that merely has WI-OPS attached as `wi_operating_auth` would target the AQIL main schema, not the attached WI-OPS schema. A schema-aware ledger adapter or an outbox/projector is required; simply injecting the existing helper into the AQIL connection would be unsafe.

## 5. Backup and recovery boundary

The design-only backup-set planner identifies three databases and four artifact roots:

- WI-OPS protected artifacts.
- Skill-candidate artifacts.
- Founder-Personal artifacts.
- Financial backup manifests, included under the WI-OPS protected-artifacts parent rather than copied twice.

Its status remains `DESIGN_ONLY_NOT_EXECUTABLE`. The current `scripts/backup_wi.py` CLI backs up only the supplied `data_dir/wi.sqlite3`; it does not orchestrate the AQIL and Founder stores or the four roots. No backup or restore was run in this audit.

## 6. Findings and next design

- **EV-01 — Local streams are not uniformly crosswalked to a canonical ledger.** No common mapping from source store/table/event ID to ledger instance/event ID/hash was identified in the reviewed modules.
- **EV-02 — AQIL catalog event-trigger gap candidate.** The catalog module creates no UPDATE/DELETE trigger for `aqil_market_catalog_events`; wider migration/direct-DDL coverage still needs review.
- **EV-03 — Risk stream classification correction.** AQIL risk reviews and Owner decisions are immutable records, not a separate event stream.
- **EV-04 — Founder multi-phase artifact/receipt boundary.** Vault file, metadata and local ledger entry commit before the later Founder receipt transaction.
- **EV-05 — ExternalProvider local stream is not in WI-OPS EventLedger.** Sharing one SQLite file does not create a hash-chain entry.
- **EV-06 — EventLedger helper is main-schema scoped.** A future AQIL projection must not accidentally write into AQIL's main database when intending WI-OPS.

Recommended sequence: define a metadata-only crosswalk; use a durable AQIL outbox and idempotent projector rather than pretending there is one transaction across both store files; decide whether ExternalProviderRegistry should append to WI-OPS EventLedger within its existing transaction; preserve Founder-Personal's privacy boundary and separate ledger; then remediate catalog event trigger coverage through a full DDL audit. No event history is rewritten by this audit.

## 7. Evidence limits and execution status

This is static source inspection tied to the exact source blob identities in the machine-readable crosswalk. No database was opened, no event count was queried, and no journal mode, external process, direct-SQL writer, crash boundary or restore was tested. The reviewed sources do not prove that no external wrapper records additional events.

No behavioural tests, test discovery or collection were run. No provider, runtime, worker, polling loop, database, backup, restore, migration, deployment or external operation was activated. Provider catalogs remain disabled; global quiescence remains unavailable and activation remains disabled.


## 8. AXIOM-160 per-object DDL cross-check

The recursive DDL-aware scanner was extended and its exact-HEAD Push and PR workflows succeeded at `29abce8fffce64b6ec33e77e829c9a5ee4c17e2c`. The resulting artifact (`16907832275`, run `49598031677`) contains 662 per-object DDL candidates: 312 tables, 69 indexes and 281 triggers; 616 CREATE, 45 ALTER and 1 DROP. Eight object identifiers remain dynamic/unresolved; one dynamic `PRAGMA user_version` assignment is also recorded. All 174 Python files and 9 PowerShell files were parsed/scanned with zero parse errors.

For `InstitutionalMarketDataCatalog`, the inventory identifies `aqil_market_catalog_events` at line 40, but no trigger targets that table anywhere in the generated DDL object records. The same constructor creates triggers only for `aqil_data_providers`, `aqil_instruments` and `aqil_dataset_manifests`. EV-02 is therefore upgraded to **CONFIRMED_SOURCE_BOOTSTRAP_OMISSION_RUNTIME_DB_SCHEMA_UNVERIFIED**. This confirms the omission in reviewed source bootstrap code; it does not prove that every existing AQIL database lacks a manually or historically installed trigger.

The dynamic trigger in `AQILPaperPortfolio` is a different case. Its fixed table tuple explicitly includes `aqil_paper_events`, and the loop emits both UPDATE and DELETE triggers. The scanner marks the interpolated identifier unresolved, but manual inspection resolves that specific loop. The explicit triggers for `aqil_experiment_events` and `aqil_research_run_events` are also present. The two AQIL risk tables remain immutable record tables, not event streams.

The new inventory also found a subsystem-local assignment to `PRAGMA user_version` in `accounting.py:150`, with the value supplied by `self.SCHEMA_VERSION`. This does not constitute a central WI-wide schema migration registry, but the historical migration matrix must be read with this local versioning evidence in mind.

The scan remains static and regex-based. It does not inspect `sqlite_master`, historical database files, runtime-applied DDL or external schema provisioning. Eight dynamic DDL candidates require further manual resolution; the DDL scanner tests remain AUTHORED / NOT_RUN.


## 9. AXIOM-162 source remediation of EV-02

The missing catalog-event immutability guard identified above has been remediated in source commit `284344e4bc2aaac3ff7212e2a1c6c0a0cf7fb3fa`. The current `InstitutionalMarketDataCatalog` bootstrap now creates `aqil_catalog_events_immutable_update` and `aqil_catalog_events_immutable_delete` with `CREATE TRIGGER IF NOT EXISTS`.

A regression `test_catalog_event_log_is_append_only` was added to verify that UPDATE and DELETE both raise `sqlite3.IntegrityError`. It remains **AUTHORED / NOT_RUN**. This changes EV-02 to `SOURCE_BOOTSTRAP_REMEDIATED_RUNTIME_DB_SCHEMA_UNVERIFIED`. No historical or deployed AQIL database was opened, inspected or migrated; those files remain outside this source-only remediation.
