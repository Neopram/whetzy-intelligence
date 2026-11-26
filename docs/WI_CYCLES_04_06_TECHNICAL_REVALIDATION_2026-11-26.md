# WI continuation — cycles 4.1–6.1 technical revalidation (2026-11-26)

## Scope and pinned state

This addendum revalidates the outstanding work after the WI 2.1 Master Implementation Directive was added. It does not replace the 12-wave / 18-capability programme and does not accept any capability.

- Audit branch before this addendum: `9cab519ba73822b918dd2fc662256be64e6d4b83`.
- Implementation branch PR #14: `feature/master-continuation-execution-program`, HEAD `92ebebbc5a0a4a8bf793e68b3c3eedd0f150b3c4`.
- Canonical transformation candidate PR #20: HEAD `916a6c7e887b3d1601d18f81725763cade89d07d`.
- Main: `bb51d49097b9f0c00734f32b4b05570a9b5349ec`.
- PR #14/#20/#23 remain open; no merge, retarget, rebase, force-push, main write, deployment or external operation was performed.

## Cycle 4.1 — Coordination confidentiality

### Corrected distinction

The prior report grouped two different message systems too broadly. `src/wi/mailbox.py` has an injected encryption provider, a protection readiness check, fail-closed payload operations and an existing legacy-row encryption path. That does **not** secure `src/wi/coordination.py`.

Pinned source evidence:

- `src/wi/coordination.py`: blob `299a12165c5f1031e953e4754c46fc0148d78d0e`.
- `tests/test_coordination.py`: blob `4fbd90f4911a72efa2ccb69fe9760f16e8de50bd`.
- `src/wi/mailbox.py`: blob `e3300ad5595852960a39885ffe93060f6f56a3ba`.

CoordinationFabric currently persists `subject`, `body` and `evidence_json` as plaintext SQLite columns. The `coordination.message_sent` ledger event also includes the plaintext subject. The tests explicitly exercise the plaintext implementation and currently construct CoordinationFabric without an encryption provider. This is a separate confidentiality gap from the encrypted mailbox.

### Safe remediation contract

1. Add an injected encryption-provider interface to CoordinationFabric; do not generate or store a new key in WI.
2. Encrypt the complete message payload (subject, body and evidence references), not just the body.
3. Keep only routing/state metadata and a digest in SQLite and the append-only EventLedger.
4. Fail closed for payload writes/reads if no provider is configured.
5. Provide an explicit, authenticated FGT-only migration for historical plaintext rows. Do not silently migrate on process startup and do not erase old records.
6. Make migration atomic and idempotent; verify ciphertext can be decrypted and its canonical digest matches before marking the row migrated.
7. Update tests with a test-only cipher and negative cases. A test cipher is not a production encryption provider.

No production provider is currently configured in the inspected RuntimeHost factory. Therefore the provider adapter and its approved key-management source remain prerequisites. No source patch or data migration was performed in this revalidation.

**Status:** BLOCKED / A0. Code gap reproduced statically; no fix or tests executed.

## Cycle 4.2 — Owner approval reference resolution

Pinned evidence:

- `src/wi/runtime_host.py`: blob `0f764d557adc4ed0b1d07d476e146ae694369c7c`.
- `src/wi/policy.py`: blob `ec59890a6893e26ec189a1f018aeb6197b5970a2`.
- `src/wi/institutional_governance.py`: blob `90619eb379ba235df543a7611f82dd06babac6a0`.
- `config/runtime_principals.json`: blob `956869b652a3544cba799ff6ff220ca283d1619f`.

RuntimeHost validates that an enabled principal's `owner_approval_ref` is a non-empty string. The inspected check does not resolve that reference to a persisted, FGT-ratified, active decision. PolicyEngine's `action_approvals` table is a different mechanism: it binds one-time R3/R4 action approvals to exact action fields, digest, nonce, session nonce and consumption state. It must not be conflated with approval to admit a runtime principal.

InstitutionalGovernanceEngine persists governance resolutions and a separate Owner ratification path, but the inspected code does not establish a verified join from a runtime principal's approval reference to a specific ratified resolution and the exact principal manifest digest.

The current `runtime_principals.json` contains an empty `principals` list, so this is a latent admission-control defect rather than evidence of currently active agent principals. Profiles with `runtime_version=unassigned` are not active principals.

### Safe remediation contract

- Define a typed, immutable runtime-admission decision record with exact agent ID, profile/version, department, skill set/grants digest, manifest digest, scope, decision status, FGT ratifier, timestamp and revocation/expiry semantics.
- Resolve every configured `owner_approval_ref` against that record at provisioning time; reject missing, draft, non-ratified, expired, revoked or digest-mismatched decisions.
- Keep this admission decision distinct from per-action R3/R4 approvals.
- Do not infer approval from a docket string or non-empty reference.
- Add negative tests for unknown, pending, revoked, expired, wrong-agent, wrong-version and changed-manifest references.

No authority model or approval registry was changed because the canonical source-of-truth join and schema migration need an explicit design against the existing governance service. No agent principal was activated.

**Status:** BLOCKED / A0. Admission gate currently checks presence, not demonstrated decision resolution; no test executed.

## Cycle 4.3 — Vault and Founder Personal recovery

Pinned evidence:

