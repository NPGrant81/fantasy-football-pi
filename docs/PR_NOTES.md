Pull request test branch: feature/tests-ci

> Historical snapshot: This file records point-in-time PR and issue close-out notes.
> For current state, use GitHub PR/issue threads and `docs/ISSUE_STATUS.md` as canonical sources.

## PR #557 Historical Reconciliation and Working-Copy Reconstruction

### Slice 7 approved reconstruction

- Operator approved 472 existing native-corroborated canonical representatives,
  explicit preservation/exclusion of nine mixed-native season links, 96
  non-login archival accounts and separate observation storage.
- Added canonical/bootstrap 0031 and
  [ADR-002](architecture/ADR-002-historical-auction-observations.md). Kept
  slice-6 adoption pinned to its original complete 0030 contract.
- New approved-plan command validates the complete baseline, target/source
  hashes, exact bids, provenance, original rows and full bootstrap parity.
  It rejects changed/conflicting replays instead of guessing or overwriting.
- Fresh working clone `ffpi_528_slice7_20261102t042139z` contains all 1,198
  observations totaling exactly $16,785. A second application inserted
  nothing, changed no bindings/accounts and preserved every sequence state.
- All original data remains except approved player MFL fields on this new clone.
  Both originals, both preserved copies and the adopted slice-6 baseline remain
  unchanged. Live roster, draft, financial and transaction tables are unchanged.
- Historical readers are authenticated and league-scoped; the history UI exposes
  archival franchise labels, observation grain and exact bid text. Live player
  availability, waivers, trade lookup and active-roster season isolation are tested.
- Real-data validation exposed team aliases and the native-only supplement's
  distinct attribute shape. Both are now retained without arbitrary single-label
  selection; alias sets remain explicit and the supplement keeps its approved
  label. Source approvals were not rewritten.
- No live API requests, production promotion, player merges or duplicate
  relationship rewrites. Roster-based analytics and out-of-scope historical
  periods are not certified as reconstructed.
- Validation: 1,175 backend tests passed (63 environment-gated skips);
  183 PostgreSQL migration/adoption/import checks passed. Both light/dark
  historical UI tests, frontend build/typecheck, targeted ESLint, theme
  guardrails, new-module flake8/Black, migration layout and repository hygiene
  passed. The hardened command also replayed the actual 1,198-row plan with
  zero application writes and unchanged sequence states.
- Copilot Feedback: fresh review will be requested on the slice-7 commit.
  Previously resolved threads remain resolved; no latest-head review result
  is assumed. Status is tracked on PR #557 and issue #528.

### Slice 6 schema/runtime parity

- Added canonical `0030_historical_ingestion`, governed bootstrap extension
  and [ADR-001](architecture/ADR-001-historical-ingestion-adoption.md); the unavailable
  observed `0029` script was neither invented nor blindly stamped.
- Guarded adoption on a newly restored disposable clone converged to the full
  bootstrap schema while preserving 58 application tables, 107,542 rows and
  58 sequence states. Every original column remains; the version row changes
  only after transactional verification.
- Source-event uniqueness preserves distinct observations. MFL/Sleeper
  identities are provider-first with explicit conflict rejection; automatic
  merging of provider-bound duplicate groups is blocked.
- Waiver budget/FAAB queries are season-scoped. Historical flags and legacy
  names exclude stubs from active lists, login, refresh, bearer/cookie tokens
  and draft websocket authentication.
- Validation: 1,108 backend tests passed, 55 environment-gated skips;
  142 PostgreSQL migration/adoption tests passed. New-module lint, Black,
  migration-layout, whitespace and repository hygiene checks passed.
- Both original preservation-copy manifests are unchanged. No historical
  imports, live API requests, preserved-copy mutations or production changes.
  Target mappings and reviewed-plan application remain slice 7 gates.
- Copilot Feedback: four new slice 5 findings fixed in `42137d2`:
  reviewed-event identity reuse, unsupported supplement teams, normalized owner
  mappings and nullable raw cells. All 1,198 retained event approvals replayed
  unchanged offline after the fixes; imports remain blocked. Fresh review is
  requested with this slice; hosted status and remaining findings are tracked
  on PR #557, not assumed complete.

- Scope: copied-database/retained-CSV reconciliation, unapproved identity-review
  worksheets, selected native MFL source evidence and a remediation gate in
  the MFL migration runbook.
- Validation: 206 focused backend tests passed, including existing auction
  extraction regressions; Black, flake8 and whitespace
  checks passed. The real PostgreSQL reconciliation completed with the expected
  blocked exit code. Both working copies still match their original verified
  table schemas, counts and complete row hashes.
- Initial copied-database evidence: 147 CSV drafts absent from staging (144 in 2025, three in 2023);
  zero unexpected staging rows when position/team attributes are included.
  All 96 season-owner keys initially lacked target mappings; 473 referenced player IDs required
  review (363 ambiguous, 108 unmapped, two single-candidate review items).
  There are 147 incomplete draft-attribute items and 180 identity-provenance
  blockers. Later source-identity approvals below do not approve target mappings.
- Observed revision `0029_harden_historical_ingestion_models` is absent from the
  checked migration graph. Source-event uniqueness, multi-season waiver
  uniqueness, Sleeper IDs and historical-stub columns require reviewed adoption.
- Native source recovery: exactly one public 2024 auction request confirmed
  140 records matching the retained API CSV, compared with 139 legacy records.
  A separate single public 2025 auction request recovered 144 records. No
  credentials, retries or redirect following were needed for either burst.
  Selected retained/fresh exports cover 1,198 native auction events in 2018–2025
  versus 1,197 legacy CSV rows. Offline comparison found 864 single-event review
  candidates; these are not approved target identities or completed imports.
