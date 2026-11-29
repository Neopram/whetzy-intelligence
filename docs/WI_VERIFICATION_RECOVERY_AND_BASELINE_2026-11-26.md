# WI verification recovery — baseline and CI diagnosis (2026-11-26)

## Objective

Recover a reproducible zero-cost verification path before changing the security/persistence packages in Cycle 4. This is a verification-only investigation. No source, test, workflow or runtime configuration was modified.

## Pinned implementation target

- Repository: `Neopram/whetzy-intelligence`
- PR #14: open, Draft, unmerged.
- Branch: `feature/master-continuation-execution-program`
- Exact head: `92ebebbc5a0a4a8bf793e68b3c3eedd0f150b3c4`
- `scripts/verify_local.py` blob: `2f660778f3a6459b295f03021b069eedcaa41225`
- `pyproject.toml` blob: `41f39c89e237a676e9fc4b2f98947133b4da7d38`
- `.github/workflows/ci.yml` blob: `1d2017e9a87402d50502858f3b09060db51cb8f2`

The PR head was re-read immediately before the inspection and matched the pinned SHA. PR #14 remains on base `feature/ten-leap-institutional-platform`; no base/head changes were made.

## 1. CI failure root-cause evidence

Workflow run: [45812099378](https://github.com/Neopram/whetzy-intelligence/actions/runs/45812099378)  
Job: [139882280646](https://github.com/Neopram/whetzy-intelligence/actions/runs/45812099378/job/139882280646)

The GitHub Actions run and job payloads show:

- Event: `push`
- Head SHA: exact PR #14 head `92ebebbc5a0a4a8bf793e68b3c3eedd0f150b3c4`
- Job conclusion: `failure`
- Job created: 2026-11-26T11:36:23Z
- Job started: 2026-11-26T11:36:23Z
- Job completed: 2026-11-26T11:36:25Z
- Runner labels: `ubuntu-latest`
- `runner_id: 0`
- `runner_name: ""`
- `runner_group_id: 0`
- `runner_group_name: ""`
- `steps: []`

The separate job-steps endpoint also returned no step summaries. The job-log endpoint returned `BlobNotFound`.

**Diagnosis:** strong evidence of a runner-assignment / pre-job infrastructure failure. The job did not reach any declared workflow step. This run is not evidence that compilation, JSON validation, JavaScript syntax or Python tests failed. It is also not a passing test run.

This narrows the cause substantially, but does not establish why GitHub failed to allocate a runner. The precise platform-side reason is not available in the returned payload.

## 2. Workflow trigger analysis

The pinned workflow defines:

- `push` on `main`, `bootstrap/**`, `architecture/**`, `feature/**`, `research/**`.
- `pull_request` only when the target branch is `main`.
- Manual `workflow_dispatch`.
- `runs-on: ubuntu-latest`.
- Eight-minute job timeout.

PR #14 targets `feature/ten-leap-institutional-platform`, not `main`. Therefore the PR event trigger does not match PR #14's current base. However, the observed failing run was a `push` event on the `feature/master-continuation-execution-program` branch, which does match `feature/**`. The trigger mismatch does not explain this particular run's runner allocation failure.

Do not change workflow triggers as a speculative fix. First obtain a valid runner execution or an authoritative platform diagnostic.

## 3. Exact verification sequence

The local script executes, in order:

1. `python -m compileall -q src tests`
2. Parse every `config/**/*.json` file using the standard library.
3. `node --check ui/app.js`
4. `PYTHONPATH=src python -m unittest discover -s tests -v`

The script itself does not install dependencies. It invokes only Python standard-library modules plus Node.js. The Python unit suite is explicitly standard-library unittest, not pytest.

The pinned workflow performs the same four checks with Python 3.12 and Node.js 20. The script's module docstring also says Python 3.12+ and Node.js 20+.

## 4. Runtime/version metadata discrepancy

Pinned `pyproject.toml` declares `requires-python = ">=3.11"`, while the verification script and CI pin Python 3.12. This is not proven to be a defect: the package metadata may describe the runtime compatibility target while CI currently verifies only Python 3.12. But the compatibility claim for Python 3.11 is not established by this workflow.

Do not silently change the minimum Python version. A separate compatibility decision should either:
- add an explicit Python 3.11 verification matrix if 3.11 remains supported; or
- raise the package minimum to 3.12 only after inspecting syntax/API use and documenting the compatibility decision.

The local tool container reports Python 3.13.5 and Node.js 22.16.0, but **the repository checkout is not present in this execution environment**. Those version strings are environment inventory only; no WI command could be run against the exact repository tree.

## 5. Tooling limitation and next verification route

The GitHub connector can inspect repository files and workflow metadata, but it does not provide a checked-out working tree or a local process runner. The current execution container has no mounted WI repository. Therefore the exact local command cannot be honestly reported as executed.

The connector's `fetch_commit_workflow_runs` wrapper returned an empty list for the SHA because it filters to PR-triggered runs, while the direct Actions run resource confirms the relevant event was `push`. For future run discovery, inspect the Actions run resource / branch run collection rather than treating an empty wrapper response as proof that no run exists.

No rerun or `workflow_dispatch` was initiated. A new hosted execution would be an external runner action and the existing failure is a platform runner-allocation issue; avoid repeatedly dispatching jobs without an authorized/available runner and a reason to expect the allocation issue to be resolved.

## 6. Baseline status

| Check | Status | Evidence |
|---|---|---|
| Workflow definition inspected | VERIFIED_STATIC | Exact workflow blob above |
| Verifier script inspected | VERIFIED_STATIC | Exact script blob above |
| Runner allocation diagnosis | VERIFIED_STATIC | runner_id 0, empty runner, zero steps |
| Python compileall | NOT_EXECUTED | No checkout/process run |
| JSON validation | NOT_EXECUTED | No checkout/process run |
| JavaScript syntax | NOT_EXECUTED | No checkout/process run |
| unittest suite | NOT_EXECUTED | No checkout/process run |
| Full local verifier | NOT_EXECUTED | No checkout/process run |
| CI test result | NOT_OBSERVED | Job failed before steps; not a test failure |
| Independent verification | PENDING | Requires real runner/checkout |

**Baseline status: BLOCKED — infrastructure / execution environment.** There is no code-level test baseline yet. No source/test changes were made and no tests passed or failed at test level.

## 7. Safe next actions

1. Obtain a real local checkout at exact SHA `92ebebbc5a0a4a8bf793e68b3c3eedd0f150b3c4` on a machine with Python 3.12+ and Node.js 20+; run `python scripts/verify_local.py` and preserve full stdout/stderr and exit code.
2. If using GitHub Actions, first establish that an eligible `ubuntu-latest` runner is available; then run the workflow once and preserve job metadata, step summaries and logs. Do not treat another runner-allocation failure as a test failure.
3. Record results per check, not only an aggregate PASS/FAIL.
4. Only after a baseline exists, begin Cycle 4.1. If a security fix must precede the full suite, isolate the smallest bootstrap/test-enabling change and document the exception.
5. After each of 4.1, 4.2 and 4.3, run focused tests and the complete verifier on the new exact commit; compare against the baseline.

## Safety and scope

- No changes to `main`, PR #14 source, tests, workflow or runtime configuration.
- No PR merge, rebase, retarget, force-push or branch deletion.
- No hosted rerun, manual workflow dispatch, paid runner or external provider activation.
- No changes to CoordinationFabric, RuntimeHost, ArtifactVault, Founder snapshots or Contribution Facade.
- No test execution or PASS claim.
