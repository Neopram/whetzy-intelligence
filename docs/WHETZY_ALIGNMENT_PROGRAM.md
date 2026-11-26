# Whetzy ↔ WI Alignment Program — Final Integration Plan
Status: future dedicated program; not started. Whetzy repository is separate and will not be modified during WI architecture work.

## Objective
Make Whetzy and WI interoperable at the product, data, operational, governance and observability layers without coupling their security domains or contaminating real learner data.

## Rule
"100% aligned" means every approved integration contract has an implemented connector, owner, data classification, tests, monitoring, rollback and documented exception. It does not mean every Whetzy component must be controlled by agents or every dataset copied into WI.

## Workstream A — Baseline and contract inventory
- Freeze an immutable Whetzy baseline reference after owner approval.
- Inventory frontend routes/screens, backend services, jobs, data models, feature flags, payment flows, auth, admin functions, analytics, content and deployment.
- Map each surface to owner, repository path, API/schema, risk class, test coverage and release process.
- Identify undocumented behavior, dead code, TODOs, duplicated logic, retired certification handling and current operational limitations.
- Create a signed integration inventory and dependency graph.

Exit: every production surface is mapped or explicitly marked unknown.

## Workstream B — Domain boundaries and connector contracts
- Define versioned read-only contracts first: product catalog, curriculum, skills, question metadata, aggregate learning telemetry, feature flags (read-only), health and release metadata.
- Use a dedicated WI service identity with minimum scopes and short-lived credentials.
- Keep Whetzy authentication, payment, student PII, assessment answers and production secrets inside Whetzy.
- Never export raw learner records by default; aggregate, minimize and pseudonymize where lawful and necessary.
- Add per-connector allowlists, schemas, quotas, freshness and provenance.

Exit: contract tests prove no cross-domain secret/PII leakage.

## Workstream C — Agent learner tenant
- Create clearly synthetic/internal learner identities in a separate tenant.
- Mark all agent attempts and generated records as synthetic.
- Exclude them from real-user counts, billing, certificates, public leaderboards, conversion metrics and investor metrics.
- Permit agents to learn curriculum and run tests in a controlled environment.
- Ensure learner data deletion/retention and test reset are explicit.

Exit: automated tests prove complete metric and tenant isolation.

## Workstream D — Product intelligence
- Ingest privacy-safe aggregates: skill mastery distribution, question quality, completion/failure patterns, cohort retention and funnel aggregates.
- Preserve cohort size thresholds and suppress small groups to reduce re-identification risk.
- Agents produce hypotheses with source windows, uncertainty, denominator and suggested experiments.
- Product council prioritizes experiments; no silent production changes.

Exit: every recommendation is reproducible from a versioned dataset snapshot.

## Workstream E — Governed engineering loop
- WI may inspect Whetzy repository read-only initially.
- Create issue/branch/PR proposals only within explicit repository scopes.
- Run tests, static analysis, dependency and security scans.
- Independent review and owner approval for production deployment, schema migrations, payment/auth/security changes and customer-impacting behavior.
- Maintain rollback and release evidence.

Exit: end-to-end issue-to-PR workflow works without direct production writes.

## Workstream F — Business operations
- Integrate revenue/cost aggregates, subscription status summaries, support categories, uptime and release metrics.
- Keep tax, payment provider, customer identity and bank credentials outside model context.
- WI treasury reconciles reports; no money movement.

Exit: audited dashboard with reconciliation and clear source-of-truth labels.

## Workstream G — Acceptance and maturity
- Contract coverage 100% for approved integration inventory.
- Zero cross-tenant learner contamination.
- Zero secret/PII leakage in tests.
- Read-only connectors have freshness and provenance.
- Every agent recommendation has evidence and confidence.
- All proposed code changes are reviewable, tested and reversible.
- Critical operations remain owner-gated.

## Sequence
1. Complete WI identity, ledger, policy and Mission Control.
2. Audit Whetzy baseline without changing it.
3. Publish integration inventory and threat model.
4. Implement read-only contracts and synthetic learner tenant.
5. Add privacy-safe analytics and recommendation workflow.
6. Add issue/PR proposal workflow.
7. Add governed release integration only after security review.
8. Run end-to-end acceptance and publish alignment report.

## Non-goals
- No blind rewrite of Whetzy.
- No agent access to raw student PII by default.
- No autonomous production deploy.
- No changes to payment/auth/security without explicit owner approval.
- No claiming complete alignment until all gates pass.
