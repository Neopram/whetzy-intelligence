# WI-PO-04 — F2 EventLedger Writers, Attribution and Integrity

**Role:** Data Integrity Engineer + Security Guardian  
**Mode:** INVENTORY_THEN_SCOPED_IMPLEMENTATION  
**Depends on:** WI-PO-03 verified authorization boundaries for affected writers

## Mission

Establish a complete, evidence-backed view of every EventLedger mutation and prove attribution, transaction consistency, append-only guarantees and recovery semantics.

## Required work

1. Regenerate the actor/writer inventory from the current exact SHA. Record the scanner's language, path and AST limitations.
2. Identify every direct append, transaction append, wrapper, adapter, repository method, migration, import alias and dynamic dispatch path.
3. Classify each writer individually: actor source, authenticated principal, operation, data classification, transaction, authorization, idempotency, append semantics, tests and reachability.
4. Distinguish static candidates from confirmed runtime call paths. Do not extrapolate a summary count into complete coverage.
5. Trace actor identity from trusted request/session or controlled system principal through service to the ledger write.
6. Verify that authorization and write occur in the same trusted transaction/context where required.
7. Review hash/canonicalization rules, sequence ordering, concurrent writers, rollback, corruption detection and replay/idempotency behavior.
8. Add targeted tests for missing actor, spoofed actor, owner mismatch, race, interrupted write, duplicate event and chain tampering.
9. Independently review every high-risk mutation boundary.

## Deliverables

Fresh writer inventory; per-writer classification table; uncovered/dynamic path register; transaction and trust-boundary diagrams; integrity tests; findings and closure evidence.

## Acceptance

Every in-scope writer is classified individually or explicitly BLOCKED with an exact reason. No actor attribution is treated as authentication by itself. Required mutation and tamper tests execute and pass. Static inventory limitations remain documented.

## Stop conditions

Stop on unexplained writer paths, untrusted actor injection, ambiguous transaction ownership or any risk of modifying canonical audit history. Never rewrite historical production ledger data.