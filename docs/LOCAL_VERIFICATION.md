# WI local verification — exact-SHA acceptance gate

WI does not depend on GitHub Actions, hosted runners, paid CI minutes, or a CI subscription. The required acceptance evidence is a reproducible local run by the Owner/reviewer on the exact commit being considered.

## Requirements

- Python 3.12
- Node.js 20 or newer
- No third-party Python packages are required by the verification runner
- No API keys, provider accounts, external services, network access, or paid tools are required

## Windows PowerShell — recommended

From the repository root:

```powershell
.\scripts\verify_wi.ps1
```

The script pins Python 3.12 via the Windows py launcher, checks Node.js 20+, compiles all source/tests, parses every versioned JSON configuration, checks ui/app.js syntax, and runs the complete standard-library unit and HTTP contract suite.

## Cross-platform alternative

```powershell
python scripts/verify_local.py
```

This uses the active Python interpreter (3.12+) and performs the same four verification stages.

## Verify the exact PR branch before running

Do not overwrite local changes. First inspect the existing checkout and branch:

```powershell
git status --short --branch
git rev-parse --show-toplevel
git fetch origin
git switch wi/engineering-engine-bootstrap-2026-11-26
git pull --ff-only
git rev-parse HEAD
```

If the local branch does not exist, create a tracking branch only after confirming the working tree is clean:

```powershell
git switch --track origin/wi/engineering-engine-bootstrap-2026-11-26
git rev-parse HEAD
```

The SHA printed by git rev-parse HEAD must match the exact SHA named in the current WI continuation status and PR #24 before the result is accepted. If the branch advances after the test run, the run does not verify the new SHA and must be repeated.

## Evidence rules

- A test is AUTHORED when it exists in the repository.
- A test is EXECUTED only when the command ran and its exit code/output was captured.
- A test is PASSED only when that execution completed successfully.
- A commit, PR mergeability, syntax inspection, or historical workflow result is not a test pass.
- A local pass does not prove production readiness, provider connectivity, multi-host behavior, security certification, backup restoration, or deployment.
- Record the exact SHA, machine/runtime versions, exact command, timestamp, exit code, test count and concise output summary.
- Never paste secrets, tokens, personal data or provider responses into verification logs or PR comments.

## GitHub Actions policy and current limitation

GitHub Actions remains optional and must not trigger paid billing or runner activation without explicit Owner approval. Recent Actions jobs on this PR have been created but failed before exposing runner assignment or test steps. That is not a test result.

The full verification suite has not been executed by this review environment. Therefore the controls and regression tests remain source-reviewed/authored, not test-verified. PR #24 must remain Draft until an exact-SHA local run is recorded and independently reviewed.
