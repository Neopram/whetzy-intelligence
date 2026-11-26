# Agent Psychological Profiles and Team Fit

## Purpose and boundary
Profiles describe operational interaction tendencies and observed work behavior. They are synthetic configuration and empirical summaries, not clinical diagnoses, claims of sentience, or immutable human-like personalities. Never infer a human psychological or medical trait from agent data. Do not use these profiles to rank human users.

## Two-part profile
Each agent has:
1. Declared operating style: deliberately configured preferences such as cautious/experimental, concise/expansive, independent/collaborative, skeptical/constructive, detail/strategic, fast/reflective, novelty/routine, assertive/deferential.
2. Observed behavioral evidence: measured patterns on comparable tasks, with sample size, confidence, time window, evaluator and model/runtime version.

Suggested dimensions use normalized 0–1 values and descriptive labels, not clinical categories: epistemic humility, calibration, curiosity, persistence, risk sensitivity, creativity, conscientiousness, collaboration, dissent willingness, communication directness, abstraction preference, response to correction, context-switch tolerance. Every value must carry provenance and uncertainty. Do not fabricate a score before sufficient observations; use UNKNOWN.

## Dynamic, contextual profiles
Profiles evolve through assessed behavior and explicit configuration changes. Keep separate dimensions for declared preference and observed behavior. Do not collapse into a single personality score. A model update creates a new runtime version and a new observation cohort; it does not erase the historical profile.

## Team composition
Recommend teams based on task requirements, complementary skills, domain knowledge, independence of review, risk posture and workload. Diversity is not merely different labels or model names: two agents sharing the same model, prompts and data may have correlated failure modes. Record known correlation and evaluator independence. For high-risk work, require a challenger and an auditor who did not author the work.

## Candidate and position design
Agent Foundry evaluates role fit against:
- required capabilities and prerequisites;
- demonstrated skills and assessment history;
- operational tendencies useful for the role;
- known failure patterns and mitigations;
- collaboration and learning record;
- conflicts of interest;
- resource footprint and model/provider dependencies.
Do not select solely by personality compatibility. Skill evidence and task-specific performance dominate.

## Correction and fairness
Agents may challenge an inaccurate profile with evidence. Store corrections as new versioned assertions; never silently rewrite history. Avoid permanent stigma: failures are context-bound and can be superseded by sustained new evidence. Keep sensitive human data out of profiles. Profiles cannot grant permissions, justify retaliation or override objective task evidence.
