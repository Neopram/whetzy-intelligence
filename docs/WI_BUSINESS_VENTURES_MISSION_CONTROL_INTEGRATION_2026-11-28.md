# WI Business Ventures & Revenue — Mission Control integration — 2026-11-28

**Status:** read-only division projection integrated; no staffing or commercial activation.  
**Authority:** FGT / Owner.  
**Scope:** WI Institutional Operations, WI Business Ventures & Revenue and independently compartmentalized portfolio businesses.

## 1. Purpose

Expose the formal Business Ventures & Revenue division and its six studios in the existing Business Studio area of Mission Control. Reuse the canonical institutional division registry, staffing blueprint, agent roster and Academy learning paths. Do not create a second department, CRM, product catalogue, customer registry or P&L.

## 2. Source of truth

The read model loads:
- config/institutional_divisions.json
- config/venture_studio_staffing.json
- config/agents.json
- config/agent_academy_learning_paths.json

It joins candidate IDs to their canonical profile and learning-path status. It does not update any of these registries.

## 3. Mission Control endpoint

GET /api/owner/business-ventures/division

The endpoint is FGT-only. It returns:
- the WI Business Ventures & Revenue division and mandate;
- Commercial Director status;
- all six studio definitions and their leads/vacancy state;
- non-binding candidate profile references with home department and Academy enrollment/qualification states;
- current assignment count and default EUR 0 budget;
- portfolio businesses and accounting/data-separation boundaries;
- explicit flags that customer contact, spending and Whetzy production writes are disabled;
- an honest revenue evidence status, not a fabricated amount.

If a registry cannot be parsed or the division is absent, it fails closed with 503. Non-FGT Owner and Agent sessions receive 403.

## 4. Headquarters / Business Studio view

The existing W6 Venture & Product Operations screen now also includes a read-only division card:
- division mandate and Owner authority;
- Commercial Director vacancy;
- six studio missions, lead vacancies and candidate pools;
- candidate qualification/enrollment state;
- active assignment count, default budget and portfolio separation.

The panel loads after explicit FGT authentication or when FGT refreshes the division. It does not make appointments or assign work.

## 5. Boundaries

- Candidate pool membership is not staffing.
- An Academy curriculum path is not a certificate or proof of competence.
- A staffing record does not create an AgentPrincipal or permission.
- Cross-department service requires qualification, compartment compatibility, workload capacity, a scoped mandate and explicit Owner ratification.
- The division does not create a legal entity.
- Whetzy remains an independent business/security compartment, with WI read-only evidence stewardship as the initial boundary.
- A forecast, quote, order, invoice or payout record is not verified collected revenue. The division projection does not report P&L or claim customers.

## 6. Regression coverage (authored, not executed)

tests/test_mission_control.py verifies:
- FGT can read the six-studio registry;
- the read model reports zero assignments and EUR 0 default budget;
- all studio leads remain vacant in the current configuration;
- customer contact and spending remain disabled;
- no verified-revenue amount is invented;
- non-FGT Owner and Agent sessions are denied.

The exact-SHA HTTP suite and browser E2E remain deferred to the final clean local verification pass.



## Commercial studio mission catalog — 2026-11-28

A separate config/venture_studio_mission_templates.json and JSON Schema define exactly one draft mission template for each of the six studios. Each template has a problem/customer hypothesis, scope, deliverables, evidence requirements, acceptance criteria and success metrics. All six are DRAFT_PROPOSAL with EUR 0 and no customer contact, external publication, paid spend, contracts, production deployment or Whetzy data/write access.

Mission Control's FGT-only Business Ventures projection now returns the templates and the Headquarters panel renders them as draft internal work. This does not activate workers, staff candidates or authorize delivery. Customer data remains public/synthetic only until the independent privacy/tenant-isolation gate is accepted.
