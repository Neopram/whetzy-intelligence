# WI local verification (zero-cost)

WI does not depend on GitHub Actions, hosted runners, paid CI minutes, or a CI subscription. The repository's supported verification path is a local, reproducible command executed by the owner or reviewer on a trusted workstation.

## Requirements

- Python 3.12 or newer
- Node.js 20 or newer (only used for JavaScript syntax validation)
- No third-party Python packages are required by the verification runner
- No API keys, provider accounts, external services, network access, or paid tools are required

## Run the full verification suite

From the repository root:

```powershell
python scripts/verify_local.py
```

The script performs, in order:

1. Python bytecode compilation for `src` and `tests`.
2. Parsing of every versioned JSON file under `config/`.
3. JavaScript syntax validation of `ui/app.js` using `node --check`.
4. The complete standard-library unit and HTTP contract test suite using `unittest`.

The command exits non-zero if any required check fails or Node.js is unavailable. It prints each step separately and does not suppress test output.

## Narrow diagnostic commands

```powershell
python -m compileall -q src tests
python -c "import json; from pathlib import Path; files=list(Path('config').rglob('*.json')); [json.loads(p.read_text(encoding='utf-8')) for p in files]; print(f'Validated {len(files)} JSON files')"
node --check ui/app.js
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

## Evidence rules

- A test is **AUTHORED** when it exists in the repository.
- A test is **EXECUTED** only when the command ran and its exit code/output was captured.
- A test is **PASSED** only when that execution completed successfully.
- A commit, PR mergeability, syntax inspection, or historical workflow result is not a test pass.
- A local pass does not prove production readiness, provider connectivity, multi-host behavior, security certification, backup restoration, or deployment.
- Record the commit SHA, machine/runtime versions, exact command, timestamp, exit code, and concise output summary for every verification session.
- Never paste secrets, tokens, personal data, or provider responses into verification logs or PR comments.

## GitHub Actions policy

GitHub Actions is not a required part of WI's development or acceptance process. Do not enable paid runners, increase quotas, activate billing, or depend on hosted workflow runs. Historical workflow observations remain historical records only and must not be interpreted as current validation.

## Current limitation

The local verification command has been added, but it has **not yet been executed against this checkout**. Therefore WI's tests remain unverified until an owner/reviewer runs the command and records its actual result.
