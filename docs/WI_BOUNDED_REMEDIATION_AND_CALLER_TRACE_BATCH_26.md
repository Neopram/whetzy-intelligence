# WI Bounded Remediation & Caller Trace — Batch 26

**Date:** 2026-11-26  
**Implementation PR:** #14 — `feature/master-continuation-execution-program`  
**Implementation baseline before this batch:** `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Implementation head after this batch:** `7643a9021e8bdca0d7627587bce29e66ac8a5fb3`  
**Audit branch:** `audit/wi-code-reality-and-closure-plan`  
**Mode:** source review and bounded code/test authoring. GitHub Actions lookup for the final head returned no workflow runs. No local test runner or runtime was available in this execution, so all tests remain authored but unexecuted.

## 1. What changed in PR #14

### WI-COORD-01 — thread visibility now requires participation

Files:
- `src/wi/coordination.py`
- `tests/test_coordination.py`

Before: `CoordinationFabric.thread` assembled an `allowed` set from the caller, Owner, and every agent that could be reached by shared compartment or cross-department messaging. It then returned messages if both endpoints were in that broad set. This incorrectly treated permission to send to a compartment as permission to read the conversation.

Now: the thread query is constrained to messages where the authenticated principal is the sender or recipient. Shared compartment reachability remains a send-time routing policy only. The method no longer broadens read permission through the agent directory.

Regression test added: agent C shares agent A's compartment but is not a participant; C receives no messages from A's private correlation. Existing participant and cross-compartment tests remain in place.

**Compatibility consequence:** Owner can read a thread only when Owner is a sender or recipient. The existing OwnerCoordinationBridge uses Owner-originated requests and replies addressed to Owner, so its normal request/reply thread remains visible. Passive Owner inspection of unrelated agent-to-agent threads is intentionally denied until a separately authorized, audited delegation/oversight mechanism exists.

Commits:
- implementation: `dabd8c0134173b44c3b3b6dc1498d8b4f51b4648`
- regression test: `e449998a963f30af9ff6f95d1c24dafa9150c8ef`

### WI-ACADEMY-01 — assessment and skill projection share one transaction

Files:
- `src/wi/training.py`
- `src/wi/academy.py`
- `tests/test_academy.py`

Before: Academy committed its assessment attempt, enrollment event and `academy.assessment.recorded` ledger event, then called KnowledgeRegistry, which used another SQLite connection and a separate ledger append. A failure could leave Academy committed without its skill projection.

Now:
1. `KnowledgeRegistry.record_assessment_in_transaction` writes the skill projection and `academy.skill_assessed` ledger event using a caller-owned connection.
2. It verifies that the supplied SQLite connection points to the same database file as the registry.
3. Academy verifies at construction that Academy, EventLedger and KnowledgeRegistry use the same database file.
4. The helper requires an active caller-owned transaction and verifies its SQLite database path before writing.
5. Academy writes its assessment attempt, enrollment event, primary ledger event, skill projection and secondary ledger event inside the same `BEGIN IMMEDIATE` transaction.
6. The standalone trusted internal `KnowledgeRegistry.record_assessment` API remains available, but now wraps the shared helper in its own atomic transaction.

Regression tests added: the success path asserts exactly one skill projection and both assessment ledger events; the failure-injection path raises after the skill projection and its ledger event have been appended but before the Academy transaction exits, then asserts that Academy attempt, skill projection and both assessment ledger events all roll back.

Commits:
- KnowledgeRegistry transaction helper: `34bb618e3a1dfe347f600dae8dd4aa85c35a2c29`
- Academy transaction integration: `c81ebbfdbebd3f4d4a053ec79c35550ecbbe172a`
- failure-injection test and duplicate cleanup: `a09a762a42754654259d3848b5e22533efbbf592`
- success-path projection and two-ledger-event assertions: `99aeb4cf0ab68e1d2645a5bde73feab48f9491a7`
- active-transaction guard and clearer test name: `7643a9021e8bdca0d7627587bce29e66ac8a5fb3`

## 2. Caller and application wiring trace

Pinned source inspected in PR #14:

- `src/wi/runtime_host.py` constructs `KnowledgeRegistry`, `CareerService`, `MeritEngine`, and `SuccessionRegistry`, injects them into `AcademyService`, and returns them in the prepared host object.
- The inspected Mission Control routes call the authenticated `AcademyService` for Academy operations. The inspected routes do not directly call CareerService, MeritEngine or SuccessionRegistry as HTTP surfaces. Their full internal consumer inventory (workers, scripts, plugins and other modules) remains open.
- `CoordinationFabric` is constructed in Mission Control startup and receives the Owner/runtime principal verifier when the runtime host is attached. Owner thread reads use `/api/owner/coordination/thread/{id}`; Owner bridge processing uses the same thread method to locate Owner-originated requests and replies.
- `InstitutionalGraph` is defined in `src/wi/institutional.py`, but it is not imported or constructed by the inspected RuntimeHost, and no InstitutionalGraph/Mission Control route was found in the inspected route handler. It is therefore a library primitive in this code baseline, not an integrated Mission Control capability. Do not represent the Institutional Graph/Observatory as operational until it has an authenticated façade, runtime wiring, UI contract and tests.
- Mission Control's current default Owner ID is still `owner` in its standalone bootstrap paths; RuntimeHost's canonical production identity is FGT. This mismatch remains an independent startup/authentication blocker and was not changed in this batch.

## 3. Remaining open transaction and trust boundaries

This batch deliberately did not claim to close the whole KnowledgeRegistry problem:

- `register_source` still writes its source projection and ledger event separately.
- `review_source` still updates source status and appends the review event separately.
- `assign_mentor` still writes the mentorship row and ledger separately. Academy subsequently writes its own mentorship event and career entries in additional transactions. This needs a designed saga/outbox or one transaction coordinator; do not claim atomic mentorship.
- Graph node/edge writes still use separate projection and ledger transactions and have no trusted-principal/compartment façade.
- Coordination Owner oversight/delegation for nonparticipant threads is not implemented. Secure default is deny.
- Career/Merit/Succession primitives still accept identity strings; no direct HTTP surface was found in the inspected route paths, but full caller inventory is pending.
- Owner identity mismatch remains unresolved.

## 4. Verification status

- Static source review: performed for the changed methods and selected callers.
- Regression tests: authored for same-compartment nonparticipant thread denial and Academy transaction rollback.
- GitHub Actions: `fetch_commit_workflow_runs` for head `7643a9021e8bdca0d7627587bce29e66ac8a5fb3` returned an empty workflow-run list.
- Local tests: not executed in this session.
- CI, full suite, coverage, type checking, security scans and runtime reproduction: not verified.
- No capability accepted; no merge, rebase, deployment, provider activation or Whetzy repository access occurred.

## 5. Next implementation order

1. Obtain reproducible test execution for PR #14 on a pinned checkout, beginning with `tests/test_coordination.py` and `tests/test_academy.py`, then full suite.
2. Add explicit Owner thread oversight/delegation only if required, with immutable audit event and exact thread scope.
3. Close KnowledgeRegistry source registration/review transaction gaps and mentorship saga.
4. Complete all callers of Career/Merit/Succession and InstitutionalGraph; ensure only authenticated façades cross trust boundaries.
5. Resolve FGT identity preflight/defaults as a dedicated migration-safe change.
6. Only then add InstitutionalGraph runtime wiring and Observatory routes, using the same canonical store and ACL policy.

PR #14 remains a Draft implementation branch. This batch is a bounded remediation, not a production release or capability acceptance.
