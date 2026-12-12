# Dependency Maintenance

This document describes the process for keeping the project's Python (and
JavaScript) dependencies up to date and secure over the long term.

Governance Tracker: [Issue #156](https://github.com/NPGrant81/fantasy-football-pi/issues/156) (documentation alignment), [Issue #113](https://github.com/NPGrant81/fantasy-football-pi/issues/113) (system hardening)

## Tools

- **backend/scripts/check_dependencies.py** – lists outdated packages, runs
  `pip-audit` on the active environment, and writes
  `backend/dependency-report.md`. Install `pip-audit` in the active environment
  first. Audit failures are errors; findings cause a non-zero exit only with
  `--fail-on-audit`, and outdated packages only with `--fail-on-outdated`.
  Audit subprocesses have a five-minute timeout; skipped/malformed results
  are errors, not clean audits. Failure reports replace stale success reports.
  Pass `--lock-file` to audit every pinned backend lock entry as well.
  The lock audit uses a temporary marker-free inventory with platform resolution
  disabled, and verifies every expected package/version appears exactly once.
  Installation markers remain unchanged in the checked-in lock.
- **backend/scripts/validate_requirements_lock.py** – strict guard that fails
  when `requirements.txt` contains unpinned, duplicate, or conflicting package
  declarations. It also validates lock-file hygiene and supports
  `--strict-lock` for exact requirements-to-lock version matching.
- **GitHub Actions workflow** (`.github/workflows/dependency-check.yml`) – runs
  the helper on the first day of each month and when manually dispatched. It
  installs backend, optional validation, and ETL requirements with backend
  lock constraints, then audits both that environment and every backend lock
  entry. Findings and tool failures block pull requests, scheduled checks,
  and manual checks. Reports are uploaded even on failure. Frontend checks
  block moderate-or-higher npm advisories; outdated packages alone do not fail.
- **Dependabot** (or similar bots) can be configured via GitHub to open PRs
  automatically when new releases are available. These PRs should be reviewed
  and merged after verifying the upgrade doesn’t break the app.

## Scheduled Checks

The action above handles the monthly check. To run locally or in another
environment, simply:

```bash
cd backend
python scripts/check_dependencies.py
```

For a blocking security check of both the installed environment and the lock:

```bash
python scripts/check_dependencies.py --lock-file --fail-on-audit
```

The backend lock contains additional development and notebook packages not
necessarily installed by `requirements.txt`; auditing only the installed
environment does not cover those entries.

And validate lock consistency explicitly:

```bash
cd backend
python scripts/validate_requirements_lock.py
```

For exact lock synchronization checks (same package versions in both files):

```bash
cd backend
python scripts/validate_requirements_lock.py --strict-lock
```

When running in strict mode, `validate_requirements_lock.py --strict-lock` enforces
exact version matching between `requirements.txt` and `requirements-lock.txt`.

## Responding to Findings

1. Update `backend/requirements.txt` with the desired version(s).
2. Install and test locally (e.g. `python -m pip install -r backend/requirements.txt`).
3. Update matching lock pins and newly required transitive dependencies in a
   clean, task-owned environment. Preserve existing notebook/development
   dependencies and platform markers. Do not freeze a shared/global environment
   or accidentally add optional validation/audit tooling to the runtime lock.
   Verify the entire lock resolves together and run `python -m pip check`.
4. Verify requirements hygiene:
   ```bash
   python backend/scripts/validate_requirements_lock.py
   ```
5. (Optional) Verify strict lock sync in the same target environment:
   ```bash
   python backend/scripts/validate_requirements_lock.py --strict-lock
   ```
6. Run the full test suite to ensure nothing broke.
7. Commit the changes and open a PR.

If the issue was security-related, the GitHub Actions workflow failure (or
Dependabot PR) serves as the trigger; otherwise a monthly check will catch
outdated packages before they age too far behind.

## Notes

### ADR: Replace python-jose with PyJWT

- Status: Accepted for the development hardening refresh, 2026-12-03.
- Context: python-jose 3.5.0 and its ECDSA dependency have published
  advisories without available fixed versions. The application uses HS256
  access tokens and RS256 GitHub App assertions, not JWE.
- Decision: Use pinned PyJWT with cryptography for these same algorithms.
  Keep the cookie, refresh, revocation, and token payload contracts. Reject
  missing expiry/subject/revocation ID, unsigned tokens, and algorithms outside HS256 for
  application access tokens.
- Alternatives: Retaining or suppressing the vulnerable dependencies would
  leave the audit unresolved; a larger authentication framework migration
  would unnecessarily change session behavior.
- Consequences: Existing signed access tokens remain usable until expiry.
  JWT exception handling and GitHub App signing require compatibility tests.
  JWE and unused ECDSA code are no longer installed through the JWT library.

- Pin versions when necessary and annotate the reason in the requirements
  file (e.g. “google-genai 1.64.0 locked for Gemini free‑tier”).
- Frontend `eslint-plugin-react-hooks` is pinned to 7.0.1 until the new rules
  introduced in 7.1 can be reviewed and addressed. ESLint 9 is unsupported;
  upgrading the lint toolchain requires a separate migration.
- Mermaid 12 replaces the vulnerable Mermaid/KaTeX dependency chain. Frontend
  development requires Node.js `^22.13.0 || >=24.0.0` to support jsdom as well;
  internal and fork CI use Node.js 24. The real Chrome
  SVG-rendering smoke test complements mocked component tests.
- CI installs from pinned `requirements.txt` and validates dependency hygiene
  before installation; strict lock comparison is available for controlled
  environment checks.
- JavaScript dependencies are managed separately; consider adding a similar
  check (e.g. `npm outdated`) if desired.
- Keeping dependencies current reduces the attack surface and makes upgrades
  easier when they are unavoidable.

### Development hardening verification (2026-12-05)

The refresh includes patched HTTP/notebook/tooling dependencies, coordinated
FastAPI/Starlette and pytest upgrades, and a PyJWT migration. Google GenAI
remains deliberately pinned for the existing serving contract.

- Both installed Python dependencies and all 199 backend lock entries passed
  `pip-audit` with no known vulnerabilities; optional validation and ETL engines
  were installed for the environment audit. An all-platform audit also covered
  the conditional Windows/Linux pins. npm audit reported no vulnerabilities.
- A clean Python lock/validation/ETL installation passed `pip check` and
  focused JWT, GitHub App signing, CSRF, and validation tests.
- Backend/ETL/workflow regression run: 1,094 passed, 53 skipped.
  PostgreSQL migration, archive,
  rollback/resume, quoted-identifier, and actual backup/restore checks:
  146 passed on an owned PostgreSQL 18 cluster with matching clients.
- Legacy bridge DML now uses SQLAlchemy Core; migration-specific DDL retains
  dialect-quoted identifiers. Symmetric JSONB archive comparisons and row-count
  safeguards remain intact. Bandit no longer reports medium/high findings
  at the workflow's existing `-ll` threshold; no blanket exclusions were added.
- CI keeps PostgreSQL 15 and installs matching PostgreSQL 15 dump/restore
  clients from PostgreSQL's official PGDG repository. The signing key fingerprint
  is verified and scoped with `signed-by`; Ubuntu's default repository does not
  necessarily provide the requested older client major. The exact hosted Linux
  workflow still requires validation after push;
  the local PostgreSQL 18 drill does not certify that runner environment.
- Frontend: clean npm installation, lint/theme/typecheck/build, 399 Vitest
  tests, five Node lifecycle tests, and 11 Chrome E2E tests passed. The refresh
  interceptor preserves errors without request configuration; concurrent refresh,
  failed-refresh cleanup, and retry-loop prevention have regression tests.
- One isolated Chrome rendering run returned a nonzero process exit despite
  passing its assertion. The runner surfaced that failure; the repeated isolated
  run and full serial Chrome suite returned zero. Preserve native Cypress logs
  and investigate if this discrepancy recurs; do not mask the process exit.
- Local browser tests own Vite through its server API, close it in `finally`,
  bound HTTP readiness, and propagate Cypress failures without retrying failed
  suites against another port. CI starts Vite directly so the recorded PID
  belongs to the server rather than an npm wrapper.
- Production secrets-precheck and roster-sync schedules remain manual-only in
  this branch while production is unconnected. Security/CI checks stay enabled.
  Remote schedules will not change until these workflow changes are merged.
- Live ETL tests require `FFPI_RUN_LIVE_ETL_TESTS=1`: they contact providers and
  write to the configured database. Offline verification does not certify live
  Yahoo credentials or provider response quality.

Compatibility-tested pins are not a claim that every dependency uses its newest
major release. The helper still reports non-security updates; validation/ML and
other major migrations must be tested separately rather than upgraded blindly.

Remaining known debt is explicit: the ESLint/rules migration, pre-existing
backend lint violations and deprecation warnings, historical credential rotation,
and production/domain end-to-end verification. A clean advisory scan is not a
claim of complete security or production readiness.
