# WI Working Agreement — Direct GitHub Execution

## Owner's explicit operating instruction
The owner has directed that WI design, implementation, documentation, code changes, tests, reviews and project management be performed directly by ChatGPT in this GitHub repository. Do not delegate implementation to OpenCode, Claude Code, local agents, other AI services or the owner's workstation. Do not ask the owner to run local development commands as the normal workflow.

## Execution channel
Use the connected GitHub repository tools to inspect files, create feature branches, commit changes, open/update pull requests and inspect CI/review results. All source-of-truth changes must be visible in this repository. Prefer small, reviewable commits and feature branches. Keep main protected and do not merge without the owner's explicit instruction.

## Tests and runtime verification
Use GitHub Actions or other repository-hosted CI where available and appropriate. Add deterministic tests and workflows to the repository. A commit is not proof that code runs. Report separately:
- authored/committed;
- static or automated checks actually run;
- checks passed/failed;
- runtime behavior verified;
- not verifiable with currently available GitHub capabilities.

Do not claim to have executed code on a runner unless an actual workflow run or supported execution result confirms it. If CI is not configured, implement the workflow in-repo and state that it awaits execution/enablement. Never fabricate test output.

## No local or third-party AI dependency
The project must not depend on the owner running a local model or another AI agent to implement WI. Local-first deployment is a future product architecture choice, not a requirement that the owner perform development locally. Model integrations inside WI may be designed later as optional runtime capabilities, but they must not be used as a substitute for this direct GitHub implementation workflow.

## Cost and permissions
Initial development budget is EUR 0. Do not enable paid runners, hosted databases, paid APIs, paid model endpoints, subscriptions or external services. Prefer GitHub-hosted capabilities available at no additional charge, but verify repository plan limits before relying on them. Do not expose secrets or request credentials in chat.

## Scope and safety
Work only in `Neopram/whetzy-intelligence`. Do not modify the separate Whetzy product repository or any local files. Do not deploy, publish, trade, transfer money, alter DNS, or perform other external side effects without exact owner approval. Financial features remain research/backtesting/paper-only; live trading stays disabled.

## Communication
At each meaningful milestone, report the exact branch, files, commit/PR links, checks and limitations. Distinguish proposed, implemented, committed, tested and operational. If a capability is unavailable through the connected GitHub interface, state the limitation and continue with the best safe repository-native alternative.
