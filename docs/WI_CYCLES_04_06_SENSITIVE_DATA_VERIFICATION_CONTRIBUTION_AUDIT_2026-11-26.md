# WI Cycles 4–6 — Sensitive Data, Verification and Contribution Facade Audit
**Date:** 2026-11-26  
**Repository:** Neopram/whetzy-intelligence  
**Implementation snapshot:** PR #14, branch feature/master-continuation-execution-program, HEAD 92ebebbc5a0a4a8bf793e68b3c3eedd0f150b3c4  
**Audit branch:** audit/wi-code-reality-and-closure-plan  
**Governing process:** WI 2.1 Master Implementation Directive.

## Executive status

This three-cycle block completed source-level inspection and evidence reconciliation. It did **not** close the code-remediation scope of Cycle 4, and no tests are reported as executed. The source changes needed for encryption, approval resolution and crash recovery are security-sensitive; without a reviewed provider contract, exact decision semantics and an executable pinned-SHA test environment, writing speculative code would violate the preservation and evidence rules.

| Cycle | Scope | Result | Acceptance |
|---|---|---|---|
| 4 | Confidential coordination, exact Owner approval resolution, Vault/snapshot recovery, contribution boundary | Findings confirmed; remediation design and blockers recorded | BLOCKED, A0 |
| 5 | Pinned verification / CI execution path | Current workflow and failed run evidence inspected; no valid test execution/logs available | BLOCKED, A0 |
| 6 | Contribution projection and integrity facade | Owner-authenticated, read-only path statically traced; no financial/permission side effects found in inspected path | AUDITED, A0; execution pending |

No source code, tests, production configuration or external services were modified in this block. No PR was merged, rebased, force-pushed, retargeted or closed. Main and the separate Whetzy repository were not changed.

## Cycle 4 — Sensitive data and persistence recovery

### 4.1 Coordination confidentiality at rest

**Source evidence**
- `src/wi/coordination.py`, blob `299a12165c5f1031e953e4754c46fc0148d78d0e`, 181 lines.
- `src/wi/mission_control.py`, blob `306bb2a38862225f6edb1db6ff6d944d6665c2c8`, 3,615 lines.
- `tests/test_coordination.py`, blob `4fbd90f4911a72efa2ccb69fe9760f16e8de50bd`, 82 lines.

**Confirmed**
- CoordinationFabric persists subject, body and evidence_refs as ordinary SQLite text/JSON. Its constructor has no encryption-provider argument and no encrypted envelope/version field.
- The append-only EventLedger event also includes the plaintext subject in its payload. Hiding message bodies from the ledger is not sufficient while subject text is still copied there.
- Mission Control constructs CoordinationFabric without an encryption provider (source near line 3,597). Owner-authenticated inbox/thread routes expose decrypted/plaintext message values to the Founder UI; the route gate protects access in transit but does not protect the database or backups at rest.
- This is a separate coordination service from AgentMailbox. The PR description's encrypted-mailbox statement must not be used as evidence that CoordinationFabric is encrypted.
- Existing coordination tests assert plaintext round-trip behavior and therefore need to be updated alongside any at-rest protection change.

**Disposition:** P0 confidentiality remediation; not implemented in this block.

**Required implementation contract**
1. Reuse an approved encryption provider interface already used by ArtifactVault/AgentMailbox; do not invent cryptography or store a new static key.
2. Inject the provider through the real composition path. If absent, fail closed for sensitive send/read operations; no plaintext fallback.
3. Encrypt subject, body and evidence references before SQLite persistence. Bind ciphertext to message ID, field name and format version; reject swaps, truncation and invalid authentication tags.
4. Remove plaintext subject from EventLedger payloads; retain only a digest, message metadata and evidence count.
5. Define migration behavior for historical plaintext rows. Without a provider, mark them restricted and deny content reads. With a reviewed provider, migrate all rows atomically and append metadata-only migration events. A partial migration must roll back.
6. Update Mission Control, OwnerCoordinationBridge, backup/restore and retention tests; prove no sensitive strings remain in DB, WAL, ledger, logs or backup files.
7. Do not enable the service until production key provisioning, rotation, backup and recovery are independently reviewed.

### 4.2 Runtime principal approval reference resolution

**Source evidence**
- `src/wi/runtime_host.py`, blob `0f764d557adc4ed0b1d07d476e146ae694369c7c`, 623 lines.
- `src/wi/policy.py`, blob `ec59890a6893e26ec189a1f018aeb6197b5970a2`, 295 lines.

**Confirmed**
- RuntimeHost validates that each enabled principal has a non-empty string `owner_approval_ref`; it does not resolve that reference to a persisted approval/ratified decision.
- The PolicyEngine does contain an exact-action approval registry. Its action_approvals record binds mission, agent, resource, operation, payload digest, target, scope, nonce, approver session nonce and expiry. authorize() checks the exact action, approver Owner session validity/revocation, expiry, replay/consumption and amount/quantity ceilings.
- That exact-action registry is not a runtime-principal admission registry. It cannot safely be treated as resolving a bare runtime manifest reference because the principal contract is agent ID + runtime version + department grants + skill grants, not a single action payload.
- RuntimeHost performs the non-empty reference check before the later PolicyEngine/InstitutionalGovernanceEngine composition. No ratified-decision lookup is performed at the admission point.

