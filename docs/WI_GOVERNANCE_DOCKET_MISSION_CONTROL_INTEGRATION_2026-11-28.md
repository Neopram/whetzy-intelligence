# WI Institutional Governance — Mission Control docket integration — 2026-11-28

**Status:** implementation integrated; tests authored, not executed.  
**Authority:** FGT / Owner.  
**Scope:** canonical InstitutionalGovernanceEngine, RuntimeHost, Mission Control read APIs, Headquarters UI and acceptance controls G2-10, GOV-04, GOV-06 and G11-04.

## 1. Gap closed

The institutional governance engine already stored canonical bodies, seats, dockets, attendance, motions, amendments, recusals, votes, quorum outcomes, Owner ratification and the append-only decision journal. RuntimeHost already provisioned the engine. Mission Control exposed only the body/seat inventory and individual decision-journal retrieval, so FGT lacked an authenticated docket register/detail projection in the main executive workspace.

The new slice exposes that existing canonical data. It does not create another governance database, duplicate council registry or simulated attendance source.

## 2. Read-only projection methods

Added to src/wi/institutional_governance.py:

- list_dockets(owner_token, limit=100) — FGT-authenticated, bounded (1–500) docket list with body, state, author, timestamps, recorded attendance/motion/vote/recusal counts and resolution status.
- get_docket(owner_token, docket_id) — FGT-authenticated detail projection of the canonical docket, policy, evidence references, actual attendance records, motions, amendments, votes, recusals, resolution digest/tally and decision-journal count.

Both methods are read-only and fail closed for an invalid Owner session. Invalid limits and missing docket IDs are rejected. The projection explicitly identifies decision_authority=FGT_RESERVED and votes_execute_actions=false.

## 3. Mission Control API

Added:
- GET /api/owner/governance/dockets?limit=100
- GET /api/owner/governance/dockets/{docket_id}

Only an authenticated Owner principal with actor_id=FGT can use these endpoints. Agent sessions and non-FGT Owner sessions are denied. A missing docket returns 404; malformed limit or docket identity returns 400; absent engine returns 503.

No governance mutation, appointment, meeting, vote, ratification or external action is exposed by these read routes. The existing governed engine methods remain the canonical state transition API for future explicitly authorized actions.

## 4. Headquarters UI

The Executive workspace now contains:
- a docket register with status, impact, council/body, recorded attendance, motions, votes and resolution;
- a docket detail panel for persisted attendance, motions, votes, amendments, recusals, canonical resolution and journal count;
- explicit read-only wording: no activity is fabricated, and the interface does not create attendance, vote, approve or grant permission.

All dynamic fields are escaped before rendering. The page loads the docket inventory only after an FGT Owner session is established.

## 5. Frontend asset delivery correction

A static-serving gap was found: ui/index.html referenced /office-3d.js and /wealth-capital.js, but the Mission Control ASSETS allowlist did not include either file. Both were added with JavaScript content types. The allowlist now covers every JavaScript entrypoint referenced by ui/index.html:
- /app.js
- /office-3d.js
- /wealth-capital.js

The unified verifier now syntax-checks all three entrypoints. A Mission Control HTTP regression verifies each is served with a JavaScript content type and non-empty body.

## 6. Regression coverage added (not executed)

- tests/test_institutional_governance.py covers Owner-only docket list/detail, limit validation, persisted attendance, votes and Owner ratification.
- tests/test_mission_control.py covers FGT-only docket list/detail, an actual persisted docket fixture, denial for a non-FGT Owner and denial for an Agent session.
- tests/test_mission_control.py also checks static delivery for all three shipped frontend JavaScript entrypoints.
- tests/test_master_continuation_acceptance.py now asserts the actual canonical phase registry (G0–G9 plus W3/W4/W8/W9/W10 and G11), instead of the obsolete exactly-ten-phase assumption.

No tests were run in this integration tranche. The final full suite remains scheduled for the Owner's clean local verification pass.

## 7. Remaining acceptance boundary

This closes an integration visibility gap, not the whole governance roadmap. Still required:
- execute Python/HTTP tests on the exact final local SHA;
- browser E2E and accessibility review of the Executive workspace;
- independent review of session-to-seat and mandate binding across every decision class;
- verify docket close, appeal, recusal, concurrent vote, quorum and ratification flows through the actual HTTP/UI path;
- ensure resolution-to-implementation task linking remains owner-approved and non-authorizing.

No agent, council seat, meeting, attendance, vote, runtime, worker, model provider, external notification or production action was activated by this work.
