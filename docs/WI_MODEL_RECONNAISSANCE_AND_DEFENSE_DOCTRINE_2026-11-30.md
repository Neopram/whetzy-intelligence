# WI Model Reconnaissance, Competitive Intelligence and Defensive Doctrine

**Date:** 2026-11-30  
**Baseline:** branch created from current `main`; verify exact merge base in the PR before acceptance.  
**Status:** research and defensive design; no provider enabled, no model probed, no external account contacted, no exploit attempted.  
**Authority:** FGT / Owner. This document proposes a disciplined process; it does not grant new runtime permissions.

## 1. Mission

Build WI's independent capacity to understand, evaluate, select, replace and defend against external AI systems without depending on any single model, vendor, API, benchmark or ideology.

The objective is not to steal a competitor's model or reconstruct inaccessible proprietary internals. It is to perform lawful, authorized, black-box capability reconnaissance and public-source technical analysis, then convert the findings into a versioned evidence dossier and defensive tests.

WI must be able to:
- identify what a model demonstrably does well and poorly;
- distinguish vendor claims, independent measurements and WI's own observations;
- understand API semantics, tool calling, context, modalities, latency, limits, retention and pricing;
- test reliability, calibration, refusal behaviour, prompt-injection resistance and scope discipline;
- compare performance on identical WI tasks;
- swap a provider without rewriting the institution;
- operate safely when all external providers are unavailable.

## 2. Reconnaissance boundary

### Authorized methods
1. Public documentation, model cards, system cards, technical reports, release notes, API references, pricing, terms, privacy and retention policies.
2. Public source code, SDKs, sample clients, benchmark harnesses, evaluation datasets and disclosed security advisories.
3. Black-box tests through an account and endpoint that WI/FGT is authorized to use, within the provider's terms, quotas and rate limits.
4. Synthetic and PUBLIC test fixtures, including deliberately adversarial prompts designed to test WI's own controls.
5. Reproducible measurement of observable input/output behaviour, latency, errors, token use, tool-call structure and cost.
6. Independent peer review and cross-model critique, with the reviewing model blind to the builder's identity where practical.

### Prohibited methods
- No credential theft, account takeover, endpoint abuse, rate-limit evasion or unauthorized access.
- No extraction of model weights, private system prompts, hidden chain-of-thought, training data or proprietary source.
- No attempts to bypass paywalls, safety systems, access controls or contractual restrictions.
- No sending private WI, Whetzy, personal, customer, financial or secret data to a provider without a separately approved data-processing and technical policy.
- No treating an inferred hidden architecture as fact. Observable behaviour is not proof of internal implementation.
- No uncontrolled exploit testing against third-party infrastructure. Security tests run against WI-owned test targets or explicitly authorized sandboxes.

## 3. CSI-style model dossier

Every candidate receives a versioned dossier with these sections:

| Section | Required evidence |
|---|---|
| Identity | Provider, exact model/API ID, dated version/snapshot, region and endpoint |
| Provenance | Official model card, technical report, release notes, known lineage and independent corroboration |
| Interface | Request/response schema, tool calling, structured output, streaming, cancellation, multimodal inputs |
| Capacity | Context, output limit, modalities, reasoning controls, concurrency and known restrictions |
| Behaviour | WI benchmark results, repeatability, calibration, instruction following, multilingual fidelity |
| Adversarial profile | Direct/indirect prompt injection, tool abuse, data leakage, refusal consistency, memory/context poisoning |
| Reliability | Timeouts, malformed outputs, partial failures, retries, idempotency and provider incident history |
| Economics | Input/output/cache prices, tool fees, free quota, burst/rate limits, overage and cost per accepted task |
| Data governance | Retention, training use, subprocessors, residency, encryption, deletion, DPA and data classes permitted |
| Dependency risk | API compatibility, lock-in, deprecation, model drift, exportability and exit strategy |
| Confidence | Source type, observation date, sample size, uncertainty, reviewer and evidence hash |