**Disposition:** P0 authority-resolution gap; not implemented in this block.

**Required implementation contract**
1. Reuse the existing institutional governance/Owner decision source of truth where its schema can express a principal-admission decision; do not add a parallel approval registry without an ADR proving necessity.
2. Resolve the reference at host construction and again at activation/admission. Match FGT approver, decision status/ratification, principal identity, runtime version, exact department/skill grants, decision digest, scope, expiry and revocation.
3. Treat missing, draft, unratified, expired, revoked, mismatched or replayed decisions as deny.
4. Make decision lookup read-only and preserve the existing default-dormant posture.
5. Add positive and negative integration tests for forged refs, wrong principal, altered department/skill, wrong version, draft/unratified decision, expiry, revocation and valid FGT ratification.
6. Do not confuse this gate with R3/R4 exact-action approval; both controls have distinct purposes.

### 4.3 Artifact Vault crash recovery

**Source evidence**
- `src/wi/artifact_vault.py`, blob `64e994c0a865b35f3a0c9659dd65e92214713970`.
- `tests/test_artifact_vault.py`, blob `98a9a4ea489d7df72f6b506d89981ac65f2b8bfa`.

**Confirmed**
- Vault writes ciphertext to a temporary file and atomically renames it to the content-addressed .enc path before inserting the protected_artifacts row and EventLedger event in a SQLite transaction.
- Ordinary exceptions attempt to remove the newly created file. A process/power failure between filesystem rename and SQLite commit can leave an unindexed ciphertext file; there is no startup reconciliation path in the inspected implementation.
- Metadata commit and filesystem durability are not one atomic transaction. This is a cross-store recovery problem, not an ordinary exception cleanup problem.

**Disposition:** P1 recovery remediation; not implemented in this block.

**Required implementation contract**
- Add an Owner-only read-only inventory of missing indexed files, unindexed ciphertext and abandoned temp files.
- Never delete unindexed files automatically; quarantine or report them with hashes and timestamps.
- For missing indexed ciphertext, disable the metadata entry atomically and append a recovery event; do not fall back to plaintext or infer replacement content.
- Recovery must be idempotent and preserve legal holds, ACLs, data class, retention and ledger history.
- Add deterministic crash-injection tests around file rename, budget settlement, DB insert and ledger append.

### 4.4 Founder Personal snapshot cross-store recovery

**Source evidence**
- `src/wi/founder_portfolio_snapshots.py`, blob `898a6f8c49ba55120dbaebf75c1f8ba86b8cb394`.
- `tests/test_founder_portfolio_snapshots.py`, blob `cc88fbb65c870fd14f29af987c4208fcfe656072`.

**Confirmed**
- FounderPortfolioSnapshotRegistry calls the encrypted Vault put operation first, then inserts snapshot metadata and a Founder Personal event in a separate SQLite transaction.
- A process interruption after the Vault commit but before the snapshot metadata transaction leaves an enabled, encrypted, FGT-only artifact without a snapshot registry row.
- The snapshot registry is immutable after insertion. Recovery must therefore be an explicit Owner action that reconstructs a missing row from a validated original envelope; it must not mutate an existing snapshot.
- The current tests cover encrypted intake, Owner-only read and plaintext absence in the personal DB, but do not cover process-interruption/orphan recovery.

**Disposition:** P1 recovery remediation; not implemented in this block.

**Required implementation contract**
- Owner-only candidate listing must reveal metadata/digests only, not raw source payload.
- Recovery must verify FGT-only Vault metadata, department/data class, encrypted envelope format, source SHA-256, timestamps, currency and pseudonym digest.
- Use deterministic/idempotent recovery identity; reject duplicate or malformed artifacts; never infer or broaden agent ACLs.
- Keep FOUNDER_PERSONAL physically/logically separate from WI_OPERATING.

## Cycle 5 — Pinned verification and CI reality

**Source evidence**
- PR #14 exact HEAD: `92ebebbc5a0a4a8bf793e68b3c3eedd0f150b3c4`.
- `.github/workflows/ci.yml`, blob `1d2017e9a87402d50502858f3b09060db51cb8f2`.
- `scripts/verify_local.py`, blob `2f660778f3a6459b295f03021b069eedcaa41225`.
- `pyproject.toml`, blob `41f39c89e237a676e9fc4b2f98947133b4da7d38`.

