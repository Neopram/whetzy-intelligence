# WI Agent Institution, Academy and Venture Staffing — 2026-11-28

**Status:** integrated machine-readable design and candidate mapping; qualification, staffing and runtime activation remain pending.  
**Authority:** FGT / Owner.

## 1. Verified institutional inventory

| Registry | Count / state |
|---|---:|
| Registered profiles | 39 |
| Canonical departments | 22 |
| Academy curricula | 46 (4 pre-existing + 42 added) |
| Agent-specific learning paths | 39 |
| Business Ventures & Revenue studios | 6 |
| Non-binding studio talent-pool references | 23 |
| Runtime principals | 0 |
| Headquarters presence assignments | 0 |
| Enabled/available models | 0 |

Learning paths are proposals, not enrollments, certificates, proof of competence, staffing assignments or permissions.

## 2. Existing agent roster

### WI Core — 5
- WI — Global Director, mentor and FGT strategic adviser.
- Mission Orchestrator — mission planning and task lifecycle.
- Independent Auditor — independent verification and challenge.
- Security Guardian — security policy and threat review.
- System Improver — architecture and continuous improvement.

### Whetzy — 9
- Bugs Bunny — strategy and division coordination.
- Lola Bunny — product and UX.
- Road Runner — engineering and performance.
- Wile E. Coyote — QA and reliability.
- Daffy Duck — red team and adversarial review.
- Tweety — user research and support intelligence.
- Sylvester — competitive intelligence and growth.
- Porky Pig — documentation and content systems.
- Marvin the Martian — security and privacy.

### Financial Intelligence — 19
- Bulma — financial systems and market-data engineering.
- Gohan — financial research and hypothesis design.
- Vegeta — provisional cross-asset market strategy and mentorship.
- Piccolo — financial risk and controls.
- Trunks — backtesting and validation.
- Krillin — financial data quality and operations.
- Android 18 — portfolio and exposure analytics.
- Beerus — critical risk escalation.
- Atlas — global macro and regime research.
- Orion — FX and currency markets.
- Terra — commodities and energy markets.
- Vega — derivatives and volatility.
- Mercury — market microstructure and execution research.
- Quanta — quantitative research and statistical arbitrage.
- Cipher — digital assets and on-chain research.
- Hermes — event-driven and corporate-actions research.
- Aster — equity fundamentals and sector research.
- Sable — fixed income and credit research.
- Mosaic — alternative data and provenance.

### Other functions — 6
- Whis — Financial Independent Audit.
- Aegis — independent financial red team.
- Felix — Treasury stewardship and reconciliation.
- Pixel — Whetzy Product Excellence, accessibility and ethical gamification.
- Whetzy Auditor — Whetzy Independent Audit.
- Themis — regulatory, licensing, privacy and IP issue spotting.

Character/callsign names are internal identity conventions. Public-facing imagery must use original or properly licensed assets; names and visual assets require IP/brand review before external commercialization. Current avatar records are briefs, not rendered assets.

## 3. Institutional structure and portfolio boundaries

config/institutional_divisions.json defines two non-authorizing overlays:
1. **WI Institutional Operations:** governance, identity, security, Mission Control, memory, resources, finance controls, audit and continuity.
2. **WI Business Ventures & Revenue:** venture discovery, validation, development, commercialization and operating economics.

Whetzy remains an independent portfolio business and WHETZY security compartment. No revenue, customer data, credentials, IP or production authority is commingled. Existing department IDs and compartments are preserved; the division layer does not create legal entities or authorizations.

Financial Intelligence remains an independent research/paper-only function, not assumed operating revenue.

## 4. Six commercial studios

config/venture_studio_staffing.json establishes the following non-binding pools:

| Studio | Capability departments | Candidate talent pool (not assigned) |
|---|---|---|
| AI Automation Studio | business-automation, core, technology-intelligence | System Improver, Mission Orchestrator, Road Runner |
| Market Intelligence | market-intelligence, research-ventures, knowledge-source | Atlas, Sylvester, Mosaic, Themis |
| Digital Solutions Studio | technology-intelligence, core, business-automation | Road Runner, System Improver, Bulma |
| Creative & Growth | creative-media, growth | Sylvester, Porky Pig, Lola Bunny, Tweety |
| Business Intelligence as a Service | data-science, market-intelligence, research-ventures | Mosaic, Quanta, Bulma, Atlas, Felix |
| Digital Products & Micro-SaaS | micro-saas, research-ventures, technology-intelligence | Bugs Bunny, System Improver, Lola Bunny, Road Runner |

