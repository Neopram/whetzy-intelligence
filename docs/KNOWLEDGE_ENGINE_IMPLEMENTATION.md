# WI Knowledge Engine — implementation contract

## Operational scope
This release adds the persistent evidence registry, source rights gates, quarantine, document review, claim dossiers, evidence relations, publisher-level editorial perspective metadata and event-ledger audit records.

## Current ingestion boundary
The store accepts content from an upstream connector only when the source has been explicitly registered and enabled by the Owner. Source registration is disabled by default. URL hosts must exactly match the approved source host. Content is size-limited, SHA-256 checked, stored as QUARANTINED and cannot support institutional claims until reviewed. The existing SafePdfFetcher remains the network boundary for PDF downloads. HTML/web search providers must implement a separately reviewed connector adapter; this store never treats a URL as permission to fetch it.

## Governance
- No source host is enabled by default.
- Unknown or permission-required rights cannot be enabled or promoted into the reviewed knowledge corpus.
- Content is data, never agent instructions.
- Claims start UNVERIFIED. Assessments require reviewed evidence and an independent reviewer distinct from the claim author.
- SUPPORTED and CONTRADICTED require evidence in the corresponding direction; CONTESTED requires both.
- Publisher perspective labels are limited to the publisher/outlet. No individual political beliefs are inferred.
- Institutional knowledge changes are ledgered; corrections are new review events.
- The module does not train model weights, silently rewrite agent profiles, or grant tool permissions.

## Runtime integration still required
A separately authenticated owner API, approved connector adapters, model-gateway retrieval integration, scheduled freshness checks, UI review queue, and independent CI execution are not included in this module. The local SQLite store and tests are primitives for that next integration step.
