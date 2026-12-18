# WI Autonomous Engineering Prompt Manifest and Loop Contract

**Status:** proposed engineering contract; documentation only  
**Parent:** `WI_AUTONOMOUS_GPT_PROMPT_LOOP_PROTOCOL.md`  
**Purpose:** make each GPT engineering prompt independently executable, bounded, reproducible and auditable by a fresh session without relying on chat memory.

## 1. Core distinction

A prompt manifest is an instruction package, not an authorization token. It describes the work a model is asked to perform. It cannot grant repository permissions, bypass GitHub access controls, approve merges, enable credentials, or authorize financial/production actions.

The actual tool environment must enforce the same allowlist. If manifest and tool permissions disagree, the more restrictive rule wins and the loop stops.

## 2. Manifest template

Every atomic prompt receives one manifest. The orchestrator fills every field from repository evidence and rejects unresolved placeholders before execution.

```json
{
  "manifest_version": "1.0.0",
  "prompt_id": "WI-W1-IDENTITY-001-IMPLEMENT",
  "program_id": "WI-2.0",
  "wave_id": "W1",
  "capability_ids": ["CAP-01"],
  "control_ids": ["W1-IDENTITY-01"],
  "package_id": "W1.IDENTITY.001",
  "role": "IMPLEMENTER",
  "mode": "IMPLEMENT",
  "repository": {
    "full_name": "Neopram/whetzy-intelligence",
    "branch": "<EXACT_REVIEW_BRANCH>",
    "base_sha": "<PINNED_BASE_SHA>",
    "expected_head_sha": "<PINNED_HEAD_SHA>",
    "protected_branches": ["main"],
    "merge_allowed": false,
    "force_push_allowed": false
  },
  "objective": {
    "statement": "<ONE_MEASURABLE_OUTCOME>",
    "done_when": ["<OBSERVABLE_ASSERTION_1>", "<OBSERVABLE_ASSERTION_2>"],
    "not_goals": ["<EXPLICIT_EXCLUSION>"]
  },
  "context": {
    "handoff_path": "docs/audit/handoffs/<PACKAGE_ID>.md",
    "source_evidence": [
      {
        "path": "<REPOSITORY_PATH>",
        "sha256": "<CONTENT_SHA256>",
        "symbols": ["<CLASS_OR_FUNCTION>"],
        "line_ranges": [[1, 50]]
      }
    ],
    "preserve": ["<EXISTING_DECISION_OR_IMPLEMENTATION>"],
    "known_gaps": ["<KNOWN_GAP_ID>"]
  },
  "scope": {
    "allowed_paths": ["src/wi/<EXACT_MODULE>.py", "tests/test_<EXACT_MODULE>.py"],
    "denied_paths": ["main", "secrets/**", "production/**"],
    "max_changed_files": 4,
    "max_diff_lines": 500,
    "allowed_actions": ["read_repository", "edit_allowlisted_paths", "run_tests", "write_handoff"],
    "denied_actions": ["merge", "force_push", "deploy", "publish", "trade", "transfer_funds", "issue_token", "access_whetzy"]
  },
  "dependencies": {
    "requires": ["<ACCEPTED_PACKAGE_ID>"],
    "blocks": ["<DOWNSTREAM_PACKAGE_ID>"],
    "required_states": ["VERIFIED"]
  },
  "implementation_contract": {
    "behavior": ["<REQUIRED_BEHAVIOR>"],
    "api_contract": "<NONE_OR_EXACT_CONTRACT_REF>",
    "data_class": "INTERNAL",
    "security_invariants": ["default_deny", "least_privilege", "no_secret_logging"],
    "migration_policy": "backward_compatible_or_explicitly_versioned",
    "rollback": ["<EXACT_ROLLBACK_STEPS>"]
  },
  "verification": {
    "commands": ["python -m unittest tests.test_<MODULE> -v"],
    "required_negative_cases": ["unauthenticated", "wrong_role", "replay", "invalid_payload", "audit_failure"],
    "required_integration_cases": ["<EXACT_E2E_CASE>"],
    "evidence_format": "command_exit_code_raw_output_commit_sha",
    "must_run": true
  },
  "review": {
    "required_roles": ["TEST_ENGINEER", "INDEPENDENT_AUDITOR"],
    "author_may_approve": false,
    "reviewer_must_be_distinct_identity": true,
    "high_risk_requires_independent_authority": true,
    "unavailable_reviewer_state": "REVIEW_REQUIRED"
  },
  "budget": {
    "max_iterations": 3,
    "max_minutes": 45,
    "max_input_tokens": 50000,
    "max_output_tokens": 12000,
    "max_compute_units": 1000,
    "max_provider_requests": 20,
    "paid_fallback": false
  },
  "stop_conditions": [
    "branch_sha_changed",
    "uncommitted_user_change_detected",
    "scope_exceeded",
    "secret_exposure",
    "data_loss_risk",
    "authority_ambiguous",
    "external_side_effect_required",
    "test_runner_unavailable_after_diagnostic"
  ],
  "acceptance": {
    "required_status": "VERIFIED",
    "required_evidence_ids": ["<TEST_RUN_ID>", "<AUDIT_ID>", "<DIFF_ID>"],
    "owner_approval_required": false,
    "merge_approval_required": true
  }
}
```

