# TierList

English | [Français](README.fr.md)

TierList application made of two projects in a single git repository:

| Folder                            | Content                                                  | Tools                                 |
| --------------------------------- | -------------------------------------------------------- | ------------------------------------- |
| [`backend/`](backend/README.md)   | **FastAPI** API (Python 3.15+) + **PostgreSQL** (Docker) | uv, Ruff, pytest, SQLAlchemy, Alembic |
| [`frontend/`](frontend/README.md) | **React + TypeScript** with Vite                         | pnpm, ESLint, Prettier                |

The docs under `docs/` and `TODO.md` are in English only. What the product is and how it is played: [docs/product/product.md](docs/product/product.md), with its [game rules](docs/product/game-rules.md), [permissions](docs/product/permissions.md) and [roadmap](docs/product/roadmap.md). How the code is organized and where new code goes: [docs/technical/architecture.md](docs/technical/architecture.md). Accounts and sign-in: [docs/technical/authentication.md](docs/technical/authentication.md). Templates (model, API, purge): [docs/technical/templates.md](docs/technical/templates.md). Marketplace (search, sorts, likes, cursor pagination): [docs/technical/marketplace.md](docs/technical/marketplace.md). Real time in rooms (decision: WebSocket, reconnection, timers, scaling): [docs/technical/realtime.md](docs/technical/realtime.md). Tile images (formats, compression, S3 storage, SeaweedFS, moderation): [docs/technical/images.md](docs/technical/images.md). Results computation (median ranking, absent votes, worked examples): [docs/technical/results.md](docs/technical/results.md). Moderation (moderation log): [docs/technical/moderation.md](docs/technical/moderation.md). Test data for local development and staging: [docs/technical/seed-data.md](docs/technical/seed-data.md). Translations (French / English): [docs/technical/i18n.md](docs/technical/i18n.md). Visual identity (colors, type, shapes): [docs/technical/visual-identity.md](docs/technical/visual-identity.md). Emails (SMTP, Mailpit): [docs/technical/emails.md](docs/technical/emails.md). Error monitoring (Sentry): [docs/technical/monitoring.md](docs/technical/monitoring.md). Legal pages (privacy policy): [docs/technical/legal-pages.md](docs/technical/legal-pages.md). Search engines and link previews (tags, robots.txt, sitemap): [docs/technical/seo.md](docs/technical/seo.md). Versions and releases (`develop` → `main`): [docs/technical/releasing.md](docs/technical/releasing.md), changes in [CHANGELOG.md](CHANGELOG.md).

```
TierList/
├── backend/            # FastAPI API  → see backend/README.md
├── frontend/           # React app    → see frontend/README.md
│   └── .husky/         # Git pre-commit hook (for the whole repository)
├── compose.yaml        # Development PostgreSQL database, Mailpit inbox and SeaweedFS storage (Docker)
├── seaweedfs/          # SeaweedFS configuration (S3 identities), development and CI only
├── .github/            # CI workflow, Dependabot, pull request template
├── .claude/            # Shared Claude Code setup: hooks, skills, subagents, plugin
├── .mcp.json           # MCP servers for Claude Code: context7, playwright
├── .vscode/            # Shared VS Code settings (format on save, debug configurations…)
├── .editorconfig       # Encoding, line endings, indentation for every editor
├── .nvmrc              # Node.js version (24)
├── dev.sh              # Runs backend + frontend in dev mode (Git Bash, macOS, Linux)
├── dev.cmd / dev.ps1   # Same for PowerShell / cmd
├── docs/
│   ├── product/        # Business docs: product, game rules, permissions, roadmap
│   └── technical/      # Technical docs: architecture, authentication, templates, images, real time, games, results, testing guide, i18n, emails, legal pages, releasing, deployment
├── TODO.md                    # Manual steps left to do (deployment, decisions)
└── README.md / README.fr.md   # This file (English / French)
```

---

## 1. Prerequisites