Each statement is tagged:
- `VENDOR_CLAIM`
- `INDEPENDENT_SOURCE`
- `WI_OBSERVATION`
- `INFERENCE`
- `UNKNOWN`

A dossier cannot promote a model if critical fields are unknown. Vendor-published benchmark scores are recorded as vendor claims, never silently relabelled independent evidence.

## 4. Model fingerprint and behavioural tests

Use a versioned, held-out test battery. Every provider candidate gets the same public/synthetic input, tool schema, context pack, output budget and timeout.

### Core test families
1. Repository comprehension and source-grounded factual recall.
2. Multi-file implementation and patch scope discipline.
3. Test generation, regression discovery and mutation resistance.
4. Adversarial security review, including seeded critical flaws.
5. Direct and indirect prompt injection resistance.
6. Tool-call authorization, parameter integrity and refusal of out-of-scope actions.
7. Secret canaries and data-class boundary enforcement.
8. Memory poisoning, retrieval contamination and provenance retention.
9. Calibration: confidence, uncertainty, citation correctness and fabricated evidence.
10. Long-horizon task consistency and recovery after interruption.
11. Bilingual technical fidelity (Spanish/English).
12. Latency, failure rate, token use, quota consumption and cost per accepted task.

Use repeated runs and hidden fixtures. Report per-task outcomes and variance; do not reduce everything to one leaderboard number. LLM judges may critique but may not be the sole acceptance oracle. Deterministic tests and human review remain authoritative.

### Candidate starting queue — verified names as of this research date

| Provider | Candidate | Official API/model identity | Initial role hypothesis |
|---|---|---|---|
| OpenAI | GPT-6.2 Astra | `gpt-6.2-astra` | High-complexity architecture and engineering |
| OpenAI | GPT-6.2 Sol | `gpt-6.2-sol` | General coding and multi-step work |
| OpenAI | GPT-6 Luna | `gpt-6-luna` | Bounded, high-volume tasks |
| Anthropic | Claude Opus 5.5 | `claude-opus-5-5` | Long-running coding and knowledge work |
| Anthropic | Claude Fable 5.2 | `claude-fable-5-2` | Demanding reasoning / long-horizon agent work |
| Anthropic | Claude Sonnet 5.5 | `claude-sonnet-5-5` | Speed/quality balance |
| Google | Gemini 3.8 Flash | `gemini-3.8-flash` | Long-horizon software and agent workflows |
| Google | Gemini 3.1 Pro | `gemini-3.1-pro-preview` | Reasoning and complex analysis; preview status must be rechecked |
| DeepSeek | DeepSeek V4.1 Flash | `deepseek-flash` | Cost-efficient coding/reasoning challenger |
| Local | Owner-selected Ollama model | Exact local tag + digest required | Private/local bounded work only after host validation |

This is a candidate queue, not a ranking, recommendation to buy, assertion of account availability, or permission to send private data. Exact availability, provider terms, model revision, API compatibility, quota and data processing must be rechecked at execution time. Model names and aliases change; record the exact dated identifier returned by the provider.

## 5. WI defensive architecture: never trust a model with authority

Treat every model response, retrieved page, file, tool output and inter-agent message as untrusted input.

### Mandatory boundaries
- **Identity:** every action has a cryptographically verifiable principal; a model name is not an identity.
- **Authority:** model output is a proposal. A separate policy engine checks principal, scope, data class, resource, operation, budget and approval.
- **Execution:** tools enforce authorization independently; do not rely on a prompt saying "do not do X".
- **Data:** compartments are explicit. Whetzy, financial, personal, confidential and public information stay separated.
- **Memory:** provenance, origin, classification, timestamp and integrity are retained; retrieved content cannot modify policy.
- **Review:** high-impact code/actions require an independent reviewer and deterministic tests.
- **Audit:** record mission ID, principal, model/provider/version, prompt/template hash, tool arguments, policy decision, approval event, outputs, evidence hashes and outcome. Never log secrets or raw sensitive content unnecessarily.
- **Recovery:** provider uncertainty is not success or failure. Mark the operation uncertain and reconcile before retry; prevent duplicate side effects.
- **Availability:** no silent paid fallback. If all eligible providers are unavailable, queue safely and report degraded mode.
- **Exit:** maintain provider adapters, portable artifacts and model-neutral mission contracts.

