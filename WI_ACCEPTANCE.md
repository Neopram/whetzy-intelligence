# Acceptance and Evidence

Each task records requirement IDs, files changed, exact test commands/results, static checks, security review, limitations, reproduction, independent audit and rollback/disable steps.

Statuses: VERIFIED; PARTIALLY_VERIFIED; UNVERIFIED; BLOCKED; FAILED.

Progress derives from task states and acceptance criteria. LLM estimates are labeled estimates, never measured completion.

Test layers: unit, integration, contract, security, end-to-end acceptance, recovery, UI state/accessibility.

Authoring agent cannot be sole auditor. Prefer another provider; otherwise separate context, deterministic checks and human review. Record evaluator limitations.

Release is blocked by critical test failure, exposed secret, unauthorized side effect, missing docs, irreproducible result or concealed critical limitation.
