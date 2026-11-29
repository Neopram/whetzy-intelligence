# WI Remaining Architecture, ADR and Specialized Documentation Audit — Batch 10

**Date:** 2026-11-26  
**Code baseline:** PR #14 implementation branch at `04554478208b1ef76ea1ebb338fae092082c4ae6`  
**Method:** read-only comparison of the final 21 documentation files and selected implementation call sites.

## 1. DOC-23 — Continuous Coordination document says "not attached", but current code is attached

**Document:** `docs/CONTINUOUS_INTELLIGENCE_COORDINATION.md` says the service is not attached to Mission Control, an agent worker or external transport, and says Headquarters remains read-only.

**Current code:**
- `MissionControlHandler` creates `CoordinationFabric` and an `OwnerCoordinationBridge`.
- GET routes expose coordination summary, authenticated Owner inbox and thread.
- POST routes include Owner-authenticated internal message send, acknowledgement and explicit processing of one queued message through the bridge.
- `OwnerCoordinationBridge.process_one` requires a verified Owner session, checks that the target has an explicitly enabled runtime principal, generates a reply under that agent's own session and uses a deterministic reply ID for idempotency.
- No polling loop starts; processing is an explicit Owner action.

**Reality:** the coordination fabric is integrated into the local Mission Control API, but the newer document describes an earlier pre-integration state. The API does not provide automatic 24/7 agent-to-agent execution or an external transport.

**Closure:** update the document to state current local authenticated routes and Owner-invoked bridge behavior; preserve the no-autonomous-polling/no-external-transport limitation. Add route-level tests for role, compartment, origin, replay, disabled principal and duplicate processing.

## 2. DOC-24 — Duplicate Whetzy stewardship documents differ by one sentence

Two case-variant paths exist:
- `docs/WI_WHETZY_PRODUCT_STEWARDSHIP.md`
- `docs/WI_WHetzy_PRODUCT_STEWARDSHIP.md`

They are almost identical, but line 23 differs:
- canonical uppercase version says “rollback and post-release evaluation”;
- mixed-case version says “rollback and postmortem”.

**Reality:** both files can be indexed and read as separate documents; the difference is small but creates ambiguity over which wording is authoritative.

**Closure:** designate `WI_WHETZY_PRODUCT_STEWARDSHIP.md` as canonical; retain the mixed-case file as a historical alias with a supersedes notice, or remove it only through a separately approved documentation cleanup after all references are updated. Do not silently drop either requirement.

## 3. DOC-25 — ADR-0004 constitutional role remains proposed while other documents describe it as standing

- `docs/adr/0004-wi-director-constitutional-role.md` says the permanent-adviser/contestable-director rule is **Proposed constitutional rule for owner ratification**.
- `LEADERSHIP_COMPETITION.md` describes WI as a permanent member of both councils.
- `MENTORSHIP_CROSS_DOMAIN_AND_AVATAR_POLICY.md` describes the successor/Founding Steward continuity role.
- `WI_INDEPENDENT_BUSINESS_UNIT.md` describes WI as the cross-division intelligence operator but says the Whetzy Director role remains proposed/unassigned.
- `config/chamber_governance.json` includes reserved-seat labels such as `WI_Director`, `Whetzy_Delegate` and `Financial_Delegate`.
- Legacy `CouncilGovernance` automatically inserts a WI permanent adviser into two legacy councils, but that class is not wired into the current RuntimeHost.
- The current `InstitutionalGovernanceEngine` stores each body's `reserved_seats` policy metadata but does not automatically appoint those seats. Seat appointment is an FGT action and `_seat` checks the active seat record.

**Reality:** the constitutional role's formal ratification status is not consistent across the documents. The current engine does not silently auto-appoint WI; the reserved-seat list is not proof of an active seat. The legacy engine's auto-seat behavior is not the current runtime contract.

**Closure:** FGT must explicitly ratify or reject ADR-0004. If ratified, define whether WI has a permanent non-voting adviser seat, a contestable Director seat, or both; define successor continuity; update chamber policy and tests. Ensure the current engine enforces reserved-seat eligibility and cannot appoint an unauthorized principal to a reserved seat. Until then label the constitutional role PROPOSED, not an already active right.

## 4. DOC-26 — Institutional Asset Registry usage sketch uses raw actor ID

`docs/INSTITUTIONAL_ASSET_REGISTRY.md` says only the configured Owner can register/transition assets, but its usage sketch uses `actor_id="owner"`. The underlying `AssetRegistry` is a low-level persistence primitive: it compares caller-supplied actor ID to configured Owner ID; it does not itself verify a cryptographic Owner session. The current Mission Control handler does not expose a direct public asset-registry route. Higher-level services such as `AssetDevelopmentEngine` and `ProductLifecycleService` require authenticated Owner sessions.