- The source worksheet includes all 96 per-season native franchise mapping
  entries, preserves conflicting IDs and exposes split/shared owner evidence
  in 2024. It does not choose a majority mapping or assert that every unmatched
  source event is missing.
- Repair strategy selected: resolve every legacy ID conflict before
  reconstruction, not a native-history replacement. The conflict register
  retains every CSV variant/occurrence with hash-bound source row references
  and unapproved resolution fields.
- Sliced remediation plan added; slice 1 completed as a position-conflict
  forensic audit. All 113 affected draft-row references are accounted for
  without filtering candidates by disputed position IDs. Of these, 112 have
  single-event review candidates and one has none. Mixed native-position
  observations show global ID replacement is unsafe; no alias or identity is
  approved. This slice sent zero API requests and verified unchanged source
  hashes and working-copy manifests.
- Slice 2 identity gate is complete: player-conflict evidence covers all 50 IDs, 101
  variants and 135 affected drafts. All 135 have single-event proposals, across
  39 drafted IDs; 11 undrafted IDs remain catalog-only blockers. Relationships
  are 23 suffix/punctuation review groups, 22 defense-label groups and five
  nontrivial alias/identity groups. The owner explicitly approved the reviewed
  native identities and listed aliases, including catalog-backed resolutions
  for all 11 undrafted IDs. Hash-bound approval replay verifies all 50 IDs, 101
  variants and 135 affected drafts. Slice 3 may proceed; target mappings,
  position/team repairs, schema adoption and imports remain blocked.
- Slice 3 source-ownership gate is complete after explicit owner approval:
  96 season-owner keys, all 12 conflicting owner IDs/25 variants and all 1,197
  legacy draft ownership records are accounted for. One 2024 row-specific
  ownership exception and three event-specific player-label corrections are
  preserved in hash-bound reviewed manifests. Distinct season owners cannot
  collapse; duplicate native-event claims are rejected. Target-account
  mappings, position/team repairs and imports remain separate gates.
- Slice 4 source-attribute gate is complete with explicit row-specific and
  snapshot-policy approval. All 1,197 drafts have reviewed attribute resolutions:
  144 blank/79 mismatched positions and 153 team repairs (three 2023 invalid
  values, six 2024 discrepancies, 144 2025 blanks). All 113 disputed-position
  rows are resolved without global ID replacement. Nine taxonomy rows and
  540 linked player catalog rows are reviewed: 70 position repairs and one
  seasonal QB/TE history; 1,310 unlinked catalog rows remain untouched.
  Team repairs are season-catalog snapshot attribution, not proof of auction-time
  affiliation. Hash-bound CLI replay sets slice 5 ready but leaves imports blocked.
- Slice 5 event gate is complete after explicit event-disposition and
  observation-grain approval: 1,197 legacy events preserved, 1,050 staging matches,
  147 restoration-plan gaps, zero unexpected staging rows and one native-only
  2024 $1 supplement. The reviewed plan has 1,198 distinct observations totaling
  $16,785, preserving all 293 players appearing in multiple seasons.
  Read-only staging capture and offline full-row-hash verification bind exact
  original tuples to the reviewed plan. No staged/original rows were changed.
  Versioned semantic observation keys exclude row order/hash/extraction time;
  identical tuples block instead of deduplicating. Shared season timestamps
  prove no chronology; changed observations require new review. Target mappings,
  schema adoption and imports remain blocked; slice 6 may proceed.
- Copilot Feedback:
  - Review requested: attempted 2026-11-01 via MCP and CLI.
  - The initial request was not visible and CLI returned HTTP 422, but Copilot
    subsequently submitted a four-thread review.
  - Initial threads opened: 4; threads resolved: 4 after `459006e` was pushed.
    A subsequent catalog-only native-ID conflict finding is fixed in `8ccd99c`
    with four regressions and its thread is resolved. Another finding rejects
    supplied null/nonobject approval JSON before reconciliation, fixed in
    `2345b56` with its thread resolved. Shape regressions now also cover the event
    manifest. Those six review threads are resolved. A fresh seventh finding
    exposes shortened optional team cells: both attribute and supplemental-event
    audits now preserve missing-team blockers instead of raising AttributeError,
    with two reproduced regressions. Its thread is resolved after publication;
    fresh review of slice 5 remains required.
  - Fixes reject database-name/service overrides, require nonempty provenance
    names, retain missing-table evidence and compare unique expressions,
    partial predicates and NULL semantics.
  - Native catalog contradictions are now retained with all source row references;
    any selected ID with conflicting names/positions blocks player approval even
    without draft events. Actual selected exports are conflict-free and all
    approved slice 2-4 manifests replay successfully.
- Hosted CI: the slice 3 backend lane stopped at repository hygiene because the
  remediation plan lacked index/governance registration. Both registrations are
  fixed; all applicable hosted checks, including `ci-gate`, passed for
  `2345b56`. Slice 5 new-head hosted CI remains pending; no result is claimed.
- Residual risk: no schema adoption, target-identity mapping, historical import or
  production deployment performed. Refs #524, #525, #526, #527 and #528 remain
  open; this preparatory slice does not certify ingestion or runtime parity.
## PR #558 Copilot Feedback

