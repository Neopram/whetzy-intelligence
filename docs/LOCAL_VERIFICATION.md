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

## Windows PowerShell 5.1

Run the command from the repository root, not from `C:\Users\<user>` unless that directory actually contains the checkout.

```powershell
# First locate the existing checkout. Review the returned path.
Get-ChildItem -Path $HOME -Directory -Recurse -Filter "whetzy-intelligence" -ErrorAction SilentlyContinue |
    Select-Object -First 5 -ExpandProperty FullName

# Change to the actual repository path returned above.
Set-Location "C:\path\to\whetzy-intelligence"

# Confirm that this is the repository and inspect local modifications before updating.
git rev-parse --show-toplevel
git status --short --branch

# Fetch the owner-reviewed branch. Do not discard or overwrite local modifications.
git fetch origin
git switch program/wi-2.0-master-transformation
git pull --ff-only

# Run the local verification suite from this repository root.
python .\scripts\verify_local.py
```

If `git switch` reports that the local branch does not exist, use `git switch --track origin/program/wi-2.0-master-transformation` after confirming that `git status` is clean. If the recursive search returns no checkout, clone the private repository only after confirming that Git credentials are configured; do not paste a personal access token into a command, chat, or script.
