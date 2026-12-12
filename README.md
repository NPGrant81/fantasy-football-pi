# Fantasy Football Pi (The "War Room")

**A self-hosted, Python-based Fantasy Football platform designed to run on a Raspberry Pi (or local PC).**

This repository contains a FastAPI backend and a React (Vite + Tailwind) frontend for running an auction-style fantasy football league.

## Project Docs

Most of the project’s supporting documentation lives in the `docs/`
subdirectory; see [INDEX.md](docs/INDEX.md) for a navigable table of contents.
The index is regenerated automatically by a pre-commit hook and staged for you
whenever any file in `docs/` changes, so you don’t have to remember to run it
or commit it yourself.

- Core architecture: [ARCHITECTURE.md](docs/ARCHITECTURE.md)
- UI/UX reference: [UI_REFERENCE.md](docs/UI_REFERENCE.md)
- Testing guide (backend-specific): `backend/TESTING_GUIDE.md`
- Testing session summary: [TESTING_SESSION_SUMMARY.md](docs/TESTING_SESSION_SUMMARY.md)
- Issue status tracker: [ISSUE_STATUS.md](docs/ISSUE_STATUS.md)
- Secrets management: [SECRETS.md](docs/SECRETS.md)
- Monitoring stack: [MONITORING.md](docs/MONITORING.md)
- PR handoff notes: [PR_NOTES.md](docs/PR_NOTES.md)
- Permissions notes: [permissions.md](docs/permissions.md)
- API inventory + full page matrix: [API_PAGE_MATRIX.md](docs/API_PAGE_MATRIX.md)
- Responsive audit by platform (Windows/Raspberry Pi/Linux): [RESPONSIVE_AUDIT_ENVIRONMENT.md](docs/RESPONSIVE_AUDIT_ENVIRONMENT.md)
- Raspberry Pi deployment runbook (Nginx + systemd): [RASPBERRY_PI_DEPLOYMENT.md](docs/RASPBERRY_PI_DEPLOYMENT.md)
- Raspberry Pi Docker/Portainer setup runbook: [docker.md](docs/pi-setup/docker.md)
- Cloudflare tunnel setup (`pplinsighthub.com`): [CLOUDFLARE_TUNNEL_SETUP.md](docs/CLOUDFLARE_TUNNEL_SETUP.md)
- Dev environment + VS Code tunnel workflow: [dev-environment.md](docs/dev-environment.md)

## API Overview (Condensed)

### Internal APIs (app-owned)

- **Auth:** `/auth/*`
- **League:** `/leagues/*` (includes `/leagues/{id}/settings`, `/leagues/{id}/waiver-budgets`, `/leagues/{id}/draft-year`, etc.)
- **Team:** `/team/*`
- **Dashboard:** `/dashboard/*`
- **Players:** `/players/*`
- **Draft:** `/draft/*` and `/draft-history`
- **Matchups:** `/matchups/*`
- **Divisions:** `/leagues/{id}/divisions/*`
- **Waivers:** `/waivers/*` (claims, drops, audit)
- **Trades:** `/trades/*`
- **Feedback:** `/feedback/*`
- **Advisor:** `/advisor/*`
- **Admin tools:** `/admin/*`

### External APIs / integrations

- **Google Gemini** via backend advisor route (`/advisor/ask`) using the unified `google-genai` SDK (>=1.64.0).
  This replaces the earlier `google-ai-generativelanguage`/`google-generativeai` packages and is required for compatibility
  with Gemini's latest free‑tier models as of February 2026.
- **GitHub REST API** via bug report flow (`/feedback/bug`)
- **ESPN NFL endpoints** via backend ingestion scripts

### Page → API matrix (high level)