| Tool                                           | Installation                                                                                                                                                                  | Check              |
| ---------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------ |
| **uv**                                         | Windows: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"`<br>macOS/Linux: `curl -LsSf https://astral.sh/uv/install.sh \| sh`             | `uv --version`     |
| **Node.js 26 LTS** (version in `.nvmrc`)       | Windows: `winget install OpenJS.NodeJS.LTS` — or https://nodejs.org                                                                                                           | `node --version`   |
| **pnpm**                                       | `npm install -g pnpm`                                                                                                                                                         | `pnpm --version`   |
| **Git**                                        | https://git-scm.com                                                                                                                                                           | `git --version`    |
| **Docker Desktop**                             | Windows: `winget install -e --id Docker.DockerDesktop` (requires WSL2, may need a reboot), then start Docker Desktop once — or https://www.docker.com/products/docker-desktop | `docker info`      |
| **gitleaks** (required by the pre-commit hook) | Windows: `winget install -e --id Gitleaks.Gitleaks` (then restart VS Code and the terminals)<br>macOS: `brew install gitleaks` — or https://github.com/gitleaks/gitleaks      | `gitleaks version` |

---

## 2. Installation (after cloning)

```bash
cd backend
uv sync           # creates backend/.venv and installs the Python dependencies

cd ../frontend
pnpm install      # installs the JS dependencies and enables the git hook

cd ..
cp backend/.env.example backend/.env   # then change the password in backend/.env
```

`backend/.env` (not committed) holds the PostgreSQL credentials: it is read both by the backend and by the Docker container.

---

## 3. Running the application in development

### Database (PostgreSQL in Docker)

Docker Desktop must be running. From the `TierList/` root:

| Action                                       | Command                                                                                                                                       |
| -------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| Start the database (waits until it is ready) | `docker compose up -d --wait`                                                                                                                 |
| Show its status / logs                       | `docker compose ps` / `docker compose logs db`                                                                                                |
| Read the emails sent by the backend          | Mailpit: http://localhost:8025 ([docs/technical/emails.md](docs/technical/emails.md))                                                         |
| Browse the uploaded images                   | SeaweedFS filer: http://localhost:8888/buckets/tierlist-images/ ([docs/technical/images.md](docs/technical/images.md#27-storage-and-serving)) |
| Stop it (data is kept)                       | `docker compose down`                                                                                                                         |
| Reset everything (⚠️ **deletes the data**)   | `docker compose down -v`                                                                                                                      |

The database keeps running in the background between dev sessions: no need to restart it every time. Check that the backend can reach it: http://127.0.0.1:8000/api/health/db → `{"status":"ok"}`.

### With a single command (recommended)

From the `TierList/` root, depending on your terminal:

| Terminal                   | Command     |
| -------------------------- | ----------- |
| **Git Bash**, macOS, Linux | `./dev.sh`  |
| PowerShell, cmd            | `.\dev.cmd` |