- Review requested: 2026-12-05; GitHub accepted the request.
- First review received: 2026-12-05.
- Threads opened: 3; threads resolved: 3 after publishing the fixes.
- Follow-up commit: `2703756`.
- Package commit: `455406c`, on `chore/dependency-refresh-2026-12`.
- Hosted follow-up: the backend job could not locate `postgresql-client-15`
  in Ubuntu's default repository. Configure PostgreSQL's official PGDG repository
  with a verified signing-key fingerprint and scoped `signed-by` before installing
  the matching client. The version/restore guards remain enforced.
- Review fixes: fork frontend/E2E jobs use Node 24 and the owned E2E runner;
  the declared Node engine and lock metadata match Mermaid/jsdom support;
  lock audits use a temporary marker-free inventory and reconcile every expected
  package/version exactly once, preserving installation markers.
- Follow-up validation: 36 audit/workflow tests, five lifecycle tests, explicit
  Node-version/lock consistency checks, flake8, and a real pinned-tool audit
  covering all 199 lock entries passed.
- Scope: compatibility-tested dependency/JWT upgrades, blocking audits,
  SQLAlchemy Core archive DML, PostgreSQL recovery client alignment, owned E2E
  lifecycle, refresh regressions, and development-only automation safeguards.
- Local validation: 1,094 backend/ETL/workflow tests, 146 real PostgreSQL
  migration/recovery checks, 399 Vitest tests, five Node lifecycle tests,
  11 Chrome E2E tests, clean installs, and clean dependency/Bandit gates.
- Residual risk: fresh hosted checks and re-review are pending after the fixes.
  Existing lint/deprecation debt and non-security major upgrades
  remain documented. No merge or deployment has occurred; historical cleanup
  work remains preserved in its stash.

## PR #555 Copilot Feedback

- Review received: 2026-11-01.
- Threads opened: 9; threads resolved: 9.
- Follow-up commit: `e8603a5`.
- Foreign-key snapshots retain external schema identity and normalize only
  internal references. A same-named cross-schema constraint fails preflight.
- Preparation locks the full source set before validation/archiving.
  Reconciliation retains exclusive source locks through column drops, including
  empty tables; competing writes are tested with real PostgreSQL lock timeouts.
- Active scoring rules require explicit per-ID event/calculation/range/position
  mappings via `--scoring-mappings`; labels and flat bonuses are no longer
  inferred. The adopted passing-TD rule scores 0/0/4/8 for missing/zero/one/two
  touchdowns and zero for an excluded position.
- NULL lineup season/week fails inspection and preparation before archiving.
- Parent PR #553's latest snapshot hardening was merged without rewriting
  shared history; both PR feedback logs were retained.
- Re-review fixes: reject non-public effective creation schemas before initial
  adoption and partial/completed retries; compare structural sequences with
  internal ownership normalization; reject categories conflicting with reviewed
  stat events; exercise CLI failure/retry after committed preparation and
  revision `0001`, and idempotent completed reruns.
- Consolidation approved: the bridge is integrated into PR #553 at `141a124`.
  GitHub recorded PR #555 as merged into its parent branch when that merge
  commit was pushed; this does not mean either change is merged into `main`.
- Validation: full backend passed on disposable PostgreSQL 18: 927 passed,
  2 skipped. Bootstrap equivalence/preservation and both previously failing
  logging assertions pass. Black, flake8 and whitespace passed.
- Residual risk: hosted CI and fresh automated review still require confirmation.
  Production adoption remains a separately approved, backed-up maintenance
  operation; no production database was accessed.

## PR #553 Copilot Feedback

- Review received: 2026-11-01.
- Threads opened: 7; threads resolved: 7.
- Follow-up commits: `1dfb861`, `7e8e583`, `a9fb80e`, `141a124`.
- Review fixes: isolated databases were already implemented; snapshots now
  compare expression-index SQL and sequence type, start, increment, bounds,
  cache, cycle, and owning schema/table/column. Runtime sequence state is excluded.
- Re-review fixes: snapshot column sorting and view definitions; regressions
  detect ordinary-index ordering drift and changed/dropped views.
- Shared CI failure root cause: Alembic `fileConfig` disabled existing
  application loggers during in-process migration tests. Both environment
  files now preserve loggers, covered by configuration/runtime regression.