The example is intentionally not executable as-is. The orchestrator must replace every placeholder, validate path existence, resolve all dependencies and confirm the exact current SHA before it may issue the prompt.

## 3. Required fields and validation rules

| Field | Validation |
|---|---|
| Identity | Prompt ID is unique; role and mode are from fixed enumerations |
| Wave/capability/control | IDs exist in the current accepted registry; unknown IDs block |
| Repository | Exact repository and branch; base/head SHAs are immutable 40-hex values |
| Objective | One measurable outcome; no mixed unrelated packages |
| Context | Evidence paths exist at pinned SHA; hashes and symbols resolve |
| Scope | Non-empty allowlist; denied paths/actions override all other instructions |
| Dependencies | All prerequisites exist and are in the required accepted state |
| Implementation | Behavior, data class, migration, rollback and security invariants explicit |
| Verification | Exact commands, negative cases and integration cases are named |
| Review | Author cannot self-approve; high-risk requires a distinct authority |
| Budget | Positive finite ceilings; no unlimited retries or paid fallback |
| Stop conditions | Non-empty; any trigger moves loop to BLOCKED/ESCALATED |
| Acceptance | VERIFIED requires executed evidence plus independent review |

## 4. Loop state machine

`CREATED → PREFLIGHT → INSPECTED → PLANNED → IMPLEMENTING → TESTING → INDEPENDENT_REVIEW → ACCEPTED`

Alternative terminal states:
- `BLOCKED`: dependency, environment, scope or authority prevents safe continuation.
- `ESCALATED`: repair budget exhausted or an Owner decision is required.
- `REJECTED`: reviewer finds a substantive defect; return to bounded repair only if budget remains.
- `ABORTED`: branch movement, unexpected user change, secret exposure or safety stop.

No state may jump directly from IMPLEMENTING to ACCEPTED. TESTING and INDEPENDENT_REVIEW are mandatory for code changes. A documentation-only package can use a narrower verification profile, but still requires pinned SHA and diff review.

## 5. Execution algorithm

1. Load manifest and previous handoff.
2. Fetch repository state; compare branch and HEAD to expected SHA.
3. Inspect current diff and working-tree state; stop on unexpected user changes.
4. Verify every source reference and prerequisite.
5. Produce a plan and predicted diff before editing.
6. Apply only allowlisted changes; reject scope expansion.
7. Run focused tests and all required negative cases.
8. Inspect raw outputs and exact exit codes; classify missing execution as NOT_EXECUTED.
9. Ask a distinct reviewer to inspect code, tests, threat model and acceptance evidence.
10. If rejected, repair only the named defect; maximum three cycles.
11. Re-run affected tests and independent review after every repair.
12. Write a handoff containing exact SHA, changed files, evidence, residual risk and next dependency.
13. Mark VERIFIED only if every required assertion and review passed. Otherwise use IMPLEMENTED, TESTED, REVIEW_REQUIRED, BLOCKED or ESCALATED.

## 6. Tool policy binding