| Frontend route/page                 | Main APIs                                                                                                                                                                              |
| ----------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Login (`App.jsx`)                   | `POST /auth/token`                                                                                                                                                                     |
| Home (`/`)                          | `GET /leagues/{id}`, `GET /leagues/owners`, `GET /leagues/{id}/news`                                                                                                                   |
| Draft (`/draft`)                    | `GET /draft/history`, `POST /draft/pick`, `GET /players`, `GET /players/search`, `GET /leagues/*`                                                                                      |
| My Team (`/team`, `/team/:ownerId`) | `GET /auth/me`, `GET /team/{ownerId}`, `GET /dashboard/{ownerId}`, `POST /trades/propose`, `GET /players/{id}/season-details`                                                          |
| Matchups (`/matchups`)              | `GET /matchups/week/{week}`, plus `GET /auth/me`, `GET /leagues/{id}`                                                                                                                  |
| Game Center (`/matchup/:id`)        | `GET /matchups/{id}`                                                                                                                                                                   |
| Waiver Wire (`/waivers`)            | `GET /players/waiver-wire`, `POST /waivers/claim`, `GET /waivers/claims` (commissioner audit), `GET /dashboard/{ownerId}`, `GET /leagues/*`                                            |
| Commissioner (`/commissioner`)      | `GET/PUT /leagues/{id}/settings` (including waiver rules and budgets), `GET /leagues/owners`, `GET /trades/pending`, `GET /leagues/{id}/waiver-budgets`, budget + draft-year endpoints |
| Divisions (`/commissioner/manage-divisions`) | `GET/PUT /leagues/{id}/divisions/config`, `POST /leagues/{id}/divisions/assignment-preview`, `POST /leagues/{id}/divisions/finalize`, `POST /leagues/{id}/divisions/undo-last`, `POST /leagues/{id}/divisions/report-name`, `GET /leagues/owners` |
| Site Admin (`/admin`)               | `POST /admin/nfl/sync`, `POST /admin/nfl/schedule/import`, `POST /admin/create-test-league`, `POST /admin/reset-draft`                                                               |
| Bug Report (`/bug-report`)          | `PUT /auth/email`, `POST /feedback/bug`                                                                                                                                                |
| Analytics (`/analytics`)            | Fetches league/manager data from `/analytics/*` endpoints (leaderboard, weekly-stats, roster-strength); dashboard includes efficiency leaderboard, trade/roster strength charts                                                                  |

For the full endpoint-level matrix (including notes and gaps), see [API_PAGE_MATRIX.md](docs/API_PAGE_MATRIX.md).

## CI