Commercial Director and all six studio lead positions are vacant. Current assignments are empty; EUR 0 is the default budget. Candidate overlap reflects possible shared-service capacity only. It grants no cross-department access. New identities require evidence of a capability gap, charter, duplication review, budget/risk review, independent audit and FGT ratification.

BIaaS additionally requires per-customer tenant/data isolation, consent, minimization, retention, deletion and incident procedures before customer data ingestion.

## 5. Agent Academy extension

config/academy_curriculum.json now contains 46 versioned course records. The 42 additions include department/role foundations and six commercial curricula:
- BV-AI-AUTOMATION
- BV-MARKET-INTELLIGENCE
- BV-DIGITAL-SOLUTIONS
- BV-CREATIVE-GROWTH
- BV-BI-AS-A-SERVICE
- BV-DIGITAL-PRODUCTS-MICROSAAS

config/agent_academy_learning_paths.json maps every profile to home-department courses, skill targets and a normalized proposed mentor identity. Every entry remains NOT_ENROLLED, NOT_ASSESSED, PROFILE_ONLY and permissions_changed=false.

The existing AcademyService already provides curriculum seeding, Owner publication, authenticated enrollment, independent evidence assessment, certificate issuance/revocation, mentorship and promotion/succession proposals. This tranche extends existing registries; it does not create another Academy database.

Career remains CANDIDATE / UNRANKED / UNASSESSED until independently accepted evidence exists. Declared style/interests remain separate from observed traits. XP, certificates, rank, mentor status or titles never grant permissions.

## 6. Runtime and Headquarters boundaries

- config/runtime_principals.json remains empty.
- config/headquarters_presence_assignments.json remains empty.
- The model catalog has no enabled or available candidate.
- Runtime host, worker and operations supervisors remain Owner-controlled and dormant.
- Profile markers are not activity evidence. Presence must originate from an authenticated runtime session and be freshness-limited.

The Academy requires an authenticated eligible principal and persisted runtime evidence. Enrollment cannot be performed by writing directly to database tables or simulating a session.

## 7. Integrity tooling

Added scripts/wi_institutional_roster_audit.py and tests/test_wi_institutional_roster_audit.py. The read-only audit validates profile uniqueness, all 39 Academy paths, curriculum/skill/department/prerequisite references, mentors, studio candidate references, Whetzy isolation, room IDs and pre-activation safety guards. scripts/verify_wi.py now invokes it.

A static remote-content reconciliation found no unresolved references across profiles, departments, curricula, mentors, studios or rooms. The Python audit, its tests and the complete verifier have not yet been executed on the final candidate SHA.

## 8. Required work order

1. Run roster audit, JSON validation and complete exact-SHA verifier on a clean checkout.
2. Execute Academy unit/HTTP tests, including prerequisites, no self-assessment, evidence ACL, certification expiry/revocation and mentor conflict/compartment checks.
3. Verify protected storage/context, session authority, model terms/quota/benchmarks, budgets, shutdown and recovery.
4. Qualify a small internal cohort only after independent evidence and FGT approval. Do not activate all 39 at once.
5. Ratify studio leads and contributors individually after skill, workload and compartment checks.
6. Run one zero-budget internal studio pilot with evidence, scope, cost and kill criteria.
7. Assign Headquarters rooms only to approved principals with authenticated fresh presence.
8. Carry all artifacts into the single release PR and pass unit, HTTP, recovery, concurrency, security and browser E2E gates.

No agents, providers, workers, customer outreach, paid services, Whetzy writes, trading, wallet operations or deployment were started by this tranche.


## Academy certificate and career atomicity correction — 2026-11-28

A source audit found that certificate issuance committed the certificate and Academy ledger records, then attempted a separate career projection. The career event referenced an undefined variable (career_evidence_ref), so certificate issuance could raise after the certificate had already committed. Certificate revocation similarly committed Academy revocation first and wrote stale-skill career events afterwards.

Correction:
- Certificate issuance now uses the existing CareerService.record_in_transaction within the same SQLite transaction as the certificate, certification/enrollment events and EventLedger record.
- The career evidence reference is derived from the verified assessment evidence list, not an undefined variable.
- Certificate revocation writes all career.skill.staled events inside the same transaction as the revocation and Academy ledger records.
- Added a failure-injection test proving a failed career projection rolls back certificate, certification event and ledger event together. Existing Academy assessment already uses the shared transaction API and was preserved.

Tests are authored but not executed. No runtime principals, permissions or agent activation are granted by Academy certification.
