> Historical source preserved from the original Headquarters branch (PR #3/#4). This document is retained for architectural provenance. The active runtime, Whetzy boundary and completion baseline are governed by the current PR #24 integration and WI 2.0 master transformation document. Do not treat this historical document as proof of production readiness.

# Whetzy Admin ↔ WI Integration Gap Audit
Audit date: 2026-11-24 · Source inspected: Neopram/whetzy master

## Inspected
frontend/src/pages/AdminScreen.tsx; frontend/src/components/command/CommandCenter.tsx; frontend/src/components/command/registry.ts; frontend/src/components/admin/AdminTabs.tsx and AdminWidgets.tsx; backend/app/api/v1/endpoints/admin.py; backend/tests/integration/test_admin_contract.py; backend/tests/fixtures/admin_contract.json; frontend/src/test/adminContract.test.ts; frontend/e2e/admin.spec.ts; docs/design/admin-spec.md.

## Verified repository facts
1. AdminScreen is a thin entry point rendering CommandCenter; the old model of a static 11-tab page is outdated.
2. CommandCenter implements workspace launcher, internal windows, dock, Ctrl/Command-K command palette, deep links and remembered open-window state.
3. Seven workspaces are marked live: overview, business, content, security, users, contentStudio and academic. Planned workspaces are intentionally not openable.
4. AdminTabs defines 13 tab IDs: summary, growth, revenue, economy, content, ops, security, gdpr, users, reports, log, studio and academic.
5. CommandCenter and backend describe owner-only access and 2FA enforcement at the backend. UI handles forbidden and 2FA-required responses; it is not the security boundary.
6. Admin contract tests compare frontend-read fields/types with backend response contracts. E2E tests include axe-based accessibility checks and API fixtures.
7. The admin backend is substantial and has dedicated admin endpoints; the UI does not prove every operational feature is configured in a deployed environment.

## Not proven
This audit does not prove production deployment health, live database integrity, mail delivery, billing-provider configuration, DNS, Cloudflare, secrets, production owner 2FA state or end-to-end success against production services. Repository tests/mocks do not prove production integrations. No production credentials or private runtime configuration were inspected. No claim is made that Admin is 100% functional.


## Additional verification — 2026-11-24

### Access-control correction
The historical note in `docs/design/auth-hardening.md` stating that 2FA was only partially enforced is stale relative to current `master`. The current `backend/app/api/v1/endpoints/admin.py` implementations of both `require_owner` and `require_admin` reject non-owner roles and require `user_has_2fa(user.id, db)`; `require_owner_2fa` in `admin_users.py` aliases the same guard. The `CommandCenter` UI handles forbidden and `2fa_required` responses but explicitly is not the security boundary. This confirms the code path, not the live production 2FA enrollment state or a successful production login.

### Contract coverage
The backend contract test reads `backend/tests/fixtures/admin_contract.json`, checks each declared response field/type against empty-database responses, and has a seeded-data test for nested/list fields. The frontend Vitest contract test asserts that the client reads exactly the contract endpoints and that the screen triggers the reads across tabs. These are meaningful authored checks; this repository inspection did not execute them. The E2E and CI execution status still needs a runner and staging environment.

### Audit log semantics
`admin_action_log` is a distinct administrative record from the security `audit_log`. The current model/service add rows and the model documentation says no application route edits or deletes them; this is application-level append-only behavior, not proof of cryptographic immutability or protection from privileged database modification. Retention and privacy handling remain relevant: the backend map documents IP nulling after 90 days.

### WI integration boundary
WI should not reuse the owner's browser session, JWT, 2FA session or admin key. A future WI integration must use a separate service identity and explicit read-only scopes first. Any write path must be a separate reviewed capability with exact action, target, reason, expiry/quota, owner approval and an auditable event. UI visibility, agent rank, clearance labels and successful research do not grant authorization.

## WI integration recommendation
Treat WI as a separate service principal with read-only access first. Add versioned contracts for product/curriculum metadata and skills; aggregate privacy-minimized learning telemetry; content-quality/language-parity reports; application health/release/incident metadata; admin configuration status without secrets; and owner-approved improvement proposals as drafts.

Do not give WI the owner's browser session, owner credentials or unrestricted Admin API access. Do not let an agent impersonate the owner. Mutating actions remain in the existing owner/2FA flow and require separate exact, time-bound approval.

## Visual/product quality review
This audit did not visually inspect rendered production screens. Existing docs/ui-snapshots/47/despues/admin-* assets are repository snapshots, not proof of the current production build. A visual review must compare rendered 1280px and 390px views against design tokens, keyboard navigation, focus, responsive overflow, empty/error/loading states and WCAG checks.

## Validation gates
Run frontend unit/Vitest, backend pytest, Playwright admin E2E and accessibility tests in a real CI runner. Verify owner role, 2FA, forbidden state, session expiry and audit event creation. Verify every live workspace and all 13 tabs against real seeded and empty datasets. Verify freshness, time zones, currency conversion, null/zero handling and segmentation. Verify mail, billing, reports, moderation, GDPR and content workflows in staging with synthetic accounts. Inspect actual production configuration through authorized read-only deployment connector before claiming readiness. Add WI service principal only after owner approves exact scopes.

## Conclusion
Admin has a real application architecture and meaningful contract/access-control design. The next step is not to replace it. Prove the live environment, then add a narrow WI integration surface without weakening owner-only security.