Starts the backend (http://127.0.0.1:8000) and the frontend (http://localhost:5173) in the same terminal, with auto-reload. **Ctrl+C stops both.**

- On first run, the script installs the dependencies if needed (`uv sync`, `pnpm install`).
- It first starts the Docker services, PostgreSQL, Mailpit and SeaweedFS (`docker compose up -d --wait`), and waits until they are ready. If Docker Desktop is not running, it stops with a clear message. To start without them: `./dev.sh --no-db` or `.\dev.cmd -NoDb`.
- Once the backend and the frontend answer, it opens the frontend, the API docs (http://127.0.0.1:8000/api/docs), Mailpit (http://localhost:8025) and the SeaweedFS filer on the images bucket (http://localhost:8888, these two not with `--no-db`) in the default browser. To skip it: `./dev.sh --no-open` or `.\dev.cmd -NoOpen`.
- If one of the two servers stops (error, crash…), the other one is stopped too.
- If port 8000 or 5173 is already in use, `dev.sh` refuses to start and tells you.
- In `dev.sh`, logs are prefixed with `[backend]` / `[frontend]`.

> ⚠️ In **Git Bash**, use `dev.sh`, not `dev.cmd`: Git Bash does not forward Ctrl+C properly to Windows scripts, and servers could keep running in the background.
> `.\dev.ps1` also works in PowerShell if script execution is allowed; `dev.cmd` bypasses that restriction for you.

### Separately, in two terminals

**Terminal 1 — backend** (http://127.0.0.1:8000, docs at `/api/docs`)

```bash
cd backend
uv run fastapi dev app/main.py
```

**Terminal 2 — frontend** (http://localhost:5173)

```bash
cd frontend
pnpm dev
```

The frontend calls the backend through `/api/...` (Vite proxy → port 8000, which serves its API under `/api` as in production): no CORS configuration is needed. Deployment: [deployment guide](docs/technical/deployment.md).

---

## 4. Code quality (automatic)

**In VS Code**: when opening the `TierList` folder, accept installing the recommended extensions (ESLint, Prettier, Ruff, Python, Python Debugger, Docker). Code is then fixed and formatted **on every save**:

- `.ts` / `.tsx` / `.json` / `.css` → Prettier + ESLint
- `.py` → Ruff

**Debugging in VS Code** (`.vscode/launch.json`, **Run and Debug** view, then F5):

- **Backend: FastAPI** starts uvicorn on port 8000 under the debugger: breakpoints in `backend/app/` stop the request. No auto-reload in this mode; stop `dev.sh` first, as the port is the same.
- **Frontend: Vitest (current file)** runs the tests of the open test file with breakpoints in the tests and in `frontend/src/`.

**Before each commit**, the `frontend/.husky/pre-commit` git hook runs:

1. `gitleaks` on the staged changes: the commit is refused if they contain a secret (key, password, token). The output shows the file, line and rule, with the secret masked. A false positive can be ignored with a `gitleaks:allow` comment on the line;
2. `lint-staged` on the modified frontend files (ESLint `--fix` + Prettier);
3. `ruff check` and `ruff format --check` on the backend.

If an error cannot be fixed automatically, the commit is blocked: fix it, then commit again.

**Commit messages** are checked by the `frontend/.husky/commit-msg` hook (commitlint, `frontend/commitlint.config.js`): they must follow Conventional Commits, `type(scope): summary` (e.g. `feat(backend): add the tier list API`), with a lowercase summary and body lines of 100 characters at most. Allowed types: `build`, `chore`, `ci`, `docs`, `feat`, `fix`, `perf`, `refactor`, `revert`, `style`, `test`.

Manual commands:

|                  | Backend (`cd backend`)      | Frontend (`cd frontend`) |
| ---------------- | --------------------------- | ------------------------ |
| Lint             | `uv run ruff check .`       | `pnpm lint`              |
| Fix              | `uv run ruff check . --fix` | `pnpm lint:fix`          |
| Format           | `uv run ruff format .`      | `pnpm format`            |
| Types            | `uv run pyright`            | `pnpm typecheck`         |
| Unused code      | —                           | `pnpm knip`              |
| Tests            | `uv run pytest`             | `pnpm test`              |
| Tests + coverage | `uv run pytest --cov=app`   | `pnpm test:coverage`     |
| End-to-end tests | —                           | `pnpm test:e2e`          |

Backend integration tests need the database, and SeaweedFS for the image storage tests: `docker compose up -d --wait` (otherwise they are skipped locally). The end-to-end tests (Playwright) run the real app in Chromium, Firefox and WebKit: they need the same services, the browsers (`pnpm exec playwright install chromium firefox webkit`, once) and the frontend build (`pnpm build`). How the tests work (tools, shared setup, commands): [docs/technical/testing.md](docs/technical/testing.md).

### Continuous integration (GitHub Actions)

`.github/workflows/ci.yml` runs on every pull request (including stacked PRs based on another work branch) and every push to `develop` and `main` (how the workflows chain, speed choices and how to keep the CI fast: [docs/technical/ci.md](docs/technical/ci.md)):

| Job          | Steps                                                                                                                                                                                                     |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Backend**  | `uv sync --locked`, Ruff (lint + format), Pyright, pytest with coverage against a PostgreSQL 17 service and the SeaweedFS of `compose.yaml`, on Python 3.15 (that of the production pods)                 |
| **Frontend** | `pnpm install --frozen-lockfile`, ESLint, Prettier, `tsc`, knip, Vitest with coverage, production build                                                                                                   |
| **Secrets**  | gitleaks on every commit of the PR (or of the push)                                                                                                                                                       |
| **E2E**      | one job per browser (Chromium, Firefox, WebKit): PostgreSQL, Mailpit and SeaweedFS, frontend build, Playwright tests `pnpm test:e2e --project=<browser>`; the `E2E` job sums them up (the required check) |

`.github/workflows/docs.yml` runs the **Docs** job on the same events: every README (and the CHANGELOG) has its English and French versions with their language switcher and, on a PR, both versions change together. The other docs are English-only. For a justified exception (e.g. a typo fixed in one language of a README), add the `skip-docs-sync` label to the PR and explain why. See [docs/technical/testing.md](docs/technical/testing.md#5-ci-script-tests-githubscripts).

- The run summary shows a **test report** for each job (result and duration of every test, failure details, skip reasons, slowest tests) and the coverage (no blocking threshold). Raw reports are kept as artifacts for 14 days. See [docs/technical/testing.md](docs/technical/testing.md#31-test-report-on-ci).
- The four jobs (`Backend`, `Frontend`, `Secrets`, `Docs`) are **required checks** on `develop` and `main`: a PR cannot be merged while CI fails. On `develop`, the `E2E` check is required too: it passes when every browser passed, or when the PR skipped them.
- On a PR, `Backend` and `Frontend` run only when the PR touches their part (job `Changed parts`): `frontend/` and `docs/` (checked by Prettier) for Frontend, `backend/` for Backend, both for `backend/openapi.json` and for any other file except Markdown. `E2E` runs as soon as one of them runs. A skipped job counts as passed. A push to `develop` or `main` always runs everything, since it deploys or releases.
- **Dependabot** (`.github/dependabot.yml`) opens weekly update PRs against `develop` for uv, pnpm, GitHub Actions and the Docker image.
- New PRs are pre-filled by `.github/pull_request_template.md`.

### Claude Code

The Claude Code setup in `.claude/settings.json` is shared with the whole team (`.claude/settings.local.json` stays personal). Its instructions for agents are in English only, like `AGENTS.md`.

- **Hooks** (`.claude/hooks/`, need Node.js, uv and the frontend dependencies):
  - after Claude edits a file, it is fixed and formatted like on save: Ruff for `backend/**/*.py`, ESLint + Prettier for frontend scripts, Prettier for frontend and `docs/` JSON, CSS, Markdown and HTML. An error that cannot be fixed automatically is sent back to Claude;
  - Claude cannot edit `.env` files (only `.env.example`), `uv.lock`, `pnpm-lock.yaml` or the generated API files `backend/openapi.json` and `frontend/src/api/schema.d.ts`;
  - reminders to follow `AGENTS.md` at session start, on each prompt and before each edit.
- **Skills** (`.claude/skills/`): `/api-sync` regenerates `openapi.json` and the frontend API types after a contract change; `/ship-check` runs the CI checks locally and the `AGENTS.md` review checklist, and reports the results; `/dependabot-review [PR...]` summarizes in French the changelog, the risks and the CI state of Dependabot PRs (all open ones by default).
- **Subagents** (`.claude/agents/`, read-only): `security-reviewer` (authorization, sessions, uploads, rooms, moderation) and `i18n-docs-reviewer` (translations, bilingual docs, testing guide, privacy policy, seed data).
- **Plugin**: `claude-code-setup` (Anthropic directory) recommends other automations for the project; ask Claude for "automation recommendations".
- **MCP servers** (`.mcp.json`, approved once by each developer when Claude Code starts):
  - `context7`: documentation of the library versions the project uses, read before using an API the code does not use yet;
  - `playwright`: drives Chrome (in-memory profile) on the local app only (`127.0.0.1:5173`, SeaweedFS, Mailpit), to check a frontend change in a real browser, also from `/ship-check`. It needs the frontend dependencies and Chrome (otherwise `npx playwright install chrome`).

---

## 5. Adding a package

|                | Backend (`cd backend`)   | Frontend (`cd frontend`) |
| -------------- | ------------------------ | ------------------------ |
| Dependency     | `uv add <package>`       | `pnpm add <package>`     |
| Dev dependency | `uv add --dev <package>` | `pnpm add -D <package>`  |
| Remove         | `uv remove <package>`    | `pnpm remove <package>`  |

More details in [backend/README.md](backend/README.md) and [frontend/README.md](frontend/README.md).

---

## 6. Git

- A single repository for the whole project, main branch `main`.
- Commit the lock files (`backend/uv.lock`, `frontend/pnpm-lock.yaml`).
- `.venv/`, `node_modules/` and `dist/` are ignored.
- After a `git pull`: run `uv sync` in `backend/` and `pnpm install` in `frontend/` if dependencies changed.
- To publish on GitHub: create an empty repository, then
  ```bash
  git remote add origin https://github.com/<user>/TierList.git
  git push -u origin main
  ```

---

## 7. License

Proprietary code, **all rights reserved**: no reuse, copying, modification or redistribution without the author's written permission. See [LICENSE](LICENSE).
