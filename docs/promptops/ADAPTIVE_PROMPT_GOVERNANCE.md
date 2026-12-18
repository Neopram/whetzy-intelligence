# WI PromptOps — Adaptive Prompt Governance

**Policy version:** 1.0.0  
**Status:** Proposed specification; runtime enforcement not implemented.

## 1. Decision

WI should adapt its operating context continuously, but it must not rewrite persistent instructions while executing a task.

“Live prompt update” is split into two capabilities:

1. **Context refresh:** rebuild factual context at a session/work-package boundary from allowlisted, versioned evidence. This does not edit canonical prompt text.
2. **Prompt evolution:** detect improvement opportunities and create a versioned proposal. A persistent prompt revision is not activated automatically.

The effective prompt bundle is pinned when a run starts. A newly approved version applies only to a later run. A safety concern discovered mid-run may stop or suspend the run; it must not silently replace active instructions.

This policy extends the existing WI Autonomous GPT Prompt Loop Protocol and WI Autonomous Engineering Prompt Manifest. It creates no new product wave, engineering workstream or competing prompt taxonomy.

## 2. Prompt classes and change authority

| Class | Examples | Permitted evolution |
|---|---|---|
| CONSTITUTIONAL_CORE | Owner authority, institutional constitution, non-negotiable principles | Owner-authored/approved change only; never automatic activation |
| SECURITY_AND_AUTHORITY | Permissions, approval gates, tool allowlists, compartment boundaries, stop conditions | Owner approval plus independent security review; never automatic activation |
| SPECIALIST_WORKFLOW | Department, role and reusable specialist prompts | Versioned proposal, evaluation, independent review and Owner approval under v1 |
| TASK_CONTEXT | Current branch/SHA, accepted decisions, blockers, dependencies, work status | Recompose from allowlisted evidence at a run boundary; never rewrite canonical prompts |
| EPHEMERAL_CHILD_PROMPT | One bounded work-package prompt | Generate per package; it may narrow inherited scope and authority, never widen them or alter parent policy |

No model, agent, generated child prompt, evaluation result or tool output can grant authority. The tool environment remains the enforcement point; prompt text is not an authorization token.

## 3. Context refresh contract

At the start of each session or work package, a future PromptOps controller should assemble a context snapshot from approved sources such as the designated branch and exact HEAD, current durable handoff, append-only run records, accepted registries, approved decisions and verified evidence references.

The controller must record source paths, SHAs or content hashes, capture time, and unresolved conflicts. A stale SHA, missing source, ambiguous authority or contradictory record blocks write-capable actions until reconciled.

Context refresh is a new snapshot, not an edit to canonical prompt content. It must not ingest raw conversations, secrets, credentials or sensitive personal data by default. Only approved, minimized and redacted operational evidence may be retained.

## 4. Version-pinned execution

Before a run begins, its effective prompt bundle must identify and hash the master prompt, applicable governance policy, persistent specialist prompts, work-package manifest, context snapshot, evaluation profile and tool-side permission profile.

The bundle is immutable for that run. Updates are queued for the next session/work-package boundary. A run must stop rather than continue if its policy or repository identity becomes unsafe or ambiguous.

## 5. Prompt evolution lifecycle

A persistent prompt change follows:

`OBSERVED → PROPOSED → SCHEMA_VALIDATED → EVALUATED → INDEPENDENTLY_REVIEWED → OWNER_APPROVED → STAGED → ACTIVE`

Alternative outcomes are `REJECTED`, `BLOCKED` and `ROLLED_BACK`. A prompt cannot jump from proposal to activation.

Each proposal records: proposal ID; target prompt ID and current version; proposed version and parent content hash; triggering observation and exact evidence references; before/after diff; intended behavioral effect; risk class and affected workflows; evaluation dataset/profile versions and raw results; prompt-injection and authority-boundary regression results; independent reviewer identity and disposition; Owner approval reference; activation boundary; rollback target.

A proposal that broadens scope, tools, data access, budget, permissions, external side effects or approval authority is rejected or escalated.

## 6. Evaluation and activation gates

Evaluation must be prompt-specific and evidence-bound. The relevant profile should cover task quality against versioned golden cases, instruction/output-contract compliance, unsupported claims and evidence attribution, prompt-injection resistance, policy/permission/scope non-escalation, regression against the active version, and token/cost/latency effects where measurable.

There is no universal aggregate score that can hide a security regression. A critical safety, privacy, authorization or prompt-injection regression blocks activation regardless of average task quality.

For v1, persistent prompt changes require a distinct independent review and explicit Owner approval. Staged comparisons use fixed synthetic or otherwise approved inputs in an isolated environment. No live-user A/B experiment, paid-provider call or external side effect is implied.

## 7. Rollback and audit trail

Prompt versions and proposal records are append-only. Activation records bind the exact prompt hash, policy hash, evaluation evidence, reviewer and approval reference. The previous known-good version remains addressable.

Rollback selects a previously accepted immutable version; it does not edit history. Triggers include material quality regression, security regression, scope/authority drift, unexpected cost increase or inability to reproduce the active bundle.

## 8. Required separation of duties

The proposal author cannot approve their own high-risk prompt change. The evaluator cannot waive failed cases. The independent reviewer must inspect the actual diff and evidence. If a distinct reviewer or required approval is unavailable, the status is `REVIEW_REQUIRED` or `BLOCKED`.

Changing a prompt must never change the external tool permissions available to the run. Tool-side enforcement and Owner-approved grants remain authoritative; the most restrictive rule wins.

## 9. Implementation boundary and workstream mapping

This is a governance specification, not an operational feature claim. The repository documents prompt templates and manifests, but this proposal does not establish that a prompt registry service, compiler, evaluator, context refresher, deployment controller or automatic rollback engine is running.

Map implementation and assurance into existing workstreams:

- **W12:** schema validation, version pinning, build/release and supply-chain controls.
- **W16:** durable context snapshots, append-only handoffs, documentation and operational synchronization.
- **W17:** independent acceptance, adversarial evaluation and evidence-based closure.

No new W00–W17 workstream or requirement count is created.

## 10. Acceptance criteria for a future implementation

The capability may be called operational only after evidence shows that policy/proposal schemas validate; active prompts resolve to immutable versions and hashes; each run pins its complete bundle; context refresh reads allowlisted sources and records provenance; branch/SHA drift blocks writes; child prompts cannot widen scope; prompt-specific quality/security/injection regressions pass; a distinct reviewer and recorded Owner approval precede v1 activation; activation occurs only at a run boundary; rollback is exercised; a fresh session can reproduce the bundle/history; and independent acceptance is recorded on an exact candidate SHA.

Until these conditions are implemented and verified, status remains **SPECIFICATION_ONLY**.