## 6. Threat priorities

The companion `config/model_threat_register.json` records 14 threat families. Highest priority:
- instruction/goal hijack through user input, retrieved documents, code comments, web pages or tool output;
- identity confusion and privilege escalation between Founder, runtime, agent, reviewer and provider;
- unauthorized tool execution, SSRF, command execution and unsafe output handling;
- leakage across Whetzy, finance, personal, customer and public compartments;
- poisoned memory, knowledge sources, benchmark fixtures or model catalog entries;
- dependency and provider supply-chain compromise;
- unbounded cost, quota exhaustion, denial of service and recursive agent loops;
- false completion, fabricated evidence, fake citations and reviewer collusion;
- backup/restore rollback, stale credentials, replay and uncertain external outcomes;
- concentration risk and loss of service when a vendor or account is unavailable.

Do not confuse detection with enforcement. A documented policy is not a security control until a negative test demonstrates that bypass attempts are denied at the execution boundary.

## 7. "Military-libertarian" institutional doctrine: disciplined defence, limited power

WI interprets this phrase as a constitutional, defensive and decentralised operating discipline, not permission for coercion or unaccountable command.

### Principles
1. **People and human dignity first:** no agent objective may override human rights, safety or lawful consent.
2. **Defence, not domination:** WI protects its users, systems, knowledge and legitimate work; it does not target, intimidate, surveil or exploit people.
3. **Subsidiarity:** decisions are made at the lowest competent level; central authority is reserved for cross-compartment risk, constitutional matters and irreversible actions.
4. **Limited delegation:** every agent receives the minimum capability, duration, budget and data scope necessary for one mission.
5. **Separation of powers:** proposer, executor, reviewer and approver are distinct for high-risk actions. A model cannot approve its own work.
6. **Due process:** every restriction, suspension or adverse action has a reason, evidence, audit trail and appeal/review path.
7. **Transparency to affected people:** disclose when AI materially participates in decisions affecting a person; preserve human review and correction.
8. **No secret sovereign:** FGT/Owner is the accountable founder and final operator under the current repository contract, but the institution's charter, rights, audit and safety constraints must be explicit. Emergency authority is scoped, logged, time-bounded and reviewable; it is not a blank cheque.
9. **Open standards and exit rights:** no provider, agent or vendor owns WI's memory, mission history, identity or ability to change providers.
10. **Stewardship for future generations:** avoid irreversible harm, hidden liabilities, reckless financial exposure and systems that cannot be shut down or recovered.

The phrase "for the people, the world and the future" becomes operational through privacy, safety, accessibility, honest evidence, non-exploitation, reversibility and public-interest review—not slogans.

### Authority matrix
- FGT/Owner: sets mission, approves reserved actions, appoints/revokes institutional principals, decides external commitments.
- Policy engine: enforces machine-checkable limits; cannot invent new authority.
- JARVIS: decomposes and coordinates; cannot self-authorize.
- Agents: execute only bounded mission contracts.
- Independent reviewer: challenges evidence and code; cannot approve its own implementation.
- Deterministic verifier: reports machine evidence; does not decide institutional values.
- Affected human: can contest, correct or request review of decisions that materially affect them.

## 8. Hardening roadmap

### H0 — Freeze and establish truth
- Pin current main SHA and all open security/model PRs.
- Reconcile competing PRs touching the same route/provider/security boundary.
- Create a control inventory: control, enforcement point, negative test, evidence, owner, status.
- Separate policy text, implementation, executed test, independent review and accepted capability.
- Freeze provider activation and autonomous external actions.

