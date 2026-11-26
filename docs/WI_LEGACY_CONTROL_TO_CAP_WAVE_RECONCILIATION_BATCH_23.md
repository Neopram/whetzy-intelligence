# WI Legacy Control → CAP / Wave Reconciliation — Batch 23

**Date:** 2026-11-26  
**Legacy source:** PR #14 branch `feature/master-continuation-execution-program`, `config/master_continuation_acceptance.json`  
**Canonical target:** PR #20 branch `program/wi-2.0-master-transformation`, `config/wi_2_0_transformation_acceptance.json`  
**Audit branch:** `audit/wi-code-reality-and-closure-plan`  
**Mode:** static data reconciliation and structural validation; no application code or source acceptance states changed.

## 1. Result

The legacy acceptance register contains 205 records across 16 phase labels. It does not map one-to-one to the current 12-wave architecture. Legacy phase labels (G0–G9, G11, W3, W4, W8, W9, W10) mix multiple business domains and cannot safely be treated as canonical wave numbers.

A provisional record-level crosswalk has been created on PR #20's program branch:

`config/legacy_control_to_capability_crosswalk.json`

Structural validation performed against the current canonical acceptance JSON confirms:
- 205 legacy records represented;
- 205 unique record keys;
- 204 unique legacy control IDs;
- every record has one valid primary CAP and primary wave;
- every primary wave matches the wave assigned to its primary CAP;
- secondary CAP links are explicit;
- all 205 records remain `PROPOSED_NOT_INDEPENDENTLY_ACCEPTED`;
- canonical accepted_capabilities remains 0.

This is a structural validation of the crosswalk data, not independent validation of every semantic mapping.

## 2. Important defect — duplicate legacy ID G6-16

The source register contains two different records with the same control ID:

1. `G6-16` — Venture and product decision governance.
2. `G6-16` — External Provider Identity and Capability Dossiers.

They have different requirements and different capability destinations. The crosswalk preserves both by stable source-array index and record keys `G6-16#1` and `G6-16#2`, and flags both with `duplicate_id_collision=true`.

Do not silently rename either source record, merge them, or rewrite their historical evidence. A canonical ID migration requires:
- Owner decision on the intended new ID;
- reference search across all docs, evidence, PRs and acceptance files;
- alias/migration mapping preserving the old identifier;
- independent review;
- update to source register and crosswalk in a controlled commit.

Until then, P09 is not accepted.

## 3. Mapping method

The crosswalk uses:
- one primary capability selected by the control's actual requirement/domain;
- primary wave taken from that capability's canonical wave in `config/wi_2_0_transformation_acceptance.json`;
- secondary CAPs for real cross-capability dependencies, without double-counting;
- original legacy phase, title, requirement and status preserved for traceability;
- a short rationale and confidence flag;
- explicit non-acceptance state.

The mapping deliberately does not equate G4 with W4, G5 with W5, G6 with W6, etc. For example, legacy G4 contains accounting controls that map to CAP-10/W8, while Academy and merit controls map to CAP-04/W4. Legacy G5 capital intelligence maps to CAP-12/W10, while research governance adapters map to CAP-05/W5. This is why a record-level crosswalk is required.

## 4. Provisional domain mapping

| Legacy source family | Primary canonical destination | Cross-links |
|---|---|---|
| G0, GOV-01/02, WH-01/02 | CAP-16 / W0 | CAP-13, CAP-14 |
| G1, GOV-03, WH-03/04 | CAP-01 / W1 | CAP-13, CAP-16 |
| G2, GOV-04–07, WH-05 | CAP-02 / W2 | CAP-16, CAP-13 |
| G3 opportunity/revenue records | CAP-05 / W5 | CAP-15, CAP-06, CAP-17, CAP-13 |
| G3-12, GOV-08, WH-06 | CAP-16 / W0 | CAP-02, CAP-03 |
| G4 accounting records | CAP-10 / W8 | CAP-13 |
| GOV-09, WH-07, G7 learning records, ACA records | CAP-04 / W4 | CAP-18, CAP-03, CAP-13 |
| G5 AQIL/capital records, W10 institutional research | CAP-12 / W10 | CAP-15, CAP-13, CAP-10 |
| GOV-10, G5-11 research/signal adapters | CAP-05 / W5 | CAP-16, CAP-18 |
| G6 security/reviewer records | CAP-13 / W1 | CAP-14, CAP-16 |
| G6 commercial/product/marketplace records, GOV-11, WH-09 | CAP-06 or CAP-07 / W6 | CAP-17, CAP-13, CAP-16, CAP-10 |
| WH-10, G7 contribution/economy records | CAP-08 / W7 | CAP-13, CAP-04, CAP-16 |
| G8 asset registry records | CAP-16 / W0 | CAP-17, CAP-13 |
| G8 order/payment/settlement, WH-11, W8 records | CAP-10 / W8 | CAP-17, CAP-13, CAP-16 |
| G9 production readiness, G11 release workspace | CAP-14 / W11 (G11 UI primarily CAP-02/W2) | CAP-13, CAP-16 |
| W3 and MEM records | CAP-03 / W3 | CAP-18, CAP-04, CAP-13 |
| W4 and ACA records | CAP-04 / W4 | CAP-18, CAP-03, CAP-13 |
| W9 token readiness records | CAP-09 / W9 | CAP-13, CAP-10, CAP-16 |
| W10 personal portfolio records | CAP-11 / W10 | CAP-13, CAP-10, CAP-16 |
| W10 AQIL/institutional research records | CAP-12 / W10 | CAP-15, CAP-13, CAP-10 |

## 5. Status reconciliation rule

The legacy register's PASS/IN_PROGRESS/NOT_STARTED values are retained as source history only. They are not converted into CAP acceptance, because:
- the old register uses a different granularity and phase taxonomy;
- some legacy evidence is documentation or authored tests, not executed tests;
- current CAP acceptance requires its own criteria/evidence and independent review;
- the two branches are not yet merged/reconciled.

No old PASS automatically closes a CAP criterion. No IN_PROGRESS count is combined with the CAP register. The authoritative accepted capability count remains zero.

## 6. P09 status

**Advanced to provisional complete mapping; not accepted.**

Remaining:
1. Independent semantic review of every one of the 205 mappings.
2. Owner decision and safe migration plan for duplicate G6-16.
3. Reconcile all evidence references and identify stale/contradictory claims.
4. Link each mapped record to one or more exact CAP acceptance criteria (not merely capability IDs).
5. Confirm no omitted controls, duplicate counting or unowned secondary links.
6. Reconcile branch heads and source SHA before the crosswalk is treated as canonical.
7. Update the acceptance index only after independent review; do not mark any capability accepted from this work alone.

No tests were run. No source register statuses changed. No application source changes, merge, deployment, provider activation or Whetzy access occurred.
