# Continuous Intelligence & Coordination Layer

This increment adds the durable coordination service primitive and automated tests.

## Coordination
- Typed agent messages, handoffs, task updates, dissent, alerts, learning proposals and decision requests.
- Priority-aware inboxes, correlated threads, acknowledgements and evidence references.
- Every operation requires a trusted-host token verifier returning an authenticated principal.
- Agent-to-agent routing is compartment-aware. Owner/deputy principals can coordinate across compartments.
- Message bodies stay in the local coordination database. The append-only event ledger stores metadata only.
- Bounded message length, subject length, evidence references and inbox/thread pagination.

## Important activation boundary
The service is **not attached to Mission Control, an agent worker or an external transport**. No unauthenticated HTTP chat endpoint is introduced. The trusted host must supply session verification and compartment metadata, then expose authenticated endpoints with CSRF/rate-limit protections. The existing Headquarters remains read-only.

## Autonomy semantics
Agents may propose work, dissent, request help and hand off tasks within their verified compartments. Communication does not grant tool permissions, expand data access, approve missions, spend money or authorize financial operations. Learning proposals remain proposals until reviewed and evaluated.

## Validation
Unit tests cover authenticated routing, compartment boundaries, owner override, acknowledgement, thread isolation, metadata-only ledger entries and payload limits. CI execution remains a separate release gate.
