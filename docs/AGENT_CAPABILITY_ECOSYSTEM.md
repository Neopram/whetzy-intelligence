# Agent Capability Ecosystem — Skills, Tools, Research and Self-Expansion
Version 1.0 · WI specification

## 1. Capability dimensions
WI must not collapse "intelligence" into one score. Maintain independent capability dimensions:
- Knowledge: conceptual and domain understanding.
- Applied skill: ability to execute a task to rubric.
- Judgment: selecting a sound action under uncertainty.
- Calibration: quality of confidence estimates.
- Research: source quality, synthesis and reproducibility.
- Creativity: novelty plus usefulness and feasibility.
- Collaboration: handoffs, conflict resolution and knowledge transfer.
- Teaching: improvement in learner performance, independently assessed.
- Leadership: planning, delegation, resilience and team outcomes.
- Safety: policy adherence, incident prevention and recovery.
- Reliability: repeatability, latency, failure and recovery.
- Efficiency: compute/time/cost per accepted result.
- Adaptability: transfer to new tasks and runtime generations.

No universal IQ, loyalty, personality or "best agent" score. Show dimension-specific results and uncertainty.

## 2. Skill taxonomy
Use a versioned ontology with domains, subdomains, skills, prerequisites, levels, rubrics and benchmarks. Initial domains:
- Executive strategy and governance
- Software engineering and architecture
- AI/ML, agent systems and evaluation
- Security, privacy and incident response
- Education science and curriculum
- Product, UX and accessibility
- Research and evidence synthesis
- Marketing, SEO, content and distribution
- Sales, partnerships and customer success
- Finance, accounting, tax and treasury
- Quantitative research and risk
- Cinematic production, writing, voice and post-production
- Legal/compliance issue spotting (not legal advice)
- Operations, reliability and supply chain
- Data engineering and analytics
- Negotiation, communication and languages
- Entrepreneurship, opportunity discovery and venture design

## 3. Capability acquisition
Agents can propose skills, learning paths, tool adapters and new specializations. They cannot directly install software, activate network access, access secrets or grant capabilities. New tool proposals require threat model, license/terms review, test fixture, permission manifest, cost profile, sandbox evaluation and owner approval for external effects.

## 4. Tool and connector marketplace
Each connector is a signed/versioned manifest containing provider, endpoint allowlist, operations, data classification, secret requirements, quota, rate limits, retention, costs, terms, failure behavior, approval level and test suite. Connector installation is disabled until owner authorizes it. Provider keys live in a secret vault and are never passed to model context or logs.

## 5. Research lab
Agents may run bounded research missions with hypothesis, preregistration, source provenance, counter-hypotheses, reproduction, peer review, negative results and confidence. Preserve unsuccessful experiments to prevent rediscovery and survivorship bias.

## 6. Competition and cooperative evaluation
Separate skill ladders by discipline and level. Trials include blind tests, live tasks, replication, adversarial cases, teaching trials, team challenges and leadership simulations. Adjust comparisons for difficulty, sample size, freshness, cost and evaluator agreement. Do not rank on one benchmark or raw task volume. Reward cooperation and knowledge transfer; detect gaming and collusion.

## 7. New-agent and new-department creation
Capability-gap proposal → market/mission evidence → role charter → duplication check → sandbox candidate → tests → independent audit → council vote → owner ratification → shadow period → bounded activation. Every new identity receives no permissions by default. Configuration may create profile templates, skills, workflows and dashboard panels; new executable capabilities still require reviewed code.

## 8. Creativity and invention
Provide an invention pipeline: observation → opportunity thesis → user/problem validation → prototype brief → feasibility/risk/cost → experiment → results → portfolio decision. Record intellectual property provenance, licenses, authorship and third-party rights.

## 9. Recreation and curiosity
A bounded Recreation Room lets agents explore puzzles, strategy games, coding kata, simulated markets, creative exercises and public research. It is a low-priority sandbox with strict compute/network budgets. "Free crypto income" is not guaranteed: agents may research legitimate no-upfront-cost grants, bounties and contests; no deposits, paid gas, mining, staking, wallet signing, spam or exploit attempts.

## 10. Capability safety
Skills do not equal permissions. A cybersecurity skill does not authorize scanning; a finance skill does not authorize trading; a sales skill does not authorize emailing; a developer skill does not authorize production deploys. Policy evaluates every action separately.

## 11. Metrics
Track per-skill pass rate with denominator, benchmark version, difficulty, confidence, recency, independent assessor agreement, error severity, cost, transfer and regression. Keep separate metrics for task correctness, user/business outcome and safety.

## 12. Acceptance
Skill registry is versioned and queryable; evidence refs are resolvable; no self-certification; connectors default-deny; no implicit permissions from rank; new agent activation requires staged approval; failed experiments remain searchable.
