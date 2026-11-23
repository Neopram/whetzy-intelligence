---
name: wi-safe-git
description: Inspect and work with WI Git branches safely without destructive history or filesystem operations.
---
# WI Safe Git
- Confirm repository root and branch before Git operations.
- Never touch Whetzy unless a specific owner-authorized mission requires it.
- Never run git clean, reset, restore, checkout, switch, pull or stash.
- Never force-push, delete branches or rewrite history.
- Prefer feature branches and pull requests.
- Never commit secrets, personal data, local DBs or private reports.
- Inspect full diff and run tests before commit.
- Report branch, commit, files changed, tests and remaining risk.