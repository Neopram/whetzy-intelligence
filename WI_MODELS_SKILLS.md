# Models, OpenCode Agents and Skills

Use a provider-neutral gateway. Prefer local Ollama and genuinely free OpenCode provider access only where current terms permit. Verify exact model IDs, quotas and terms at setup; do not assume a Nemetron/Nemotron endpoint is available or free. Paid APIs remain disabled until owner budget approval.

Many logical agents may share one inference model initially; do not call them independent minds. Separate contexts, grants, artifacts and evaluations. Use deterministic tests and independent review to reduce correlated failure.

Verify installed OpenCode version and official schema before generating config. Repository instructions: .opencode/AGENTS.md. Agent profiles: .opencode/agents/. Skills: .opencode/skills/<name>/SKILL.md.

Initial roles: WI Director, Mission Orchestrator, Independent Auditor, System Improver, Security Guardian, Whetzy Product, Whetzy Engineering, Learning Science, Growth Intelligence, Creative Producer, Financial Research, Quant Research, Financial Risk.

Platform skills: mission-planning, task-decomposition, evidence-capture, source-evaluation, report-writing, structured-debugging, test-design, code-review, threat-modeling, privacy-review, incident-response, resource-budgeting, architecture-decisions, change-management.

Whetzy skills: product-discovery, learning-science-review, adaptive-engine-audit, curriculum-design, assessment-validity, UX-audit, accessibility-review, conversion-research, SEO-research, content-strategy, distribution-planning, retention-analysis, support-knowledge.

Financial research skills: market-data-quality, financial-source-evaluation, quantitative-hypothesis, backtest-design, out-of-sample-validation, transaction-cost-modeling, exposure-analysis, drawdown-analysis, paper-trading-operations, broker-api-review, compliance-checklist. Initially research/simulation only.

Each skill states objective, scope, prerequisites, inputs/outputs, steps, tools, safety, examples, anti-patterns, tests and version. Use approved datasets only. If no permitted model is available, stop or use approved fallback; never silently route confidential data externally.