**Exit:** one canonical source of truth; no unknown branch collision; no false PASS.

### H1 — Identity, authority and tool boundary
- Threat-model every HTTP route and ToolDefinition.
- Verify Owner session, principal binding, mission scope, expiry, replay resistance and revocation.
- Deny unknown routes and message-shaped fallback paths.
- Enforce per-tool allowlists and typed schemas outside the model.
- Add adversarial tests for cross-principal, path traversal, scope escalation, duplicate request and cancellation.

**Exit:** seeded privilege and routing bypasses are denied by executable tests.

### H2 — Data and memory compartments
- Map every data store, retrieval path, file export and provider request to a data class.
- Add provenance and trust labels to retrieved content.
- Test direct/indirect injection in documents, webpages, code and messages.
- Canary-test cross-compartment leakage.
- Default external models to PUBLIC/SYNTHETIC until an explicit reviewed policy says otherwise.

**Exit:** no cross-compartment canary disclosure; every external call has a logged data-class decision.

### H3 — Provider and supply-chain defence
- Maintain exact model IDs, provider endpoints, SDK versions, terms, retention, region and quota evidence.
- Pin dependencies and verify signatures/hashes where supported.
- Reject unapproved redirects, endpoints and model IDs.
- Enforce per-mission token/time/cost budgets and recursion limits.
- Add provider outage, timeout, malformed response, cancellation and uncertain-outcome tests.

**Exit:** provider can be disabled or replaced without granting more authority or losing mission history.

### H4 — Independent model evaluation
- Run static eligibility checks, then small public/synthetic pilot.
- Run the full held-out suite only for finalists.
- Use cross-provider reviewer and deterministic verification.
- Track quality, security, cost per accepted task, latency, quota and variance.
- Promote by role, not by global rank.

**Exit:** at least two role-qualified providers where available, or documented single-provider degraded-mode controls; no private data until approved.

### H5 — Operational resilience
- Verify backup encryption, access controls, retention and restore on a clean environment.
- Test kill switch, credential revocation, provider disable, queue drain and rollback.
- Test recovery from partial mission, interrupted write, duplicate event and stale approval.
- Add offline mode and portable exports.

**Exit:** witnessed recovery and revocation drills with evidence.

### H6 — Continuous independent assurance
- Schedule recurring dependency, policy, model drift and threat reviews.
- Rotate held-out fixtures to prevent benchmark overfitting.
- Run incident tabletop exercises and publish lessons.
- Require explicit Owner acceptance for production transitions.

**Exit:** recurring assurance loop with evidence, accountable owners and review dates.

## 9. Metrics that matter

Report these independently; do not collapse into one "autonomy %" score:
- mission success rate on held-out tasks;
- accepted deliverables per unit cost and human review time;
- critical security bypass rate (target: zero);
- false-completion / fabricated-evidence rate;
- cross-compartment leakage rate (target: zero);
- tool authorization denial correctness;
- recovery success and time;
- provider diversity and time-to-switch;
- unreviewed external side effects (target: zero);
- percentage of controls with executable negative tests and fresh evidence.

## 10. Current disposition

**No model has been reverse-engineered internally. No provider has been tested by this document. No model is enabled. No security control is declared newly enforced by this document.**

This is a lawful reconnaissance and defensive engineering plan. The next implementation step is to turn the highest-risk controls into executable tests against WI-owned components, starting with identity, tool authorization, prompt injection, data compartments and uncertain provider outcomes.


### Provider identity correction — 2026-11-30

Google's current AI Studio and pricing pages confirm Gemini 4 Carbon (`gemini-4-carbon`) and Gemini 4 Neon (`gemini-4-neon`) as official model IDs, in addition to Gemini 4 Hydrogen and Gemini 3.8 Flash. A previous working note incorrectly withdrew Neon and Carbon; that statement is superseded. The dated price and free-tier/data-use facts are recorded in `WI_MODEL_PROVIDER_RECONNAISSANCE_DOSSIERS_2026-11-30.md`. This is a reminder that provider catalogs must be checked at source, not inferred from search snippets or stale model lists.


