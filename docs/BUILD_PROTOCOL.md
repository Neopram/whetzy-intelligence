# OpenCode Build Protocol

## First instruction
Perform P00 read-only preflight only. Do not install, download, delete, rename, overwrite, deploy or modify any project.

## P00 checklist
- Confirm WI repo root, branch and working tree.
- Check whether C:\WhetzyIntelligence exists; inspect metadata only.
- Confirm Whetzy repo path and capture read-only Git status.
- Measure free disk, total/free RAM, CPU, Python, Git, Ollama and OpenCode versions.
- List Ollama models without pulling/deleting.
- Inspect current OpenCode model catalog and official docs; identify current free models/limitations.
- Inventory tools/packages without installing.
- Do not print or persist secrets.
- Report findings and stop before any write/install.

## Per-task workflow
Read protocol/architecture/status/ADRs; verify branch and working tree; select one bounded task; define acceptance criteria; run baseline tests; implement on isolated feature branch; run focused and regression tests; perform security/resource checks; different agent audits; package diff, logs, evidence, risks and rollback; stop at approval gates.

## Git restrictions
Never run git clean, reset, restore, checkout, switch, pull or stash. Never force-push, delete branches or rewrite history. Never modify Whetzy without separate owner-authorized mission. Never commit secrets, personal data, local DBs or private logs.

## Honest reporting
Distinguish implemented, tested, audited, accepted, deferred, blocked and not attempted. Do not call placeholders complete.