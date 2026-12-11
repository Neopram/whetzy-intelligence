# WI-PO-06 — F4 System Integration and Functional Closure

**Role:** Systems Integration Architect + Test Engineer  
**Mode:** CONTRACT_TRACE_AND_IMPLEMENT  
**Depends on:** F1 security and F2/F3 data contracts

## Mission

Verify that WI capabilities operate as connected end-to-end workflows rather than isolated modules, mocks or documentation promises.

## Required work

1. Build producer/consumer graphs for API routes, UI actions, services, agents, events, jobs, persistence and external adapters.
2. Trace user journeys through browser/UI → route → authorization → service → model/tool/provider → event/ledger → persistence → response/UI.
3. Validate request/response schemas, state transitions, idempotency, error contracts and version compatibility.
4. Map all 18 capabilities and 12 waves to actual code, configuration, UI, tests and runtime evidence.
5. Detect orphan modules, dead routes, unreachable tools, empty registries, disabled adapters, mock-only paths and feature flags.
6. Verify provider-neutral gateways and explicit budget/cost enforcement; disabled connectors remain clearly disabled.
7. Test complete workflows with deterministic fake providers and isolated test data before any external integration.
8. Fix only evidenced integration gaps, in small packages with direct tests.
9. Update architecture and operator docs to match actual behavior.

## Deliverables

End-to-end execution graph; capability integration matrix; orphan/unreachable/disabled inventory; API and event contract results; workflow tests; fixed packages; updated handoff.

## Acceptance

Every claimed in-scope capability is labeled implemented, integrated, tested, verified, disabled or blocked with evidence. Critical user journeys pass across layers. No documentation-only capability is described as functional.

## Prohibitions

No live external provider calls, purchases, customer contact or production mutation without explicit authorization.