- **GitHub Actions:** The repository runs backend tests on push and PR via `.github/workflows/ci.yml`.
- **Badge:** [![CI](https://github.com/NPGrant81/fantasy-football-pi/actions/workflows/ci.yml/badge.svg)](https://github.com/NPGrant81/fantasy-football-pi/actions/workflows/ci.yml)

---

## Local App Startup (Cross-Platform)

Use the repo-root startup scripts as the canonical local development flow.
They keep Linux and Windows behavior aligned:

- validate required tooling
- create `backend/.env` from `backend/.env.example` when missing
- verify backend readiness at `/health`
- start frontend only after backend is healthy
- fail fast on backend port conflicts with actionable messaging

Linux/WSL:

```bash
./start-dev.sh
```

Windows PowerShell:

```powershell
.\start-dev.ps1
```

Optional custom ports:

```bash
BACKEND_PORT=8001 FRONTEND_PORT=5174 ./start-dev.sh
```

```powershell
$env:BACKEND_PORT = "8001"
$env:FRONTEND_PORT = "5174"
.\start-dev.ps1
```

Frontend testing & local run

- Use Node.js 24 LTS or Node.js 22.13.0+ within the Node 22 release line.
  The updated Vite/Mermaid/jsdom toolchain does not support Node.js 20 or 23.

- Install dependencies and run dev server:

```bash
cd frontend
npm install
npm run dev
```

- Run frontend tests (Vitest + React Testing Library):

```bash
cd frontend
npm ci
npm test
```

- Run browser tests against a disposable, loopback-only frontend server:

```bash
cd frontend
npm run e2e -- --browser chrome
```

The runner owns and closes the Vite server, avoids occupied ports, and returns
the actual Cypress exit code. An explicit `E2E_PORT` uses only that port.
Live ETL smoke tests are separate: they contact real providers and write to
the configured database, so pytest runs them only with
`FFPI_RUN_LIVE_ETL_TESTS=1`. Do not enable them for offline dependency validation.

Backend testing & local run

- Local backend DB config (one-time setup):

```bash
cd backend
cp .env.example .env
```

On Windows PowerShell:

```powershell
Set-Location backend
Copy-Item .env.example .env
```

This makes `DATABASE_URL` persistent for backend runtime/scripts so new shells do not require manual export each time.
ETL loaders under `etl/` also read this same `backend/.env` file.

Optional verification:

```powershell
Set-Location ..
python3.13.exe -c "from sqlalchemy import create_engine, text; import os; from backend.database import SQLALCHEMY_DATABASE_URL as u; e=create_engine(u); c=e.connect(); print(c.execute(text('select 1')).scalar()); c.close()"
```

- Install backend dependencies and run tests:

```bash
cd backend
pip install -r requirements.txt
pytest -q
```

- **Schema migrations:** Alembic is the schema-evolution mechanism. Before
  running the app or operational utilities, apply all migrations from the
  repository root:

  ```bash
  python -m backend.apply_migrations
  ```

  The local start scripts run this command before launching Uvicorn, and the
  production systemd unit runs it through `ExecStartPre`. Backend startup only
  validates database connectivity and performs a read-only ORM
  schema-readiness check before starting schedulers. A migration failure stops
  deployment before the API process starts; schema drift also stops API startup
  without mutating the database.

  On a truly empty PostgreSQL database, the runner applies the immutable
  bootstrap schema in `db/bootstrap`, stamps the equivalent main revision, and
  then applies all later main migrations. Existing databases bypass bootstrap.

  Background schedulers are disabled by default and enabled independently with
  `LIVE_SCORING_WATCHDOG_ENABLED`, `LIVE_SCORING_POLLING_ENABLED`, and
  `PLAYER_NEWS_INGEST_ENABLED`. Enabled schedulers are tracked by the application
  lifespan and stopped in reverse order, including when lifespan exits through
  an application exception. A failure in one optional scheduler is logged and
  does not prevent the remaining schedulers or API from starting.

- **Seeding:** startup seeding is disabled by default and controlled by
  `AUTO_SEED_ON_STARTUP`. When explicitly enabled, startup runs
  `backend/scripts/seed.py` to create the local admin and default league.
  The seeder uses known local credentials, and production settings reject
  `AUTO_SEED_ON_STARTUP=true`; never enable it outside a disposable local
  development database.

- Reproducible backend install (frozen set):

```bash
cd backend
pip install -r requirements-lock.txt
```

- Refresh backend freeze after dependency changes:

```bash
cd backend
python -m pip freeze > requirements-lock.txt
```

- Model-serving observability and routing hooks:

  - `prometheus_client` is required for serving observability instrumentation.
  - Optional model routing env vars:
    - `MODEL_SERVING_CURRENT_ALIAS`
    - `MODEL_SERVING_CANARY_ALIAS`
    - `MODEL_SERVING_CANARY_PERCENT`

  These control alias resolution for `POST /draft/model/predict` and enable canary routing
  behavior described in [docs/model-serving-and-integration.md](docs/model-serving-and-integration.md).

- Audit player duplicate bleed-over (dry run):

```bash
cd backend
python -m backend.manage audit-player-duplicates --fail-on-duplicates
```

- Apply player duplicate cleanup (re-point references then remove dup rows):

```bash
cd backend
python -m backend.manage audit-player-duplicates --apply
```

CI behavior

- The GitHub Actions workflow `.github/workflows/ci.yml` runs both backend (`pytest`) and frontend (`vitest`) tests on push and PR to `main`. The badge above links to the workflow run history.

Coverage and E2E

- Frontend coverage: run `npm run test:coverage` in the `frontend/` folder. CI produces coverage artifacts and uploads them as workflow artifacts.
- Backend coverage: run `pytest --cov=backend` locally; CI stores coverage XML as an artifact.
- End-to-end tests: scaffolded Cypress tests can be run with `npm run e2e` (CI runs these using `cypress-io/github-action`).

Files added for testing

- `frontend/tests/` — unit tests (Vitest + RTL)

---

## NFL Schedule Import

The backend ships with a helper script to ingest the official NFL schedule from
ESPN and store it locally. You can invoke the script directly (see examples
below) or use the new **Site Admin → NFL Schedule Import** button, which
posts to `/admin/nfl/schedule/import` with the desired year/week. Run it
once each week (or more frequently during
game days) so the `/matchups/week/{week}` API returns real data.

```bash
# from repo root
cd backend
# make sure DATABASE_URL points at the correct database (`fantasy_football`)
python scripts/import_nfl_schedule.py 2026 1   # load week 1 of 2026 season
python scripts/import_nfl_schedule.py 2026     # load entire season
```

You can automate this with a cron job or a GitHub Action. Example workflow
snippet:

```yaml
name: nfl-schedule
on:
  schedule:
    - cron: "0 0 * * MON" # every Monday
jobs:
  import:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - name: Install dependencies
        run: pip install -r backend/requirements.txt
      - name: Import schedule
        run: |
          cd backend
          python scripts/import_nfl_schedule.py $(date +%Y) # current year
```

## 📦 Dependency Maintenance

Keeping dependencies current is critical for security and stability. This
repo ships with a helper script and a scheduled check:

```bash
# from workspace root
python backend/scripts/check_dependencies.py
```

Install `pip-audit` in the active environment before running the script. It
reports outdated packages and known vulnerabilities and writes a summary to
`backend/dependency-report.md`. Use `--lock-file` to include the backend lock.

Automation is provided via `.github/workflows/dependency-check.yml`, which runs
the helper on the first of every month (and on demand). The workflow fails if
any outdated packages or audit advisories are found, making it easy to spot
when a maintenance action is needed. Alternatively you can schedule the
script yourself with cron or another task runner.

When the helper flags a major upgrade or security fix, update
`requirements.txt` and regenerate the lock file (`python -m pip freeze > backend/requirements-lock.txt`),
then run tests.
Dependabot or similar services are also encouraged; they can create PRs when
new versions hit PyPI or npm. Document any version constraints (e.g. the
Google Gemini client) directly in the requirements files so they persist.

---

### Pre‑commit hooks

Install [`pre-commit`](https://pre-commit.com/) and run the hooks before you
make a commit to catch dependency and import issues early:

```bash
# install once per environment
pip install pre-commit
# register the hooks
pre-commit install
# run manually against all files
pre-commit run --all-files
```

The configuration executes several checks:

> **Note:** the API allows requests from the Vite dev server by default. If
> you're still seeing CORS errors during local development, start the backend
> with `ALLOW_ALL_ORIGINS=1 uvicorn backend.main:app --reload` to permit any
> origin (useful when accessing via IP address or another host). Do **not**
> enable this in production.

- **pytest-collect:** installs Python dependencies and collects the backend
  test suite without running it; import errors (e.g. missing packages) will
  abort the commit.
- **dependency-audit:** runs `backend/scripts/check_dependencies.py --lock-file`
  to look for outdated packages or security advisories.
- **frontend-check:** `cd frontend && npm ci && npm run lint` – installs
  front-end dependencies and runs the linter to catch missing packages or
  syntax issues.

Additional pre-push hooks run slower tasks before code leaves your workstation:

- **unit-tests** – executes the full backend test suite (and installs required
  dependencies) so failing tests stop a push. This keeps the remote repo in a
  working state even if you forget to run `pytest` locally.
- **e2e-tests** – bootstraps the frontend and runs Cypress end-to-end tests.
  This provides early warning for integration regressions before CI takes over.

These pre-push checks are optional but recommended for developers with local
resources; you can skip them with `SKIP=unit-tests,e2e-tests git push` if the
run time becomes burdensome.

### Repository hygiene check

To verify docs/index consistency and naming/case conventions, run:

```bash
python -m scripts.repo_hygiene_check
```

This check is also wired into pre-commit and CI.

Frontend developers can also run the same check from `frontend/` with:

```bash
npm run repo:hygiene
```

From the repository root on Windows PowerShell:

```powershell
.\scripts\run_repo_hygiene.ps1
```

These hooks help prevent the CI errors you’ve seen when new items appear.

### Timed docs governance sweep

To enforce documentation review cadence (beyond formatting/link checks), run:

```bash
python -m scripts.docs_review_sweep --warn-days 14
```

This check reads `docs/governance/doc_review_registry.json` and fails when
governed documents are overdue for review.

A scheduled GitHub workflow also runs this sweep weekly:

- `.github/workflows/docs-governance-sweep.yml` (Monday 13:00 UTC)

- `frontend/cypress/` — Cypress e2e specs and support files
- `.github/workflows/ci.yml` — updated to run backend tests, frontend tests with coverage, and Cypress E2E job

See the `backend/` and `frontend/` folders for additional installation and usage details.

---

## Draft Value Database & Data Integration

This project now includes a database for fantasy football draft value information, sourced from multiple APIs and platforms. The database is designed to support draft analysis, player valuation, and integration with historical and current draft results.

### Minimum Fields:

- Key (for joining to player tables)
- Player Name
- Position
- Team
- Year
- Draft Value
- Bye Week

### Optional/Normalized Fields:

- Position Rank (e.g., WR2, RB1)
- Projected Points
- ADP (Average Draft Position)

### Data Sources:

- ESPN
- Yahoo ([Yahoo Draft Analysis](https://football.fantasysports.yahoo.com/f1/draftanalysis?type=salcap))
- Draftsharks ([Draftsharks ADP](https://www.draftsharks.com/adp/superflex/ppr/sleeper/12))

### Example API Integration Code

#### ESPN

```python
from espn_api.football import League
import pandas as pd

# Initialize connection
league = League(
	league_id=12345678,
	year=2025,
	espn_s2='YOUR_ESPN_S2_COOKIE',
	swid='YOUR_SWID_COOKIE'
)

# Fetch Top 300 Players
top_players = league.free_agents(size=300)

# Parse and export
draft_kit = []
for rank, player in enumerate(top_players, start=1):
	draft_kit.append({
		'Rank': rank,
		'Name': player.name,
		'Position': player.position,
		'Pro Team': player.proTeam,
		'Projected Points': player.projected_total_points
	})
df = pd.DataFrame(draft_kit)
print(df.head(15))
# df.to_json('draft_rankings_2025.json', orient='records')
```

#### Yahoo

```python
from yahoo_oauth import OAuth2
import pandas as pd

oauth = OAuth2(None, None, from_file='oauth2.json')
top_players = []
for start in range(0, 100, 25):
	url = f"https://fantasysports.yahooapis.com/fantasy/v2/game/nfl/players;sort=ADP;start={start}?format=json"
	response = oauth.session.get(url)
	if response.status_code == 200:
		data = response.json()
		try:
			players_data = data['fantasy_content']['game'][1]['players']
			for key in players_data.keys():
				if key != 'count':
					player_info = players_data[key]['player']
					name = player_info[0][2]['name']['full']
					position = player_info[0][4]['display_position']
					nfl_team = player_info[0][5]['editorial_team_abbr']
					adp = "N/A"
					for item in player_info[1:]:
						if 'average_pick' in item:
							adp = item['average_pick']
					top_players.append({
						'Name': name,
						'Position': position,
						'Team': nfl_team.upper(),
						'ADP': adp
					})
		except KeyError:
			print("Reached the end of the available player list or encountered an unexpected JSON structure.")
			break
	else:
		print(f"Failed to fetch data: {response.status_code}")
df = pd.DataFrame(top_players)
print(df.head(15))
```

#### Draftsharks

See [Draftsharks ADP](https://www.draftsharks.com/adp/superflex/ppr/sleeper/12) for manual or scripted data extraction.

---
