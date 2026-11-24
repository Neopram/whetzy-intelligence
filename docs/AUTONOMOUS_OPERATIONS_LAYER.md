# WI Autonomous Operations Layer

## Scope
This layer supplies governed operating primitives for cross-department mission planning, Venture Foundry stage gates, and evidence-first research intake. It does not start workers, fetch the web, spend money, publish externally, change Whetzy, or grant permissions.

## Department coverage
The live department inventory is loaded from `config/departments.json`; this is the source of truth, not a hard-coded count. Every plan task must reference an existing department. New divisions require the existing governance process and Owner ratification.

## Mission plans
Plans are bounded DAGs of department-owned tasks. IDs are validated, cycles and unknown dependencies are rejected, dependencies begin BLOCKED, and plan creation is Owner-only. A plan is a proposal; it does not itself create executable runtime tasks or approve a mission.

Templates cover:
- Whetzy lesson expansion: learner evidence → source research → learning design → independent audit → Owner release decision.
- Whetzy interface/technology evolution: UX audit → technology scan → isolated prototype → independent review → Owner decision.
- Venture discovery: buyer problems → unit economics → no-spend validation → independent challenge → Owner decision.

Whetzy integration remains read-only and isolated. Prototypes must stay outside Whetzy production and mainline until separately authorized.

## Venture Foundry
Opportunities start in DISCOVERY. Stage transitions require explicit Owner action and evidence references, advance one gate at a time, and are recorded in the hash-chained ledger. Stages: DISCOVERY, PROBLEM_VALIDATION, SOLUTION_VALIDATION, MVP, PILOT, COMMERCIAL, SCALE; REJECTED and PARKED are terminal. These records are not proof of revenue or customer demand by themselves.

## External research and viewpoint comparison
Research sources are registered with HTTPS URL, publisher, publication metadata, SHA-256 content hash, publisher-group identity, and structured perspective/methodology descriptors. Perspective fields may include political/editorial lens when evidenced, but are descriptive and never used as a truth score. Do not assign outlets to ideological camps by assumption.

Claims begin UNVERIFIED. Evidence records store excerpt hashes and locators, not raw scraped page bodies. A different reviewer must accept each evidence item. Two independent publisher groups supporting a claim are a minimum CORROBORATED threshold; independent groups are not necessarily independent ownership, reporting or data origin. Contradictory support/refutation becomes CONTESTED. Mixed/insufficient evidence remains unresolved. No majority vote or political-label vote determines truth.

Only CORROBORATED claims can be considered for institutional knowledge promotion, and promotion requires Owner approval plus a separate reviewer identity. The reviewer identity is recorded; the system does not authenticate that identity in this primitive. A trusted authenticated host must enforce reviewer identity before calling it.

## Web connectivity boundary
The repository now includes `src/wi/web_research_fetcher.py`, a bounded HTTPS fetch primitive with exact-host allowlisting, public-IP DNS validation and IP pinning, TLS hostname verification, redirect revalidation, path scopes, response size/time limits, and HTML/plain-text/PDF content-type restrictions. The allowlist is empty by default and the fetcher is not attached to Mission Control or a worker. Each domain requires explicit terms, robots and license review. `config/source_evaluation_schema.json` defines descriptive political/editorial orientation, ownership/funding and methodology axes. Political leaning is not a truth score; claims are assessed individually using provenance and independent evidence. A future production connector still needs a reviewed robots implementation, license/retention workflow, safe HTML/PDF parsing, malware scanning, robust DNS/network tests and prompt-injection isolation. Retrieved content is untrusted data and must never become system instructions. Avoid fetching arbitrary user-supplied URLs from the Mission Control process.

## Activation gates
A trusted host must supply identity bootstrap, reviewer authentication, secure storage, provider policy, supervised worker processes, observability, backup and retention controls. Until then the UI exposes read-only status and all external writes remain disabled.
