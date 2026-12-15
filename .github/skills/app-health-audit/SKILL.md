---
name: app-health-audit
description: 'Audit Fantasy Football PI end-to-end application health using safe browser, API, fixture, and failure-state checks. Use when: investigating brittle workflows, performing a whole-app health sweep, validating admin, home, advisor, draft or simulation wiring, or assessing operational quality gates.'
argument-hint: 'Optional: workflow (admin | home | advisor | draft | simulation | playoffs | full)'
---

# Application Health Audit

## Purpose

Assess observable user workflows and their real boundaries, not just route availability or
unit-test counts. This skill guides an audit; it is not an executable test, a CI gate, or proof
that a workflow is healthy. Preserve existing work and do not fix issues unless requested.

## Safety and Baseline

1. Establish the repository, branch, revision, dirty worktree, running service ownership,
   target environment, authorized account roles, selected league, season, and available data.
   Record what was actually checked. Never assume a local checkout equals deployed production.
2. Use disposable fixtures and isolated databases for mutation or end-to-end workflow tests.
   Verify the target is disposable before writing. Do not reset, migrate, seed, delete, or
   overwrite existing user data to make a test pass. Stop and ask if isolation is uncertain.
3. Before browser navigation, inspect components and endpoints for automatic writes and external
   calls. Viewing a route is not necessarily read-only. Block unintended POST/PUT/PATCH/DELETE
   requests during exploratory browsing; use narrow, inspected exceptions for safe local reads
   implemented as POST. Report attempted writes separately from genuine server responses.
4. Do not send user data to external AI/services during an audit without explicit authorization.
   Stub the external provider boundary for automated tests; report live-provider status separately.
   Never include credentials, cookies, tokens, private data, or sensitive query bodies in evidence.
5. Preserve open user tabs and drafts. Use a temporary browser page, close only that page, and
   restore only audit-owned client state if it still has the audit-set value. Never stop or restart
   another user's service. Inspect cleanup targets before removing only resources created by the audit.

## Workflow

1. **Inventory.** List relevant user-visible routes and actions, API requests, client/server state,
   roles, and required data. Prioritize user journeys and known failure points; route loads alone
   are not journey coverage.
2. **Choose tiers.** Use focused unit tests for business rules, integration tests for real
   component/API/model contracts, and browser tests through the actual frontend and ingress.
   Mock third-party services and deliberately injected failure boundaries, not the internal
   connection whose behavior is being verified. Reuse existing runners before adding dependencies.
3. **Observe real outcomes.** Check visible success, loading, empty, error, and recovery states;
   verify relevant API status and response shape, state persistence and cross-screen propagation.
   Check important controls by role and accessible name. Record console errors and uncaught
   exceptions without logging request secrets. Probe invalid inputs and unavailable dependencies.
4. **Exercise key journeys with safe fixtures.**
   - Home: standings, news, recommendations and their loading/empty/failure distinctions;
     current-season eligibility and data freshness.
   - Global advisor and Draft Day advisor: identify their separate implementations. Check
     configured/offline states, unavailable input behavior, transparent provenance, and controlled
     provider failure. Never equate a generic response with an accurate recommendation.
   - Draft Board: nominations, budget/roster constraints, pause/resume, sale, finalization,
     reconnect and cross-client updates. Run sale/finalize only against disposable fixtures.
     Verify WebSocket upgrades through the real ingress and truthful connection/fallback status.
   - Monte Carlo: empty prerequisites and a successful populated run using a fixed seed; assert
     finite outputs, probability bounds, unique players, budget/roster/position constraints,
     correct owner perspective and target-season eligibility. Check reproducibility. Structural
     validity does not establish predictive calibration or real-world accuracy.
   - Playoffs/history: navigation must not mutate persisted brackets; test empty historical seasons
     and an explicit, isolated generation workflow without replacing protected user data.
   - Admin budgets: distinguish draft dollars, waiver/FAAB and ledger statements. With disposable
     owners and balances, verify save and reload, ledger effects, role and league isolation, and
     propagation. Inject read and write failures: no fabricated balances should be saveable, and
     partial updates must be prevented or made explicit and recoverable.
   - Trade governance: submit and review populated trades; verify approval transfers and rejection
     leaves assets unchanged, history and league authorization. Check configured approval, voting,
     veto, review-period and limit settings against actual enforcement, not merely persistence.
     Simulate notification failure and distinguish committed decisions from delivery.
   - User administration: test create, edit and removal with two disposable leagues, owner,
     commissioner and superuser identities; verify unauthorized mutations leave targets unchanged.
     Test invitation delivery, failed delivery and unconfigured mail separately with a stubbed
     provider. Ensure responses, logs and evidence do not disclose temporary credentials.
   - Other routes: cover owner, commissioner and superuser boundaries, core mutations in isolated
     fixtures, and persistence or cross-page outcomes for the requested scope.
5. **Responsive and accessibility.** At minimum check desktop and 390px mobile where applicable;
   inspect actual control/chart bounding boxes, reachability and intentional scroll containers,
   not only document overflow. Check keyboard navigation, names/labels and both themes; state
   precisely which checks were performed rather than claiming a complete accessibility audit.
6. **Triage.** Differentiate product bugs, configuration prerequisites, sparse-data limitations,
   intentional mock/demo output, and unverified risks. Confirm source/root-cause evidence where
   practical and avoid extrapolating isolated fixture behavior to production.
7. **Record and act.** For each finding include severity, reproducible steps, expected vs actual,
   concise sanitized evidence, baseline, source/test references and a regression target.
   Check existing GitHub issues before proposing focused follow-ups. If requested, create or update
   issues with acceptance criteria and link the existing parent; do not claim changes are merged
   or deployed without evidence.

## Outcome Contract

Report each important workflow as:

| Verdict | Meaning |
| --- | --- |
| PASS | Assertions ran against the stated environment and fixture conditions and passed. |
| FAIL | A reproducible product or test-gate failure was observed; include evidence. |
| BLOCKED | A required dependency, permission, safe fixture, or configuration is unavailable. |
| NOT_RUN | The check was not executed, including unsafe/unapproved mutations or external calls. |

Use **PARTIAL** for an overall audit with missing required coverage; list the BLOCKED/NOT_RUN
scenarios explicitly. Setup failures and unexpectedly skipped required checks are not PASS.
Do not treat empty-state routes, mocked-only results, HTTP 200 alone, or a skill's existence as
an end-to-end quality gate.

For lasting prevention, add small regression tests at the appropriate boundary and integrate
deterministic browser/integration checks into the applicable CI gate. Capture sanitized failure
artifacts and command results. Keep full-suite, CI, merge, deployment, and live-provider evidence
separate from local focused checks.

## Related Guidance

- [Testing](../testing/SKILL.md) for existing test and fixture patterns.
- [UI/UX](../ui-ux/SKILL.md) for responsive, theme and accessibility conventions.
- [ML Ops](../ml-ops/SKILL.md) for simulation quality and model evaluation gates.
- [Git Workflow](../git-workflow/SKILL.md) for issue and PR tracking.
