# WI Owner Manual Configuration Map

This is the current manual configuration surface. Edit only declarative configuration files; do not edit the SQLite event ledger or policy code to change ordinary organization settings.

| Area | File | What the Owner can configure |
|---|---|---|
| Agent roster | config/agents.json | Founding agent identities, role seed, department and initial career metadata |
| Departments | config/departments.json | Division and department registry |
| Skill taxonomy | config/skill_taxonomy.json | Skill families and specialization taxonomy |
| Office campus | config/office_layout.json | Floor names, department mapping, rooms, room type, geometry and presence freshness |
| Office layout contract | config/office_layout.schema.json | Valid shape and geometry constraints for the office layout |
| Model selection | config/model_catalog.json | Provider/model IDs, verified free status, quotas, terms, context, data classes and benchmark scores |
| Model catalog contract | config/model_catalog.schema.json | Model catalog validation contract |
| Merit & rewards | config/merit_rubric.json | Evidence dimensions, score weights, reward tiers and invalidating integrity flags |
| Merit contract | config/merit_rubric.schema.json | Merit rubric shape and safety invariants |
| Presence events | config/agent_presence_event.schema.json | Runtime-to-office location event payload contract |
| Live knowledge sources | config/knowledge_sources.json | Source allowlist, legal status, compartments, PDF limits and freshness |
| Market coverage | config/market_coverage.json | Research-only market universe, strategies and signal gates |
| Avatar registry | config/avatar_registry.json | Avatar capacity, reserved slots and licensing policy |
| Mentorship | config/mentorship_policy.json | Mentor assignment, cross-domain learning and WI succession |
| Institutional Pulse | config/institutional_pulse.json | Survey subjects, question types, privacy and retention |
| Chamber governance | config/chamber_governance.json | Congress chambers, quorum and financial signal approval |
| Whetzy integration | config/whetzy_integration_manifest.json | Read-only service principal and allowed/forbidden scopes |

## Safe editing procedure
1. Make a branch or edit in a separate pull request.
2. Change only the intended configuration file.
3. Validate JSON syntax and the corresponding schema.
4. Review the diff before merging.
5. Run the full WI test suite once CI runners are available.
6. Keep a known-good prior version for rollback.

## Current limitations
- There is no graphical Owner Configuration Center yet; V2 registries are declarative configuration and are not yet wired to a production editor. These settings are edited as repository configuration.
- The current office renderer reads the office layout from the repository configuration; it does not provide drag-and-drop editing.
- Model catalog and knowledge-source allowlist are intentionally empty until free terms, quota, data retention, licenses and benchmark evidence are checked. Do not invent model scores or set free status based on marketing claims.
- Agent presence events must be emitted by an authenticated runtime. PresenceService validates the event shape but does not authenticate the caller.
- Do not edit security invariants, wallet custody boundaries, live-trading prohibition or policy engine rules through ordinary configuration.
- Market coverage taxonomy does not imply live data coverage or permission to trade; every instrument and venue needs its own verified data and license record.
- The Owner remains the only authority for reserved external, financial and venture-pilot decisions.

## Runtime recovery and budget operations

The Owner runtime console exposes evidence-referenced recovery controls. These are operational records, not ordinary declarative configuration:

- GET /api/owner/runtime/actions/unresolved and POST /api/owner/runtime/actions/reconcile manage interrupted external tool actions without replay.
- GET /api/owner/resource-budgets/outstanding and POST /api/owner/resource-budgets/reconcile list and resolve individual provider/compute/tool/storage reservations.
- Each disposition requires a durable evidence reference. Estimated settlements are distinguished from measured usage; a measured settlement cannot be silently released.
- Tool-action reconciliation and its matching tool reservation are updated in one SQLite transaction; the shared EventLedger is mandatory for every reconciliation write. Primary provider and non-tool auxiliary reservations use the separate budget route.
- Idempotent budget-reconciliation retries verify that the current reservation row still matches the recorded status, units, estimate flag and overrun. State drift fails closed.

These routes require a verified Owner session. A non-empty evidence reference is currently an Owner attestation/reference; the system does not independently fetch or validate a third-party provider receipt. Evidence artifact verification remains a separate acceptance gap.

## Future Owner Configuration Center
A graphical editor will be added only after owner authentication and policy integration. It must provide schema validation, preview/diff, change history, rollback, confirmation for sensitive changes and server-side authorization. UI controls must never be treated as permission checks.
