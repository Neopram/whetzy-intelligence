# W8 — Financial Operations
## Implementation-scope closure for sequencing — 2026-11-25

**Sequencing status:** CLOSED FOR SEQUENCING  
**Acceptance status:** IN_PROGRESS — NOT ACCEPTED  
**Tests/CI:** NOT EXECUTED  
**Financial authority:** FGT retains all financial, custody, tax and legal decisions  
**Budget:** EUR 0 additional spend

## Scope inventory

| Package | Foundation on continuation branch | Remaining acceptance blockers |
|---|---|---|
| W8.1 Accounting policy/entity boundary | Versioned WI_OPERATING-only accounting policy, qualified Agent review and separate FGT approval | Actual legal entity, adviser evidence, statutory basis and independent accounting review |
| W8.2 Chart/opening balances/journal lifecycle | Versioned chart templates, controlled application, evidence-bound opening balances, DoubleEntryBook schema v2 and effective-date period locks | General journal/reversal authorization, migration/rollback rehearsal, real evidence and universal write-path verification |
| W8.3 Invoice/expense/payment evidence | Canonical immutable document and payment evidence registry with source binding and idempotency | Source authenticity, complete gross/net/tax fields, attachments/retention and professional classification |
| W8.4 Settlement/revenue evidence | FinancialOperationsWorkspace reuses W5 orders, settlement, bank references, revenue assurance and accounting | Verified provider event intake, authenticated bank evidence, fee/refund/chargeback completeness and qualified recognition |
| W8.5 Treasury compartments | Six WI_OPERATING read-only classifications; TRADING/DEFI/REWARDS limits remain zero | Actual reviewed risk calibration, stress/concentration analysis and dual control |
| W8.6 Cash-flow intelligence | Deterministic best/base/worst ledger-basis scenarios from approved evidence | Verified cash, history/backtesting, recurring schedules and independent review |
| W8.7 Tax/VAT obligations | Evidence-only jurisdiction-bound obligations with UNASSESSED treatment | Qualified jurisdiction-specific adviser determination, completeness and recurring deadline validation |
| W8.8 Period close/audit | Immutable snapshots, fingerprints, exception gates, qualified review, FGT close and effective-period locks | Subledger completeness, reversal governance, export/retention and external audit |
| W8.9 Mission Control/recovery | Integrated financial dashboard, encrypted-vault-only backup path, isolated restore preview and runbook | Approved production key provider, backup/restore and migration rehearsals, access revocation and incident exercises |

## Non-negotiable boundaries

- The accounting book is an internal control primitive, not statutory accounting certification.
- A source reference or digest is not proof that a bank, invoice, payment or legal document is authentic.
- Payment evidence is not bank settlement; a ledger balance is not verified cash; accounting profit is not distributable profit.
- Founder personal finances and all Whetzy finances, assets, data, IP and customers remain outside WI_OPERATING.
- No bank connection, payment, payout, tax filing, wallet, custody, transfer, trade or withdrawal is enabled.
- No token reserve, agent reward or personal portfolio balance is created by W8.
- All test files remain authored but **NOT EXECUTED**. No CI, migration rehearsal, backup/restore drill or external review has been represented as completed.

## Sequencing decision

W8.1–W8.9 have implementation foundations, documented limitations and authored regression coverage. W8 is therefore **closed for sequencing only**, allowing W9 Token Readiness design to proceed. This is not acceptance, production readiness, statutory accounting, verified cash, or authorization to execute financial operations.

W8 acceptance remains blocked until the tests execute on a trusted runner; qualified independent accounting, tax and security reviews complete; evidence authenticity and legal-entity boundaries are verified; and backup, restore, migration and incident exercises pass.