**Workflow contract**
- CI runs on Ubuntu, Python 3.12 and Node 20.
- Steps: compileall for src/tests; parse all versioned JSON; Node syntax check for ui/app.js; full standard-library unittest discovery.
- Push triggers include feature/**; pull_request trigger targets only main; workflow_dispatch exists.
- PR #14 targets feature/ten-leap-institutional-platform, not main. Therefore its pull_request event is not covered by the workflow's PR base filter. Push events on the feature branch do trigger the workflow, as the recorded run demonstrates.
- pyproject declares Python >=3.11, while the verification script documents Python 3.12+ and Node 20. The actual CI pins 3.12/20; local instructions should match the supported CI baseline.

**Observed runs**
- Run 45812099378 for exact HEAD 92ebebbc5a0a4a8bf793e68b3c3eedd0f150b3c4: completed FAILURE. Job 139882280646 reported no step summaries; log download returned BlobNotFound.
- Run 45812005388 for commit 7f462f82f1a27efdf71a4148ad6833a2456c9364: completed FAILURE. Its logs were also unavailable in the connector inspection.
- These results establish failed workflow conclusions, but do not establish whether Python tests failed, a runner failed to start, or setup failed. No cause is invented.
- No local checkout/runtime is available through the current GitHub connector session. The script exists, but it was not run here. No workflow rerun or hosted runner was triggered because it could consume hosted compute and no paid runner activation was authorized.

**Result:** NOT EXECUTED. No test PASS. No CI green evidence. A valid local zero-cost run on the exact checkout is still required:
`python scripts/verify_local.py` with Python 3.12+ and Node 20, followed by focused security tests and raw output retention. The test run must be pinned to the exact SHA and its environment captured.

## Cycle 6 — Contribution projection and integrity facade

**Source evidence**
- `src/wi/agent_contribution_projection.py`, blob `165fd88a97420ca86dc06d1c1bb86eaf3c0d14bc`.
- `src/wi/contribution_integrity.py`, blob `695d9b4c2aa6628e9d164ba0b19db9c57a8f1c13`.
- `src/wi/agent_economy_policies.py`, blob `bc2c9e75b42da95de59349c9bbd69aacba1acf97`.
- `src/wi/mission_control.py`, blob `306bb2a38862225f6edb1db6ff6d944d6665c2c8`.
- Tests: `tests/test_agent_contribution_projection.py` blob `b590a609e32f8a42e22b2ff63a73b905ec58afdb`; `tests/test_contribution_integrity.py` blob `ca2ac441f64f8a1d002fa0833751bb29df7321b5`.

**Confirmed**
- The contribution projection and integrity analyzer require OwnerSessionAuthority and verify the authenticated FGT Owner session in the service itself.
- Mission Control endpoints for /api/owner/economy/contributions and /api/owner/economy/integrity first require Owner token, then require role OWNER and actor_id FGT, then pass the token into the service for a second Owner-session verification.
- RuntimeHost constructs these projections only when Owner session authority is available and the configured Owner is FGT. They read the canonical append-only EventLedger; no second contribution ledger is introduced by these projections.
- Projection labels points as non-financial, keeps VOID evidence separate, reports reputation as NOT_COMPUTED and hard-codes no permission or financial entitlement from merit.
- Integrity signals are triage prompts only; automatic sanctions, score changes and permission changes are false.
- AgentEconomyPolicyRegistry methods also verify the Owner session; approved policy state is explicitly APPROVED_FOR_SIMULATION_ONLY and award execution remains DISABLED.
- The inspected PR #14 tree does not contain src/wi/agent_economy.py or a class named ContributionLedger. Earlier references to that path/class are stale for this pinned branch; current relevant surfaces are the three modules listed above.
- Existing tests cover forged/invalid Owner session, bounded limits, void separation, self-review, reciprocal review, duplicate evidence and reviewer concentration. They are authored, not executed.
- With the current empty runtime-principal manifest, the attached projection may have an empty agent list; service existence is not proof of an active workforce or real contributions.

**Disposition:** static authorization/data-boundary review complete at A0. No new code required by the inspected façade itself. Remaining checks: run tests, verify runtime host composition with empty and non-empty principals, test anonymous/Agent/Owner HTTP outcomes on exact SHA, and independently inspect EventLedger actor attribution and all contribution-write paths.

## Three-cycle conclusion and next executable sequence

1. **Cycle 4 remains BLOCKED** pending approved encryption injection, exact ratified-decision resolution and non-destructive recovery design/tests. The code was intentionally not patched speculatively.
2. **Cycle 5 remains BLOCKED** pending an exact-SHA local verification run or a confirmed zero-cost runner with accessible logs.
3. **Cycle 6 is AUDITED at A0**; it is not TESTED, VERIFIED or ACCEPTED.
4. Next: first resolve Cycle 4.1 coordination encryption contract and provider injection; then Cycle 4.2 reuse the existing ratified governance decision source for runtime-principal approval; then Cycle 4.3 Vault/snapshot recovery. Run focused tests and the full zero-cost script on the resulting pinned SHA before declaring any of these complete.
5. Do not enable runtime principals, providers, external actions, finance, custody, wallet, trading or token paths. Keep PR #14 and #23 Draft and unmerged.