- `src/wi/artifact_vault.py`: blob `64e994c0a865b35f3a0c9659dd65e92214713970`.
- `tests/test_artifact_vault.py`: blob `98a9a4ea489d7df72f6b506d89981ac65f2b8bfa`.
- `src/wi/founder_portfolio_snapshots.py`: blob `898a6f8c49ba55120dbaebf75c1f8ba86b8cb394`.
- `tests/test_founder_portfolio_snapshots.py`: blob `cc88fbb65c870fd14f29af987c4208fcfe656072`.

ArtifactVault writes ciphertext to the filesystem, then inserts metadata and appends the ledger event in a separate SQLite transaction. Its exception handler removes a newly created file for ordinary exceptions, but a process crash between file replacement and metadata commit bypasses that handler. This can leave an orphan ciphertext file. The inverse case (metadata with missing/corrupt file) also needs explicit detection.

FounderPortfolioSnapshotRegistry writes the encrypted artifact through the Vault and then writes the snapshot metadata/event in a separate SQLite transaction. A process crash between those stages can leave a valid Vault artifact with no snapshot registry row.

### Safe remediation contract

- Add read-only reconciliation first: classify referenced, orphaned, missing, corrupt and temporary files by content hash; never expose plaintext.
- Make the preview deterministic and Owner-only; report counts and opaque hashes only.
- Provide a separately authorized repair operation that can quarantine an orphan, never silently delete it. Do not infer a snapshot row from ciphertext unless all metadata can be verified.
- Add a stable operation/idempotency ID so snapshot creation can be reconciled after restart.
- Test crash injection at each boundary, repeated reconciliation, corrupt/missing file cases, legal holds, and no-deletion/no-cross-compartment invariants.

No recovery operation or file deletion was performed. No crash-injection test was executed.

**Status:** BLOCKED / A0. Recovery design specified; code and tests remain pending.

## Cycle 5 — Verification evidence

- `scripts/verify_local.py`: blob `2f660778f3a6459b295f03021b069eedcaa41225`.
- PR #14 HEAD: `92ebebbc5a0a4a8bf793e68b3c3eedd0f150b3c4`.
- Workflow run: [45812099378](https://github.com/Neopram/whetzy-intelligence/actions/runs/45812099378).
- Job: [139882280646](https://github.com/Neopram/whetzy-intelligence/actions/runs/45812099378/job/139882280646), `unit-tests`, conclusion `failure`.
- GitHub returned an empty step-summary list for the job. Downloaded logs returned `BlobNotFound`.

This establishes that the workflow job ended in FAILURE. It does **not** establish that the Python tests ran or failed, nor does it identify a runner/root cause. No test command was executed in this session. The local script requires Python 3.12+ and Node.js 20+; those runtimes were not available to execute from the GitHub connector session. No workflow rerun was triggered because it would be an external hosted execution with resource/billing implications.

**Status:** BLOCKED / A0. No TESTED or PASS claim.

## Cycle 6 — Contribution facade and non-financial boundary

Pinned evidence:

- `src/wi/agent_contribution_projection.py`: blob `165fd88a97420ca86dc06d1c1bb86eaf3c0d14bc`.
- `src/wi/contribution_integrity.py`: blob `695d9b4c2aa6628e9d164ba0b19db9c57a8f1c13`.
- `src/wi/agent_economy_policies.py`: blob `bc2c9e75b42da95de59349c9bbd69aacba1acf97`.

The inspected contribution projection and integrity analyzer require an authenticated FGT Owner session for their read operations and use the existing EventLedger as the history source. The policy registry is Owner-gated and describes non-financial recognition/simulation only: no transferability, tokenization, financial value, permission grants or award execution. No second contribution ledger or settlement path should be introduced.

The current tree does not contain `src/wi/agent_economy.py` or a `ContributionLedger` class. Any prior instruction referencing that path is stale and must be superseded.

Remaining work is to test every Mission Control route that exposes these services, ensure principal identity is derived from the verified session rather than caller-supplied actor IDs, and verify no mutation endpoint can turn reputation into a permission grant, payable or transfer.

**Status:** AUDITED / A0. Static evidence only; tests not executed.

## Overall result and next order

| Package | Status | What is still required |
|---|---|---|
| 4.1 Coordination confidentiality | BLOCKED / A0 | Provider adapter, encrypted payload schema, explicit legacy migration, tests |
| 4.2 Runtime admission approval | BLOCKED / A0 | Ratified decision resolver bound to principal + manifest digest, revocation/expiry tests |
| 4.3 Vault/snapshot recovery | BLOCKED / A0 | Read-only reconciliation, quarantine repair, crash-injection tests |
| 5 Verification | BLOCKED / A0 | Run `python scripts/verify_local.py` locally on exact SHA; capture outputs |
| 6 Contribution facade | AUDITED / A0 | Route-level identity/authorization regression and independent review |

No code or tests were changed in this revalidation. No test was executed or passed. No provider, wallet, bank, paid runner, external service, deployment or production operation was activated. Main and Whetzy remain untouched; PRs remain unmerged.

**Next executable package:** 4.1 design/implementation after an approved encryption provider interface is identified. In parallel, prepare 4.2's typed admission-decision contract without activating principals. Do not start a framework migration or install optional technologies as a substitute for these foundations.