- The approved consolidation includes the reviewed explicit bridge from
  [PR #555](https://github.com/NPGrant81/fantasy-football-pi/pull/555).
  Full backend: 927 passed, 2 skipped, with PostgreSQL equivalence enabled.
  No fixture/published migration rewrite or acceptance-test skip was needed.
- Residual risk: fresh hosted CI and review require confirmation; no production
  adoption or deployment was performed.

## PR #552 Copilot Feedback

- Review requested: attempted 2026-10-31; no request was accepted or is visible on the PR.
- Threads opened: 0; automated review was not initiated.
- Threads resolved: 0.
- Follow-up commits: none.
- Scope: add backward-compatible semantic context to player season details, matchup list/detail, and stored-stat scoring previews for #549.
- Validation: 46 focused backend tests and repository hygiene passed; all applicable hosted checks passed, including `ci-gate`, backend tests, API integration, E2E, security, compatibility, secrets scan, and migration-layout checks. Frontend/UI and fork-only lanes were skipped as expected.
- Residual risk: the Copilot review tool failed with an MCP parameter-header error, and the CLI/API reviewer state remains empty. A manual review is still needed.

## PR #551 Copilot Feedback

- Review requested: 2026-11-01.
- Threads opened: 7.
- Threads resolved: 7.
- Follow-up commits: `56fe618`.
- Review follow-up: clarified the projection ETL/runtime ESPN mapping conflict, current-status roster selection and null-league picks, MFL transaction import-time timestamps and free-form week notes, nullable weekly-stat keys versus matchup identity, scoring-override provenance and cross-league scope, consumer season defaults, and list/detail response differences.
- Scope: map current semantic sources and consumers, document evidence gaps, and select two candidate consumers for #549 without changing stored meaning or APIs.
- Validation: repository hygiene and `git diff --check` passed after the review corrections; documentation registry JSON validation passed for the source-map changes. The non-default-base area-label check passed, while fork-only backend, frontend, and E2E checks were skipped. PR #551 now targets `main`; the default-base docs CI gate and secrets scan are pending.
- Residual risk: the latest completed Copilot review predates the follow-up commit. A fresh review request was attempted but the GitHub tool failed before submission. No application behavior, schema, API, or persisted data changed.

## PR #550 Copilot Feedback

- Review requested: 2026-11-01.
- Final Copilot review: approval recommended; no open review issues.
- Threads opened: 0 at last check.
- Threads resolved: 0.
- Follow-up commits: none.
- Scope: define shared semantics for entity identity, season/week context, membership, metric grain, scoring basis, provenance, and freshness without changing schemas or persisted data.
- Validation: repository hygiene, documentation registry JSON, and `git diff --check` passed; hosted `ci-gate`, secrets scan, and migration-layout check passed. Backend, frontend, and E2E lanes skipped as expected for docs-only changes.
- Merged: 2026-11-01 using merge commit `0a5274b8d6fa71a525c9950942778c6cc49d8977`.
- Residual risk: none identified in the contract documentation; production data conformance remains unverified.

## PR #543 Copilot Feedback

- Review requested: 2026-10-31
- Threads opened: 4
- Threads resolved: 4
- Follow-up commits: `12f2ede`, `c70e422`, `1797893`
- Review follow-ups: failure summaries now run after validation errors; roster sync requires confirmed completion while remaining compatible with older deployed revisions; workflow-contract tests run in CI and contract-only changes select the backend lane; invalid contracts emit explicit `FAIL` outputs.
- Final Copilot review: approval recommended with no active findings.
- Validation: 28 focused tests passed; repository hygiene and workflow YAML checks passed; all applicable final-head CI checks passed.
- Residual risk: PR #543 remains open pending required human approval/merge policy.

This branch was created to trigger CI for backend and frontend tests.

---

## PR #544 Copilot Feedback

- Review requested: 2026-11-01
- Threads opened: 2
- Threads resolved: 2
- Follow-up: added repository-wide revision-location validation with one governed bootstrap exception; run it independently of path-filtered backend tests and include it in `ci-gate`; restored required test-matrix metadata for topology and migration-layout tests.
- Merge follow-up: reconciled PR documentation with current `main` while preserving the protected migration environment and non-destructive recovery guidance.
- Local validation: 49 migration-layout and workflow contract tests passed; layout checker, repo hygiene, JSON/YAML/test-matrix validation, and `git diff --check` passed.
- Residual risk: deployed revision-history inventory remains an operator validation gate; final hosted CI is pending.

## PR #545 Documentation and Operations Cleanup — Copilot Feedback

- Review requested: 2026-10-31.
- Threads opened: 2.
- Threads resolved: 2.
- Follow-up commits: `cda665c`.
- Scope: align database, backup/restore, migration, authentication, deployment,
  Cloudflare, monitoring, and weekly-ingestion guidance with current code and
  configuration. Add a backup-service environment contract test.
- Validation: stability workflow contract tests passed (15); repository
  hygiene, review-registry JSON, `git diff --check`, and Git Bash syntax check
  passed.
- Residual risk: production database state and deployed Pi/tunnel/backup
  configuration remain unverified. The separate origin fix is tracked in
  [PR #546](https://github.com/NPGrant81/fantasy-football-pi/pull/546), with
  Nginx syntax and Pi/public-tunnel validation still pending.

---

## Issue #531 Stabilization - Copilot Feedback

- Dependency: reuses PR #530's timer and frontend reliability fixes; merge that PR first.
- Review requested: pending PR publication.
- Threads opened: pending.
- Threads resolved: pending.
- Follow-up commits: none yet.
- Local validation: full frontend coverage and repeat run each passed 392 tests;
  final ingress/query/history regressions passed 30 tests after query-string
  coverage was added. Full backend and operational tests passed 870 tests with
  9 expected skips. Lint, typecheck, theme checks, build, workflow parsing,
  embedded Bash syntax, requirements and repository hygiene passed.
- Representative browser validation: accessibility and UAT capture both passed
  with cached Cypress/Electron against an owned local Vite server.
- UAT: added six unexecuted CERT cases and refreshed only waiver walkthrough
  slide 19; mocked local captures do not establish CERT acceptance.
- Residual risk: hosted CI, installed-Pi ingress/readiness, and production
  recovery validation remain pending. PostgreSQL restore round-trip runs only
  in the owned CI service. Missing deployment secrets and configuration-aware
  workflow delivery remain external/separate (#522); immutable verified refs
  remain #520. A real visual baseline comparator remains #538.

---

## PR #513 Copilot Feedback

- Review requested: 2026-08-30
- Threads opened: 11
- Threads resolved: 11
- Follow-up commits: `b7fd9c5`, `8453125`, `a11603c`, `9531758`
- Classifier follow-up: root pytest lifecycle files trigger backend and cross-platform lanes, API failures fail open, and draft workflow changes keep heavy lanes disabled.
- Reliability follow-up: Cypress installs during `npm ci`, label creation has `issues: write`, and PR/push/schedule concurrency keys no longer collide.
- Gate follow-up: dead-code reporting survives upstream failures, and `ci-gate` rejects applicable lanes that are unexpectedly skipped.
- Second review follow-up: gate documentation now matches applicability-aware skip semantics, and every scheduled cancellable workflow uses event-aware concurrency.
- Third review: 16/16 files reviewed with 0 new comments; 2 suppressed findings were reviewed and addressed.
- Suppressed-finding follow-up: functional image changes cannot report `docs_only=true`, and UI automation caches the Cypress binary by lockfile.
- Final review: 16/16 files reviewed with 0 new comments; 2 suppressed label-routing mismatches were reviewed and addressed.
- Label-routing follow-up: root pytest infrastructure maps to `area:backend`, while frontend scripts and Cypress paths map to `area:ui`.
- Validation: all 17 workflows parsed; `actionlint` and focused classifier/gate scenarios passed; prior-head GitHub Actions passed every applicable workflow and `ci-gate`.
- Residual risk: Final-head GitHub Actions remain the merge gate.

---

## PR #512 Copilot Feedback

- Review requested: 2026-08-30
- Threads opened: 8
- Threads resolved: 8
- Suppressed findings reviewed: 5
- Follow-up commits: `243e8a2`, `d3dfa69`, `c46c6dd`, `359b253`, `0841429`
- Database safety follow-up: configured database reuse is restricted to explicit CI opt-in, and local pytest always owns a unique disposable SQLite directory.
- Review follow-up: `TESTING=1` is consistent across bootstrap and CI, fixture ownership documentation is accurate, and database selection plus schema initialization run only when backend tests are selected.
- Cross-suite isolation proof: ETL-only pytest preserved its configured `DATABASE_URL`, did not claim backend database ownership, and passed its focused validation.
- CI integration follow-up: deferred app loading exposed duplicate `core.security` module identities; canonical backend imports restored the API auth monkeypatch/dependency contract, with the failed lane passing `3/3` locally.
- Final safety follow-up: configured database reuse requires the GitHub Actions runtime signal, selector regression logic lives in a regular support module, and CI mode asserts a PostgreSQL engine.
- Latest local validation: backend startup `8 passed`; full backend `848 passed, 7 skipped`; flake8, workflow parsing, diff checks, and diagnostics passed.
- Latest completed CI on `2674a29`: backend `853 passed, 1 skipped`; main CI, Linux/Windows compatibility, security, secrets, and UI automation passed.
- Residual risk: Final-head CI and Copilot re-review remain merge gates.

---

## PR #511 Copilot Feedback

- Review requested: 2026-08-30
- Threads opened: 1
- Threads resolved: 1
- Follow-up commits: `3843b0b`, `f351188`, `e0122c6`
- Copilot result on `99027a1`: approval recommended with no comments.
- Independent review follow-up: databases claiming every current Alembic head now require the complete FFPI table contract; older known revisions remain upgradeable.
- CI follow-up: backend pytest failures now propagate through `tee`, preserving trustworthy PostgreSQL test evidence.
- Documentation follow-up: the migration runbook now defines every database classification and its safe operator recovery path.
- Latest focused backend validation: `89 passed, 6 skipped`; PostgreSQL cases run in CI.
- Residual risk: Refreshed CI and Copilot re-review remain merge gates.

---

## PR #483 Copilot Feedback

- Review requested: 2026-08-22
- Threads opened: 9
- Threads resolved: 9
- Suppressed findings reviewed: 9
- Follow-up commits: `422db87`, `7ab581b`, `55e47b7`, `e79a649`, `552f7b8`, `79bb8e8`
- Latest review round: dual package/top-level database imports and direct/module script entrypoints fixed with subprocess regression coverage.
- Additional hardening: polling mocks now restore automatically, defense dedupe tests are seed-independent, health GET/HEAD operation IDs are unique, and pytest-asyncio loop scope is explicit.
- Latest suppressed findings: production error handling now uses the validated settings snapshot, and unrelated database tables no longer block empty FFPI bootstrap.
- Security follow-up: populated Alembic history without FFPI core tables now blocks bootstrap before DDL, preventing foreign migration metadata from being purged.
- Maintenance hardening: ESPN/NFL importers support package/direct execution without import-time sessions, schedule generation owns and closes its session, and partial-index downgrade drops by name only.
- Latest broad backend validation: `783 passed, 1 skipped`.
- PostgreSQL proof: bootstrap preserved an unrelated `monitoring_events` table and stamped `0028_reconcile_runtime_schema`.
- Foreign-history proof: bootstrap aborted without creating FFPI tables and preserved both `monitoring_events` and `foreign_revision`.
- Partial-index proof: explicit upgrade predicate and predicate-free drop passed PostgreSQL bootstrap introspection and full downgrade.
- Independent security audit: fail-open configuration findings resolved and re-reviewed.
- Residual risk: None identified; CI remains the merge gate.

---

## PR #140 — Corrected scope description

The original PR #140 description ("Refresh UAT deck assets and capture automation") only covered a
subset of the work merged in that branch. The full scope is documented below so reviewers can
assess impact and risk across all areas.

### Summary

- **Scoring rules — schema & API (Issues #39–#42)**
  - Add `ScoringRule` model, Alembic migration, and `GET/POST/PUT/DELETE /scoring/rules` endpoints
  - Implement per-position, per-stat calculation engine (`scoring_service.py`)
  - Add migration import tooling so existing league configs can seed rule rows
- **Commissioner scoring UI**
  - `ManageScoringRules` page: list, create, and edit rules with position/stat filters
  - Hardened form validation: requires at least one stat weight before saving
- **Player deduplication audit + CI gate**
  - `backend/scripts/audit_player_duplicates.py` scans for players grouped by
    `player_service.canonical_player_key()` (prefers `gsis_id`/`espn_id`, then falls back to
    normalized name + position + canonicalized team)
  - New `dedupe_players` management command resolves rows without data loss
  - CI job (`ci.yml` backend stage) fails the build if duplicates are detected
- **Draft Day Analyzer improvements**
  - Analyzer is now served via the `/draft-day-analyzer` frontend route with its own page component
  - Current vs previous season ranking toggle uses `rankingSeasonOffset` in `localStorage` (drives `/draft/rankings?season=...` requests)
  - Shows logged-in owner's team context in the strategy panel
  - Removes deprecated detail-action calls; falls back to embedded player insights
- **Deployment documentation**
  - `docs/RASPBERRY_PI_DEPLOYMENT.md` — nginx reverse-proxy + systemd service runbook
  - `docs/CLOUDFLARE_TUNNEL_SETUP.md` — Cloudflare tunnel config for `pplinsighthub.com`
- **UAT artifacts refresh**
  - Updated `docs/uat/uat_master.xlsx` and `docs/uat/uat_overview.pptx` for the current page set
  - New Cypress capture spec (`frontend/cypress/e2e/uat_capture_pages.spec.js`)
  - `scripts/update_uat_deck_images.py` automation for future deck refreshes
  - `docs/uat/UAT_DECK_IMAGE_COVERAGE.md` tracks slide→screenshot mapping

### Validation

- New `/scoring/rules` API endpoints manually smoke-tested in a local dev environment
- Player dedup CI gate verified in contributor workflow (`ci-contributor.yml`)
- UAT deck images regenerated and spot-checked against latest page screenshots

---

## Issue #81 Close-Out Notes

Issue: `#81` - Phase 1: Raspberry Pi OS Setup

### Resolution summary

- Added a Phase 1 section to the Raspberry Pi deployment runbook for fresh-host bring-up.
- Documented Raspberry Pi Imager choices for a headless Raspberry Pi OS Lite (64-bit) install.
- Added first-boot SSH onboarding guidance, including hostname and direct-IP fallback paths.
- Added immediate post-boot validation commands and reboot verification steps.
- Clarified the handoff boundary between base host setup and later deployment work such as Nginx, systemd, TLS, and Cloudflare.

### Verification checklist for issue closure

- [x] Fresh-image workflow is documented from Raspberry Pi Imager through first SSH login.
- [x] Headless bring-up includes hostname and IP-based access fallback.
- [x] Immediate host validation commands are documented.
- [x] The runbook cleanly separates Phase 1 from later deployment phases.

### Suggested GitHub Issue close comment

```md
Status update: moving this issue to **Complete**.

What was delivered:
- Added Phase 1 Raspberry Pi OS setup guidance to `docs/RASPBERRY_PI_DEPLOYMENT.md`.
- Documented Raspberry Pi Imager settings for a headless Raspberry Pi OS Lite (64-bit) install.
- Added first-boot SSH onboarding guidance with hostname and IP fallback.
- Added immediate post-boot validation commands and clarified the transition into later deployment phases.

Validation evidence:
- Reviewed updated Phase 1 runbook content in `docs/RASPBERRY_PI_DEPLOYMENT.md`.
- Markdown validation passed for the updated runbook and issue draft.

References:
- Repo docs: `docs/RASPBERRY_PI_DEPLOYMENT.md`
- Local issue draft: `issues/milestone-2-raspberry-pi-setup.md`

Close-out:
- Follow-on host preparation remains tracked in `#290`.
```

---

## Issue #290 Carryover Notes

Issue: `#290` - Pre-Deploy Raspberry Pi Host Foundation Checklist (Packages, Hardening, Service Readiness)

### Current status

- Execution-complete for baseline host preparation on the Raspberry Pi.
- Intentionally still open because remaining work is app-coupled and was deferred by scope.

### Completed this pass

- Captured exact package, firewall, and service enablement results in the local issue draft.
- Prepared the parent issue update note in `issues/pre-deploy-raspberry-pi-host-foundation-parent-note.md`.
- Marked the child checklist as complete for the baseline host foundation work.

### Deferred follow-on before Cloudflare cutover

- Final app Nginx site wiring on the Pi
- Backend production env/secrets finalization
- Backup timer activation against the final database target
- Cloudflared production credential placement and service cutover

### Suggested GitHub issue status comment

```md
Status update: issue remains **In Progress**.

Completed this pass:
- Baseline Raspberry Pi host foundation work is complete: required packages installed, UFW enabled with OpenSSH and Nginx rules, fail2ban enabled, and nginx/fail2ban verified active.
- Execution notes and verification details are captured in the repo issue draft.
- Parent update note for `#79` is prepared.

Remaining scope:
- Final app Nginx site + runtime wiring
- Backend production env/secrets finalization
- Backup timer activation against the final DB target
- Cloudflared production credential placement and service cutover

References:
- Child issue draft: `issues/pre-deploy-raspberry-pi-host-foundation-checklist.md`
- Parent note draft: `issues/pre-deploy-raspberry-pi-host-foundation-parent-note.md`

Carryover tracking:
- Cloudflare/public routing work remains in `#83`
```

---

## Issue #131 Close-Out Notes

Issue: `#131` - Create Dedicated Draft Day Analyzer Page + Fix Advisor & Simulation Failures

### Resolution summary

- Added a dedicated Analyzer route at `/draft-day-analyzer` and surfaced it in sidebar navigation.
- Removed Analyzer-specific experience from shared War Room space so strategy tooling is isolated.
- Consolidated Analyzer page composition around dedicated modules (insights, rankings, advisor, simulation).
- Implemented persistence for lightweight UI state (selection/filter/sort/search) while avoiding persistence of simulation/model output.
- Updated simulation and advisor interaction behavior to align with current backend integration and user-facing fallbacks.
- Added player-list performance and usability improvements to support larger draft datasets.

### Verification checklist for issue closure

- [x] Sidebar entry opens `/draft-day-analyzer`.
- [x] War Room no longer renders Draft Day Analyzer feature block.
- [x] Analyzer state persists only lightweight UI state.
- [x] Simulation requests no longer fail due to stale endpoint wiring.
- [x] Error states are handled with actionable user messaging.

### Suggested GitHub Issue close comment

```md
Closed via `feature/scoring-integration-analytics`.

Issue #131 is complete:
- Draft Day Analyzer now has a dedicated route (`/draft-day-analyzer`) and sidebar nav entry.
- Analyzer functionality was removed from War Room to keep league/shared space clean.
- Analyzer modules are now grouped into a standalone page flow.
- Lightweight state persistence (selected player, filter, sort, search) is retained across reloads.
- Simulation/advisor interactions were aligned to current backend integration with improved fallback handling.
- Large player-list interactions were optimized for draft-day usage.

Validation: route/navigation, War Room separation, persistence behavior, and simulation/advisor interactions were re-tested in the current branch.
```

---

## Issue #186 Close-Out Notes

Issue: `#186` - Bug Report System Cannot Create GitHub Issues (GitHub App Credentials Not Configured)

### Resolution summary

- Implemented PAT-first GitHub authentication for issue creation (`GITHUB_TOKEN`/`GH_TOKEN`) with GitHub App credentials as fallback.
- Added explicit warning/error logging for GitHub issue creation failures while preserving successful in-app bug report persistence.
- Standardized auth/header flow for GitHub API requests and improved failure message clarity.
- Added backend utility tests covering PAT path, App fallback path, and missing-auth failure path.
- Added endpoint integration coverage for `/feedback/bug` success and warning responses.

### Verification checklist for issue closure

- [x] Bug report submissions succeed even when GitHub issue creation fails.
- [x] PAT auth path is tested and used as primary when configured.
- [x] App fallback path is tested and available when PAT is absent.
- [x] `/feedback/bug` integration tests validate returned issue URL and warning behavior.

### Suggested GitHub Issue close comment

```md
Closed via `feature/scoring-integration-analytics`.

Issue #186 is complete:
- Added PAT-first GitHub auth for bug-report issue creation (`GITHUB_TOKEN` / `GH_TOKEN`).
- Added GitHub App credential fallback when PAT is not configured.
- Hardened error/warning logging so report persistence and GitHub issue creation failures are clearly separated.
- Added backend tests for PAT path, App fallback, and no-auth failure.
- Added `/feedback/bug` integration coverage for both success and warning outcomes.

Validation: targeted backend tests pass for utility and router flows, and bug reports now degrade gracefully when GitHub issue creation is unavailable.
```

---

## Issue #187 Close-Out Notes

Issue: `#187` - Improve Bug Report UI to Display GitHub Issue Link and Better Error Handling

### Resolution summary

- Enhanced success/warning/error UX on `/bug-report` to clearly communicate outcome states.
- Added loading state with submit-button text update and full form disablement during submission.
- Added retry flow for failed submissions using preserved request payload (`Retry Submit`).
- Kept success path issue-link surfacing and warning-path guidance for manual follow-up when needed.
- Added dedicated frontend tests for loading/disable state and retry flow.

### Verification checklist for issue closure

- [x] Submit button enters loading state during async submission.
- [x] Form controls are disabled while a submission is in flight.
- [x] Error state presents retry action.
- [x] Retry path reuses last payload and can complete successfully.
- [x] Frontend tests validate loading and retry behavior.

### Suggested GitHub Issue close comment

```md
Closed via `feature/scoring-integration-analytics`.

Issue #187 is complete:
- Improved bug-report success/warning/error messaging to reduce ambiguity.
- Added loading UX (`Submitting...`) and disabled form controls during submit.
- Added retry action (`Retry Submit`) for transient failures.
- Preserved issue-link surfacing when GitHub issue creation succeeds.
- Added dedicated frontend tests for loading/disable and retry flows.

Validation: `frontend/tests/BugReport.test.jsx` passes (2/2), and frontend production build passes after the UX changes.
```

---

## Issue #188 Close-Out Notes

Issue: `#188` - Add Support for Mermaid Diagrams in Markdown (MD) Across the Platform

### Resolution summary

- Added shared markdown rendering support for Mermaid diagrams in frontend markdown contexts.
- Introduced Mermaid diagram component integration and wiring in key markdown display surfaces.
- Added targeted frontend tests for Mermaid rendering and shared markdown renderer behavior.
- Applied review follow-up hardening to ID/language handling to stabilize Mermaid parsing/render behavior.

### Verification checklist for issue closure

- [x] Mermaid fenced code blocks render through shared markdown path.
- [x] Existing markdown rendering continues to work for non-Mermaid content.
- [x] Frontend tests cover renderer + Mermaid component behavior.
- [x] Frontend build succeeds with Mermaid dependency integrated.

### Suggested GitHub Issue close comment

```md
Closed via `feature/scoring-integration-analytics` (merged PR #191 commits).

Issue #188 is complete:
- Added Mermaid support in shared Markdown rendering.
- Integrated Mermaid diagram rendering component into markdown display flows.
- Added frontend test coverage for Mermaid + markdown renderer behavior.
- Included review-driven hardening updates for stable rendering behavior.

Validation: targeted Mermaid tests pass and frontend build succeeds with Mermaid enabled.
```

---

## Bulk Close Comment Pack (Resolved Open Issues)

## Issue Status Update Template Pack (New)

Use these templates to keep GitHub issue status transitions consistent with project policy.

### Template A: Start Work (`To Do` -> `In Progress`)

```md
Status update: moving this issue to **In Progress**.

Scope started:
- [short summary of implementation being started]

Execution references:
- Branch: `<branch-name>`
- PR: `<pr-link-or-number>` (use `TBD` if PR not opened yet)

Planned validation:
- [test command / smoke checks you intend to run]

Next update will include validation evidence and either:
- transition to **Complete**, or
- explicit carryover scope if work remains.
```

### Template B: Completion Update (`In Progress` -> `Complete`)

```md
Status update: moving this issue to **Complete**.

What was delivered:
- [change 1]
- [change 2]

Validation evidence:
- [test command + result]
- [smoke/manual verification + result]

References:
- PR: `<pr-link-or-number>`
- Commits: `<short-sha list>`

Close-out:
- Added to `docs/ISSUE_STATUS.md` closure queue (if closure action is not immediate).
- If any follow-up scope remains, it is tracked in: `<follow-up-issue-link-or-number>`.
```

### Template C: Carryover/Partial Completion (stays `In Progress`)

```md
Status update: issue remains **In Progress**.

Completed this pass:
- [completed item]

Remaining scope:
- [remaining item]

References:
- PR: `<pr-link-or-number>`
- Validation run: [commands/results]

Carryover tracking:
- Follow-up issue: `<issue-link-or-number>`
- Reason for not moving to Complete: [brief rationale]
```

### Issue #19

```md
Closing as resolved.

Story 5.3 (Waiver Processing Logic) is implemented in the current codebase:
- Waiver processing logic is wired through backend waiver services/scripts.
- Claim evaluation, ordering, and processing flow are in place for waiver execution.
- Supporting validations and error handling are integrated with the waiver workflow.

Validation: waiver processing behavior has been exercised through existing backend/frontend waiver flows and tracked in project status docs.
```

### Issue #20

```md
Closing as resolved.

Story 5.4 (Waiver Result Notifications) is implemented:
- Email notification templates for waiver outcomes are present under `templates/email/`.
- Waiver processing includes user-facing notification support in current workflow.

Validation: notification templates and related waiver workflow integration are present and tracked in completed waiver-system scope.
```

### Issue #31

```md
Closing as resolved.

Waiver Wire Rules Page Setup & Navigation is complete:
- Commissioner waiver-rules page/navigation exists and is linked in current commissioner flows.
- Waiver rules management entry point is available as part of the implemented commissioner tooling.

Validation: page routing/navigation for waiver-rule management is available in the current branch implementation.
```

### Issue #32

```md
Closing as resolved.

Waiver Wire Rules Configuration Form is complete:
- Commissioners can configure waiver settings (mode/tie-breaker/budget-related fields) via implemented form UI.
- Form wiring and persistence are connected to backend settings support.

Validation: configuration fields and save/reload behavior are part of the completed waiver-rules implementation.
```

### Issue #33

```md
Closing as resolved.

Waiver Wire Transactions History & Audit is complete:
- Waiver transaction/claim history is available through current waiver data surfaces.
- Audit-oriented visibility is included in the implemented waiver management experience.

Validation: waiver history/audit access is present in existing waiver UI/API behavior and tracked as completed scope.
```

### Issue #34

```md
Closing as resolved.

Waiver Wire Backend Integration is complete:
- Waiver settings and claim actions are wired through backend router/service logic.
- Frontend waiver flows are integrated with backend endpoints.

Validation: backend integration is present in current waiver feature set and reflected in project completion notes.
```

### Issue #35

```md
Closing as resolved.

Waiver Wire Testing scope is complete for current baseline:
- Waiver-related flows are covered by the existing frontend/backend test strategy and CI runs.
- Feature behavior is validated within current regression workflow.

Validation: tests and CI checks for waiver functionality are included in ongoing repository validation.
```

## PR #546 Copilot Feedback

- PR: [#546](https://github.com/NPGrant81/fantasy-football-pi/pull/546)
- Branch: `fix/issue-396-tunnel-nginx-origin`
- Review requested: 2026-10-31
- Threads opened: 3
- Threads resolved: 3
- Follow-up commits: `8644acb`
- Residual risk: `nginx -t` and Raspberry Pi/public-tunnel validation remain pending.

## PR #542 Copilot Feedback

- Branch: `test/issue-538-visual-baselines`
- Review requested: 2026-10-31
- Threads opened: 3
- Threads resolved: 3
- Follow-up commit: `a9ea48d`
- Follow-up: excluded the Node `node:test` file from Vitest discovery and ensured dimension-only screenshot failures emit a diff artifact.
- Validation: frontend Vitest `58 passed / 395 tests`; visual regression `4 passed`; ESLint passed.
- Residual risk: final-head CI is pending.
