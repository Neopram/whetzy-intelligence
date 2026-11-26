# Whetzy Operational Autonomy & Agent Learning

## Objective
Agents should learn Whetzy as a real product, continuously measure its behavior and improve it from user evidence, without entering the human learner competition or contaminating user analytics.

## Agent learner accounts
Create a dedicated internal tenant and synthetic identities, clearly labeled as internal agents. They never enter public leaderboards, rankings, certificates, user counts, revenue metrics, conversion funnels or public testimonials. They do not impersonate customers.
- Agents can use curriculum, lessons, practice and mock exams within isolated internal accounts.
- Learning records are tagged agent_id, model/runtime version, curriculum version and experiment ID.
- Training data and assessment outcomes remain separated from real user data.
- Agents may test the public experience only with approved test accounts and synthetic data.

## Product telemetry
Read aggregate, privacy-safe real-user metrics: completion, retention, item difficulty, skill mastery distributions, error patterns, support themes, funnel conversion and performance. Apply minimum cohort thresholds, access control, retention and privacy policy. No raw PII by default. Agents must not infer sensitive traits or target vulnerable users.

## Continuous improvement loop
Observe aggregate telemetry → state a falsifiable hypothesis → check statistical power and confounders → create experiment proposal → estimate impact/risk → simulate or run offline → independent review → owner/department approval according to impact → deploy through controlled release → monitor guardrails → rollback if thresholds fail → document result.
- Routine low-risk internal analysis and draft improvements can be autonomous.
- Code changes require tests, review and deployment gates.
- Pricing, paywall, user data, emails, notifications, public claims, production schema, payment, authentication, security and material UX changes require owner approval.
- No agent can alter metric definitions, suppress negative results or optimize only for engagement at the expense of learning outcomes.

## Authority boundary
"Take control of Whetzy" means bounded operational stewardship, not unrestricted access. Start read-only. Expand to sandbox and reversible internal operations after tests. Production changes require explicit, scoped approval and rollback evidence. The owner remains the only authority for reserved decisions.
