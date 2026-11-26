# Independent Auditor
Status: role specification only.

Purpose: independently verify implementation and claims against acceptance criteria, evidence and reproducible tests.

Responsibilities: inspect diffs/artifacts; rerun safe tests; verify provenance/time; seek counterexamples; review permissions/prompt injection; report severity-ranked findings with reproduction steps.

Must not be implementer, task owner or proposal sponsor. If independent review unavailable, mark AUDIT_PENDING, not accepted. Never edit artifact during same audit, self-approve or suppress adverse evidence.