**Reality:** raw actor-ID use is acceptable only inside trusted internal/test code. It must not be copied as an authenticated API pattern.

**Closure:** label direct `AssetRegistry.register/transition` as internal-only. Update the example to show the authenticated Owner façade or a clear internal-only wrapper. Any future route must derive actor identity from FGT OwnerSessionAuthority, not request payload.

## 5. DOC-27 — Roadmap.md is an older 18-workstream roadmap, not the current 12-wave master

`docs/ROADMAP.md` uses numbered workstreams 01–18, not W0–W11. It remains useful for product/technical scope, but it contains duplicated numbering (13, 13A, 13C, 13B) and a literal escaped newline embedded in the row for 13B. It should not be used as the current wave status source.

**Closure:** preserve as a historical broad-scope roadmap; correct the malformed Markdown only if the historical document is being refreshed; add a clear header linking to the Owner-approved 12-wave master once that candidate is ratified. Build an 18-workstream → CAP/W0–W11 crosswalk.

## 6. Other specialized documents reviewed

### Coordination, JARVIS and external communities
- `JARVIS_EXECUTIVE_RUNTIME.md` accurately states local loopback surface, Owner session/bootstrap behavior, FGT identity, session expiry/revocation and that the shared bootstrap bearer is not MFA or production identity.
- `EXTERNAL_AI_COMMUNITIES_AND_SOCIAL_OPERATIONS.md` is a staged design; no community account or external participation is inferred.
- `CONTINUOUS_INTELLIGENCE_COORDINATION.md` needs the update in DOC-23.

### Knowledge Academy and live research
- `KNOWLEDGE_ACADEMY_AND_LIVE_RESEARCH.md` describes `pdf_ingestion.py` as an HTTPS-only, exact-host, public-IP-pinned PDF retrieval primitive with size/time/signature checks and optional offline Docling parsing.
- It correctly states that this is not yet a complete semantic index/retrieval/certification system and that live connectors remain disabled pending rights, rate limits, security and Owner setup.
- The candidate parser/retrieval tools are replaceable adapters, not mandatory dependencies.

### Asset, token and memory plans
- `INSTITUTIONAL_ASSET_REGISTRY.md` correctly describes proposed/approved/connected lifecycle metadata, not real connectivity; update its raw actor-ID example.
- `W3_MEMORY_AND_EVOLUTION_PLAN.md` correctly says profile/memory foundations exist while dedicated memory lifecycle, reflection, evaluation and workspace remain incomplete; tests are NOT EXECUTED.
- `W9_TOKEN_READINESS_PLAN.md` describes readiness packages and preserves disabled compilation, signing, deployment, wallets and fundraising; no launch is accepted.
- `WALLET_CUSTODY_AND_CRYPTO_REWARDS.md` correctly keeps keys and signing outside WI and treats rewards as non-cash until received/reconciled.
- `TEN_LEAP_STATUS.md` is a conservative older ten-leap status, not the 12-wave acceptance registry.

### ADRs
- ADR-0001 local-first/zero-cost-first: Accepted initial constraint.
- ADR-0002 division isolation and Owner authority: Accepted.
- ADR-0003 append-only historical memory ledger: Accepted for Phase 01 prototype; explicitly not sufficient against privileged DB rewrite.
- ADR-0004 WI Director role: Proposed, requires FGT ratification (see DOC-25).
- ADR-0005 non-clinical/evidence-based operational profiles: Accepted for design.
- ADR-0006 recreation/zero-cost boundaries: Accepted for design.
- ADR-0007 event-backed Headquarters: Accepted for incremental implementation; current 2D office is not a full 3D/live-agent simulation.
- ADR-0008 institutional intelligence services: Accepted for incremental implementation; primitives, not complete autonomous runtime/research scanner/production decision support.

## 7. Required correction backlog

| ID | Priority | Work |
|---|---|---|
| DOC-23 | HIGH | Refresh coordination document from current Mission Control routes and explicit Owner bridge |
| DOC-24 | MEDIUM | Canonicalize case-variant Whetzy stewardship docs with supersedes metadata |
| DOC-25 | HIGH | Obtain FGT decision on ADR-0004 and enforce reserved-seat semantics consistently |
| DOC-26 | MEDIUM | Replace raw actor-ID asset registry example with authenticated façade/internal-only label |
| DOC-27 | MEDIUM | Mark ROADMAP.md historical; crosswalk 18 workstreams to 12 waves/CAPs and repair malformed Markdown |

## 8. Status

- Remaining 21 document paths fetched and inspected.
- ADR status conflicts and document/code mismatches recorded.
- No source/config/docs in the implementation branch changed by this audit.
- No tests executed.
- No Whetzy repository, external community, provider, wallet or production environment accessed.
