# WI Commercial Experiment and Revenue Evidence Ledger

**Status:** local evidence-recording primitive implemented; no customer contact, contracting, invoicing, payment or external commercial action is automated.

## Why this exists

A venture idea is not a customer. A qualified lead is not a signed contract. An invoice is not collected revenue. A payment record is not proof of bank settlement. WI must preserve those distinctions.

## Experiment contract

Every experiment requires:
- falsifiable hypothesis;
- defined target buyer;
- measurable success metric;
- cohort definition;
- stop rule;
- currency;
- zero cost ceiling.

Only the Owner can approve and activate an experiment. The current implementation enforces a zero-cost ceiling. External outreach, paid acquisition, contracts and other commitments remain separately Owner-reserved and are not performed by this module.

## Buyer pipeline

Buyer references must be pseudonymous and consent/legitimate-basis evidence must be recorded. Direct personal data is not a supported field.

Stages:
`LEAD → QUALIFIED → PROPOSAL → SIGNED → INVOICED → COLLECTED → REFUNDED`

A buyer may also become LOST before collection. Progression requires a recorded evidence item appropriate to the stage:
- QUALIFIED: public demand signal, buyer interview or willingness-to-pay evidence;
- PROPOSAL: willingness-to-pay evidence;
- SIGNED: signed contract evidence;
- INVOICED: invoice evidence;
- COLLECTED: payment-collected evidence;
- REFUNDED: refund evidence.

Contractual and financial stages require Owner authorization.

## Evidence and revenue metrics

Every evidence record includes a source reference and SHA-256 digest. Interviews and willingness-to-pay records require a pseudonymous buyer reference and consent reference. Signed contracts, invoices, collections and refunds require Owner recording, buyer reference and integer minor-unit amounts.

Metrics distinguish:
- pipeline counts by stage;
- signed contracts;
- invoices issued;
- gross collected amount evidenced;
- refunds evidenced;
- payment processing, infrastructure, support and other direct variable costs;
- acquisition costs and fixed costs;
- contribution before acquisition, after acquisition and after fixed costs (before tax).

Cost evidence types require Owner recording, source reference/hash, amount and currency. These calculations are only as reliable as the evidence entered and do not establish cash settlement or statutory treatment.

The module does not calculate tax, VAT, FX, cash balance or statutory revenue recognition. Its contribution calculations are not net profit. Net collected before costs is not net profit and is not a substitute for bank reconciliation.

## Privacy and safety

- No names, email addresses, phone numbers, payment credentials or card/bank details are stored as buyer identifiers.
- No automatic outreach, scraping of private contact data, CRM synchronization, invoice issuance, payment acceptance or refunds.
- Evidence references should point to access-controlled records held elsewhere; do not store sensitive documents in the registry.
- All external communications and commitments remain Owner-gated.

## Usage sketch

```python
ledger = host["commercial_evidence"]
ledger.create_experiment(
    actor_id="owner", experiment_id="exp-001", venture_id="venture-001",
    title="Training provider skill-gap reports",
    hypothesis="Small providers will pay for independently evidenced skill-gap reporting",
    target_buyer="Independent training providers",
    metric="Qualified interviews and verified willingness-to-pay",
    cohort="Publicly reachable training providers",
    stop_rule="Stop after 10 interviews if fewer than 2 confirm the problem",
)
ledger.approve_experiment(actor_id="owner", experiment_id="exp-001",
                          approval_ref="owner-approval:exp-001")
ledger.activate_experiment(actor_id="owner", experiment_id="exp-001")
```

This creates an approved zero-cost experiment. It does not contact buyers.

## Tests

`tests/test_commercial_evidence.py` covers Owner approval, zero-budget constraints, pseudonymous buyer records, consent references, evidence-gated pipeline progression, Owner-gated contractual/financial stages, duplicate/hash validation and collected/refunded metrics. Tests remain unverified until CI can execute them.
