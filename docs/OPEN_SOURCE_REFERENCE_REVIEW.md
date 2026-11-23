# Open-Source Reference Review

Reviewed through GitHub repository files on 2026-11-24. This is a design-pattern review, not an endorsement, security audit, dependency approval or claim that WI integrates these projects.

| Project | Observed design ideas | WI adaptation | Not adopting |
|---|---|---|---|
| [ClawMetry](https://github.com/vivekchand/clawmetry) | Timeline of real agent sessions/tool calls, per-runtime cost visibility, health/alerts, explicit runtime compatibility limits, observation as default, controls opt-in | Event-backed Mission Timeline; per-provider/agent usage; runtime capability matrix; clear distinction between observed, inferred and controllable state | No copying code/assets; no reliance on proprietary paid features; no assumption all runtimes expose the same telemetry |
| [Personal Model](https://github.com/Intuition-Lab/personal-model) | Evidence-linked memory, inspect/correct/export, provenance and portable context across model clients | WI's compact historical ledger, provenance links, corrections as superseding events, model/runtime continuity protocol | No importing personal activity surveillance; no automatic capture of unrelated private data |
| [Hexis](https://github.com/QuixiAI/Hexis) | Provenance as a structural property of recall; source attribution; contradiction tracking; distinction between observed state and inferred beliefs | Every memory claim must carry source/trust/freshness metadata; contradiction register; retrieval exposes evidence, not unsupported summary | No adoption of its architecture or code without separate license/security review |
| [Gentleman AI](https://github.com/Gentleman-Programming/gentle-ai) | Dependency-first onboarding, persistent memory, skills, SDD, permissions and repeatable agent configuration | WI startup orientation, project registry, dependency inventory and policy-first agent readiness | WI development remains direct GitHub implementation by ChatGPT; no external coding agent as project executor |
| [Go API Boilerplate](https://github.com/vardius/go-api-boilerplate) | Event-sourced aggregates, versioned events, projections, transactional outbox, standard-library-first approach, contract tests | Keep initial runtime lean; evolve toward transactional event/projection handling and contract suites before production | No wholesale framework adoption or unnecessary services |

## Design conclusions
1. Mission Control must display real events, not synthetic agent animations.
2. Observation, inference, permission and control are different states and must be visible.
3. Memory recall is incomplete without provenance, freshness, confidence and correction history.
4. Model/runtime upgrades are migrations with regression tests, not silent replacement.
5. A project registry and startup checklist should make agents understand the current repository before receiving work.
6. Provider integration needs an explicit capability matrix; never imply that a runtime exposes data or supports pre-action blocking when it does not.
7. Avoid copying code; implement WI-specific contracts and conduct license/security review before any dependency is adopted.

## Known limitation
GitHub code search excerpts and selected project documentation do not substitute for full repository, dependency, license, security and maintenance audits. No third-party code is copied into WI by this review.
