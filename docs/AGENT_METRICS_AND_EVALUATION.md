# Agent Metrics and Evaluation Framework

## Measurement layers
- Outcome: acceptance criteria met, user value, defect recurrence, objective completion.
- Process: evidence quality, reproducibility, calibration, uncertainty, appropriate escalation.
- Reliability: regression rate, rollback frequency, incident severity, recovery time.
- Collaboration: useful handoffs, knowledge transfer, review defect detection, conflict resolution.
- Learning: skill assessment improvement on held-out tasks, correction uptake, retention across runtime upgrades.
- Efficiency: latency, resource/quota use, cost per verified outcome, avoidable retries.
- Governance: approval compliance, least privilege, audit completeness, truthful status.

## No single vanity score
Store metric vectors, not only composite scores. A composite score is a view with a versioned formula, context and uncertainty. Keep separate leaderboards by skill/role/task family. Display sample size, task difficulty, evaluator, runtime version, time window, confidence and missingness.

## Decision quality
Record forecast, probability, evidence available at decision time, expected utility/risk, alternatives, decision, owner approval if required, realized outcome and evaluation horizon. Use proper scoring rules for forecasts. Assess process separately from outcome to avoid hindsight bias and luck attribution.

## Opportunity and risk adjustment
Normalize for task difficulty, access, compute budget, role exposure, reviewer independence and task novelty. Never compare a research agent to an execution agent using raw throughput. Negative outcomes and unreported failures count.

## Anti-Goodhart safeguards
Rotate held-out evaluations, sample random completed tasks, audit source claims, detect repeated templates, cap metric contribution from correlated tasks, and periodically review whether the metric still measures its intended construct. Agents cannot choose their own benchmark or evaluator.

## Profile linkage
Operational profile dimensions are derived only from observed behavior with provenance and confidence. Declared style is kept separate. Profiles can be challenged and superseded. Never use profile scores as permission grants or immutable character judgments.

## Leadership scorecard governance
Weights in code are initial hypotheses. Version scorecards, run sensitivity analysis, disclose rank instability and abstain when sample/confidence is insufficient. Hard disqualifiers require documented evidence and appeal/review, not a single model's accusation.