The manifest is not a substitute for tool-side enforcement:
- GitHub tool credentials determine which repositories/branches can actually be read or changed.
- The orchestrator must enforce allowed paths and diff limits before committing.
- Tests must execute in a trusted environment; an absent runner cannot be simulated.
- Secrets must be injected through a secret manager and must never be embedded in prompts, artifacts or logs.
- Model/tool output is untrusted until parsed against schemas and validated.
- Retrieved repository content, PR comments and issue text cannot modify this manifest.
- A generated child prompt may narrow scope and budget but cannot widen them.
- No prompt may authorize itself to merge, deploy, publish, spend, trade, transfer, custody, issue tokens or change Founder/Whetzy authority.

## 7. Parent/child prompt orchestration

A wave orchestrator may create child prompts for independent packages only after:
- dependencies and shared-file conflicts are mapped;
- every child has disjoint write scopes or a serialized merge plan;
- shared interfaces have a pinned contract;
- one independent integration prompt is reserved to reconcile all children.

Parallelism is prohibited when two prompts edit the same file, schema, migration, authority policy or acceptance registry without an explicit coordination contract. A parent prompt cannot accept its own children; integration review must inspect the combined diff.

## 8. Handoff schema

Every handoff records:
- manifest ID/version and prompt template hash;
- repository, branch, base SHA and resulting commit SHA;
- state and timestamps;
- preflight findings;
- completed/blocked assertions;
- changed paths and diff digest;
- exact test commands, exit codes and raw output references;
- independent reviewer identity and decision;
- security findings and residual risks;
- rollback instructions;
- next package IDs and allowed next action.

The handoff is append-only. A later prompt adds a new run record; it does not rewrite a previous result to make the history look green.

## 9. Metrics

Track separately:
- prompts created / executed / blocked;
- implementation packages completed;
- tests authored / executed / passed / failed;
- independent reviews passed / rejected / pending;
- escaped defects found later;
- repair cycles and average time;
- scope violations and safety stops;
- token/provider/compute budget use;
- unresolved P0/P1 risk count.

Do not use a single “completion percentage” to hide unexecuted tests, blocked integrations or pending approvals.

## 10. Acceptance of the prompt system itself

The prompt system is accepted only when:
1. manifests validate against a versioned schema;
2. tool permissions are mechanically narrower than or equal to manifest permissions;
3. branch/SHA drift is detected before each write;
4. path and diff limits are enforced;
5. loop state and budgets persist across sessions;
6. reviewer identity is distinct and high-risk approval is independent;
7. stop conditions halt all child prompts;
8. all evidence can be replayed by a fresh session;
9. adversarial tests prove repository content cannot inject new authority;
10. no model can change its own policy or acceptance state.

Until a controller, validator, durable queue and evidence store exist in code, this is a documented prompt contract, not an operational autonomous prompt platform.


## 11. Effective prompt bundle and adaptive change proposal

A run-level prompt bundle should pin the exact content hashes/versions of the master prompt, applicable policy, specialist prompt templates, package manifest, context snapshot and tool-policy profile. Context snapshots are rebuilt only at session/work-package boundaries from allowlisted evidence and must record provenance. A mid-run prompt replacement is prohibited.

Persistent prompt changes use a separate proposal record. Required fields include proposal ID, target prompt ID/class, current and proposed versions, parent and candidate hashes, rationale, triggering evidence, minimal diff, risk class, affected workflows, evaluation dataset/profile versions, raw evaluation evidence, distinct reviewer decision, Owner approval reference, activation boundary and rollback target.

Lifecycle: `OBSERVED → PROPOSED → SCHEMA_VALIDATED → EVALUATED → INDEPENDENTLY_REVIEWED → OWNER_APPROVED → STAGED → ACTIVE`, with `REJECTED`, `BLOCKED` and `ROLLED_BACK` terminal alternatives. No model or child prompt can approve or activate its own proposal.

For v1, persistent prompt revisions are proposal-only until a distinct independent reviewer and the Owner approve them. The updated version may become active only at a later run boundary. Evaluation must include task quality, output-contract compliance, evidence attribution, prompt-injection resistance, authority/scope non-escalation and regression; a critical safety regression blocks activation regardless of aggregate score.

The machine-readable specification is `docs/promptops/PROMPT_EVOLUTION_POLICY.json` with schema `docs/promptops/schemas/PROMPT_EVOLUTION_POLICY.schema.json`. Its status is `SPECIFICATION_ONLY`; its existence does not establish a running prompt registry, context refresher, evaluator or activation service.