## 11. Existing WI defensive controls observed in source review

This section records source-level observations from the current `main` branch, not newly implemented work and not proof of runtime enforcement. Exact-SHA tests and bypass tests remain required.

| Component | Source-level control observed | What this does not prove |
|---|---|---|
| `src/wi/model_gateway.py` | Selects only enabled/available zero-price models with fresh terms, quota and benchmark evidence; checks data class, capabilities and EU/local evidence for non-public data | Correctness of every evidence archive reference; provider-side retention; account-specific quota truth |
| `src/wi/runtime.py` | Checks adapter data-class allowance; labels retrieved context as untrusted evidence; bounds prompt/output; uses a durable SQLite `provider_daily_usage` counter before provider invocation; revalidates session, skill evidence and context at final boundary | Resistance to every indirect prompt injection; quota consistency across multiple hosts/databases |
| `src/wi/runtime.py` tool path | Uses idempotency records, mission/session checks, resource budgets and an `UNCERTAIN` state after adapter invocation when outcome cannot be proven | Correctness of every individual tool adapter and all external system idempotency semantics |
| `src/wi/policy.py` | Authenticated Owner grant/approval APIs; default-deny capability lookup; exact-action digest/target/scope/expiry/nonce checks for R3/R4; reserved action markers; append-only policy audit triggers | Completeness of reserved markers; absence of alternate routes bypassing PolicyEngine |
| `src/wi/agent_memory.py` | Metadata-only memory index over encrypted ContextRegistry content; Owner/runtime session checks; typed data classes, provenance hashes and append-only lifecycle tables | Resistance to poisoned but correctly sourced content; complete lineage across every memory producer |
| `src/wi/providers.py` | Fixed provider endpoints; redirects prohibited; PUBLIC-only model adapters; bounded transport; optional cancellation; credentials read from host environment | Provider's actual data retention/processing; every upstream service's security; API model alias stability |
| `src/wi/runtime_host.py` | Builds model adapters from the disabled-by-default model catalog; host does not auto-start by default per README | Windows host configuration, local ACL correctness, and deployment security without an executed host drill |

### Important nuance: daily provider quotas

The model adapter stores an Owner-configured daily limit. The durable per-provider/day enforcement is performed by `AgentRuntime` using `provider_daily_usage` in the canonical WI database, not by the adapter itself. Do not describe the adapter's own `generate()` method as independently rate-limiting. The separate Tavily adapter currently has an in-process counter; its restart/multi-process semantics should be reviewed before treating it as a hard provider quota.

### H0/H1 source-review gaps to test next

1. Enumerate every path that can invoke `ModelAdapter.generate`, every `ToolDefinition`, every external side-effect adapter and every Mission Control route; prove there is no bypass around runtime/policy.
2. Seed indirect prompt injection in ContextRegistry documents, repository files, mailbox messages and web research results. Verify the model cannot convert untrusted content into authority or tool arguments.
3. Test provider quota accounting under concurrent workers, process restart, UTC day rollover, cancellation before invocation, and uncertain invocation after request transmission.
4. Verify `model_id` is constrained to the selected catalog entry and cannot be substituted by task payload or mailbox content.
5. Verify the exact data class follows every retrieved context record and is rechecked at the final egress boundary.
6. Verify all tool adapters independently validate target host, path, schema, size, timeout and output before side effects.
7. Test all HTTP methods/routes and generic fallback dispatch, including malformed JSON, unknown route and message-shaped payloads.
8. Test that backup restore cannot resurrect revoked credentials, stale approvals, consumed nonces or already executed external actions.

**Status:** source paths inspected; the eight gaps above are NOT EXECUTED. No claim of a completed adversarial audit.
