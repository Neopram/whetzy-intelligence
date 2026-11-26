# Expandable Organization, Agent Foundry & Non-Code Growth

## Objective
Allow WI to expand capabilities and organizational structure through configuration, schemas, workflows, skills, templates and bounded plugins, without requiring a code change for every new department or role.

## Three extension tiers
1. Configuration-only: new department, role, agent profile, clearance proposal, dashboard layout, workflow template, metric definition or learning curriculum using existing schemas.
2. Sandboxed skill/plugin: new capability using existing typed connector and permission APIs; manifests declare inputs, outputs, data classes, network access, filesystem scope, resource budget, tests and owner approvals.
3. New runtime primitive: code or infrastructure change. Must be proposed, reviewed, tested and released through a versioned PR; agents cannot execute arbitrary generated code in production.

## Department and role creation
Proposal must include: unmet need, measurable objective, sponsor, non-overlap analysis, reporting line, council membership, duties, skills, KPI/quality rubric, budget, clearance compartments, tool scopes, data boundary, safety case, succession, sunset date and acceptance tests.
- Candidate agents must have unique immutable IDs, declared non-clinical working profiles, versioned capabilities, runtime provenance and no inherited permissions.
- New Looney Tunes/Dragon Ball names are restricted to current division rosters; future divisions should use original/licensed-safe naming conventions to avoid expanding trademark dependencies.
- Recreation and hobby identity never grants authority.

## Consensus and approval
- Agent Foundry prepares proposal.
- Existing agents provide independent impact analyses.
- Relevant division council reviews with dissent recorded.
- Security Guardian and Independent Auditor issue separate reports.
- Both councils review cross-division changes.
- Two-thirds recommendation is required for permanent departments or constitutional roles.
- Owner ratifies permanent department creation, new external access, budget, data sharing and any production capability.
- A sandbox pilot precedes permanent establishment. Metrics and sunset review decide continuation.

## Dashboard composition
Widgets, boards, forms and workflows are declarative, schema-validated, permission-aware and versioned. A department can assemble its workspace from approved components. A plugin cannot define its own privileges or bypass the policy engine. This enables substantial expansion without code while preserving review for genuinely new capabilities.
