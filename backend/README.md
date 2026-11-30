# TierList — FastAPI backend

English | [Français](README.fr.md)

Python backend built with [FastAPI](https://fastapi.tiangolo.com/), managed with the [uv](https://docs.astral.sh/uv/) package and project manager.

> This folder is part of the [TierList](../README.md) repository. **All commands below are run from the `backend/` folder** (`cd backend`).

---

## 1. Prerequisites

- **uv** (it installs and manages Python itself if needed)
- Python **3.15+**, the version of the production pods (pinned in `.python-version`)

### Installing uv

**Windows (PowerShell)**:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**macOS / Linux**:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Then restart your terminal and check:

```bash
uv --version
```

---

## 2. Installing the project

From the `backend/` folder:

```bash
uv sync
```

This command:

- creates the `.venv/` virtual environment if it does not exist;
- installs all dependencies (dev ones included) at the exact versions of `uv.lock`.

### Activating the virtual environment (optional)

With `uv run`, activation is **not needed**: uv uses `.venv` automatically.
If you still want to activate it (e.g. to call `python` or `fastapi` directly):

| System               | Command                      |
| -------------------- | ---------------------------- |
| Windows (PowerShell) | `.venv\Scripts\Activate.ps1` |
| Windows (cmd)        | `.venv\Scripts\activate.bat` |
| macOS / Linux        | `source .venv/bin/activate`  |

To deactivate it: `deactivate`.

> VS Code is already configured (`.vscode/settings.json` at the root) to use `backend/.venv`. Otherwise: `Ctrl+Shift+P` → _Python: Select Interpreter_.

---

## 3. Running the server

**Development mode** (auto-reload on every change):

```bash
uv run fastapi dev app/main.py
```

**Production mode**:

```bash
uv run fastapi run app/main.py
```

Change the port / host:

```bash
uv run fastapi dev app/main.py --port 8080 --host 0.0.0.0
```

Once running:

- API: http://127.0.0.1:8000/api
- Interactive documentation (Swagger): http://127.0.0.1:8000/api/docs
- ReDoc documentation: http://127.0.0.1:8000/api/redoc

The API is served under `/api` (`app.main:app` mounts it; [deployment guide](../docs/technical/deployment.md)). The frontend calls it through the Vite proxy: a request to `http://localhost:5173/api/auth/me` is forwarded unchanged to `http://127.0.0.1:8000/api/auth/me`. The backend must therefore run on port **8000** during frontend development.

---

## 4. Managing packages

> ⚠️ Do not use `pip install` directly: always go through `uv` so that `pyproject.toml` and `uv.lock` stay up to date.

| Action                                  | Command                                              |
| --------------------------------------- | ---------------------------------------------------- |
| Add a package                           | `uv add <package>` (e.g. `uv add sqlalchemy`)        |
| Add a specific version                  | `uv add "sqlalchemy>=2.0"`                           |
| Add a dev package (tests, lint…)        | `uv add --dev <package>` (e.g. `uv add --dev ruff`)  |
| Remove a package                        | `uv remove <package>`                                |
| Upgrade a package                       | `uv lock --upgrade-package <package>` then `uv sync` |
| Upgrade all packages                    | `uv lock --upgrade` then `uv sync`                   |
| Show the dependency tree                | `uv tree`                                            |
| List installed packages                 | `uv pip list`                                        |
| Reinstall from the lockfile             | `uv sync`                                            |
| Install without dev dependencies (prod) | `uv sync --no-dev`                                   |

Run any command inside the project environment:

```bash
uv run python script.py
uv run <command>
```

---

## 5. Tests

```bash
uv run pytest
```

Verbose mode: `uv run pytest -v` — with coverage: `uv run pytest --cov=app`

How the tests work (fixtures, integration tests, writing a new test): [testing guide](../docs/technical/testing.md).

### Integration tests (real PostgreSQL)

Tests under `tests/integration/` (marker `integration`) run against a real PostgreSQL:

- Start the database first: `docker compose up -d --wait` (from the repository root).
- They use a dedicated `<POSTGRES_DB>_test` database (e.g. `tierlist_test`), created automatically, with the Alembic migrations applied: **development data is never touched**.
- Each test runs in a transaction that is rolled back at the end.
- If PostgreSQL is not reachable, they are **skipped** locally, but they **fail** on CI.

| Action                 | Command                              |
| ---------------------- | ------------------------------------ |
| Unit tests only        | `uv run pytest -m "not integration"` |
| Integration tests only | `uv run pytest -m integration`       |

---

## 6. Lint and formatting (Ruff)

[Ruff](https://docs.astral.sh/ruff/) is both the linter and the formatter. It is configured in `pyproject.toml` (`[tool.ruff]` section).

| Action                                       | Command                        |
| -------------------------------------------- | ------------------------------ |
| Analyze the code                             | `uv run ruff check .`          |
| Fix automatically                            | `uv run ruff check . --fix`    |
| Format the code                              | `uv run ruff format .`         |
| Check formatting without changing files (CI) | `uv run ruff format . --check` |

The `pre-commit` git hook (see the [root README](../README.md)) automatically runs `ruff check` and `ruff format --check` before each commit. To fix things before committing:

```bash
uv run ruff check . --fix && uv run ruff format .
```

> In VS Code, install the **Ruff** extension (`charliermarsh.ruff`) to get linting and formatting on save.

### Type checking (Pyright)

```bash
uv run pyright
```

Configured in `pyproject.toml` (`[tool.pyright]`, `standard` mode, on `app/`, `tests/` and `migrations/`). Also run by CI.

---

## 7. Project structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py            # FastAPI entry point: API under /api (health, routers), frontend build, lifespan
│   ├── api/
│   │   ├── dependencies.py # Shared dependencies (get_auth_service, get_current_user)
│   │   └── routes/auth.py # /auth routes: register, login, refresh, logout, me
│   ├── constants/         # Fixed values: auth.py, google.py, error_codes.py (ErrorCode), messages.py (API texts), logging.py
│   ├── exceptions/        # Domain exceptions: auth.py, google.py; http.py (AppHTTPException)
│   ├── core/
│   │   ├── config.py      # Configuration read from .env (pydantic-settings)
│   │   ├── errors.py      # Single error format (ErrorResponse, HTTPException, 422 and 500 handlers)
│   │   ├── logging.py     # Application logging (LOG_LEVEL, uvicorn format)
│   │   ├── monitoring.py  # Sentry error monitoring (SENTRY_DSN)
│   │   └── security.py    # Password hashing (Argon2id), JWT access tokens, refresh tokens
│   ├── models/            # SQLAlchemy models, one per file: user.py, refresh_token.py, oauth_account.py…
│   ├── repositories/      # Database queries (users, refresh_tokens, oauth_accounts)
│   ├── schemas/auth.py    # Pydantic request / response models of /auth
│   ├── services/          # Business rules (auth.py: AuthService) and Google client (google_oauth.py)
│   └── db/
│       ├── base.py        # Base class for SQLAlchemy models
│       └── session.py     # Engine, session (FastAPI dependency), database ping
├── migrations/            # Alembic migrations (env.py, versions/)
├── scripts/
│   ├── export_openapi.py  # Writes the API contract to openapi.json
│   ├── set_super_admin.py # Grants or revokes the super admin role (local development)
│   └── seed.py            # Fills the local or staging database with test data (docs/technical/seed-data.md)
├── tests/
│   ├── test_main.py       # Unit tests with TestClient (no real database)
│   ├── test_errors.py     # Error format tests (500, 422, HTTPException, error codes)
│   ├── test_security.py   # Password, JWT and refresh token primitives
│   ├── test_google_oauth.py # Google client (PKCE, id_token check), without network
│   └── integration/       # Tests against a real PostgreSQL (database <POSTGRES_DB>_test)
├── .env.example           # .env template (PostgreSQL credentials)
├── alembic.ini            # Alembic configuration
├── .python-version        # Python version used by uv
├── pyproject.toml         # Project metadata + dependencies
├── openapi.json           # API contract (generated, committed)
├── uv.lock                # Exact locked versions (to commit)
└── README.md / README.fr.md   # This file (English / French)
```

---

## 8. Good practices

- **Commit** `pyproject.toml`, `uv.lock` and `.python-version`.
- **Do not commit** `.venv/` (already in `.gitignore`).
- After a `git pull`, run `uv sync` to get up to date.
- Change the Python version: `uv python pin 3.12` then `uv sync`.
- **Do not commit** `.env`: only `.env.example` is versioned.

---

## 9. Database (PostgreSQL + SQLAlchemy + Alembic)

The database runs in Docker (`compose.yaml` at the repository root, see the [root README](../README.md)). The backend connects to it with **SQLAlchemy 2** and the **psycopg 3** driver.

### Configuration

Copy `.env.example` to `.env` (in `backend/`) and adjust the values:

| Variable                                | Purpose                                                                                                                                                                      | Default                                          |
| --------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| `POSTGRES_USER`                         | User                                                                                                                                                                         | — (required)                                     |
| `POSTGRES_PASSWORD`                     | Password                                                                                                                                                                     | — (required)                                     |
| `POSTGRES_DB`                           | Database name                                                                                                                                                                | — (required)                                     |
| `POSTGRES_HOST`                         | Host as seen from the backend                                                                                                                                                | `127.0.0.1`                                      |
| `POSTGRES_PORT`                         | Port                                                                                                                                                                         | `5432`                                           |
| `DATABASE_CONNECT_TIMEOUT_SECONDS`      | Maximum time to connect to the database, in seconds                                                                                                                          | `3`                                              |
| `LOG_LEVEL`                             | Application log level: `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL` (case-insensitive)                                                                                  | `INFO`                                           |
| `JWT_SECRET_KEY`                        | Key signing the access tokens, 32 characters minimum, different in each environment. Generate one with `uv run python -c "import secrets; print(secrets.token_urlsafe(48))"` | — (required)                                     |
| `ACCESS_TOKEN_TTL_MINUTES`              | Access token lifetime, in minutes                                                                                                                                            | `15`                                             |
| `REFRESH_TOKEN_TTL_DAYS`                | Refresh token lifetime, in days                                                                                                                                              | `30`                                             |
| `PASSWORD_MIN_LENGTH`                   | Minimum password length at registration (at most 128); the 422 states it                                                                                                     | `8`                                              |
| `RECENT_AUTHENTICATION_MAX_AGE_MINUTES` | Account created with Google: maximum age of the sign-in to delete the account                                                                                                | `5`                                              |
| `EMAIL_VERIFICATION_TTL_HOURS`          | Validity of the email confirmation link, in hours                                                                                                                            | `24`                                             |
| `PASSWORD_RESET_TTL_MINUTES`            | Validity of the password reset link, in minutes                                                                                                                              | `30`                                             |
| `EMAIL_COOLDOWN_SECONDS`                | Minimum time between two emails of the same type for one account (prevents flooding a mailbox)                                                                               | `60`                                             |
| `ACCOUNT_EXPORT_COOLDOWN_SECONDS`       | Minimum time between two exports of the data of one account, in seconds                                                                                                      | `60`                                             |
| `AUTH_COOKIE_SECURE`                    | Refresh cookie sent over HTTPS only; set `false` locally (HTTP)                                                                                                              | `true`                                           |
| `AUTH_COOKIE_PATH`                      | Refresh cookie path: the authentication routes, under `/api`                                                                                                                 | `/api/auth`                                      |
| `DELETED_TEMPLATE_RETENTION_DAYS`       | Days a deleted template stays in the database before being purged                                                                                                            | `30`                                             |
| `MODERATION_LOG_RETENTION_DAYS`         | Days an entry of the moderation log is kept (3 years, announced by the privacy policy)                                                                                       | `1095`                                           |
| `ROOM_DEFAULT_TIMER_SECONDS`            | Timer per item of a new room, in seconds (5 to 300)                                                                                                                          | `30`                                             |
| `ROOM_DEFAULT_COOLDOWN_SECONDS`         | Final cooldown of a new room, in seconds (10 to 600)                                                                                                                         | `60`                                             |
| `GUEST_LINK_TTL_DAYS`                   | Validity of a guest's personal link, in days (30 at most)                                                                                                                    | `30`                                             |
| `ROOM_COOKIE_PATH`                      | Path of the room routes (under `/api`), base of the guest cookie                                                                                                             | `/api/rooms`                                     |
| `ROOM_HEARTBEAT_INTERVAL_SECONDS`       | Real-time channel: ping after this silence of the client, in seconds                                                                                                         | `10`                                             |
| `ROOM_HEARTBEAT_TIMEOUT_SECONDS`        | Real-time channel: socket closed without pong within this delay, in seconds                                                                                                  | `5`                                              |
| `ROOM_PRESENCE_GRACE_SECONDS`           | A participant becomes disconnected this long after their last socket closed, in seconds                                                                                      | `3`                                              |
| `ROOM_AUTH_TIMEOUT_SECONDS`             | Real-time channel: delay of the auth message, in seconds                                                                                                                     | `5`                                              |
| `IMAGE_UPLOAD_MAX_BYTES`                | Maximum size of an uploaded tile image, in bytes; Cloudflare accepts bodies up to 100 MB                                                                                     | `10485760` (10 MiB)                              |
| `IMAGE_MAX_SOURCE_PIXELS`               | Maximum number of pixels of the decoded image (protection against decompression bombs)                                                                                       | `40000000`                                       |
| `GOOGLE_CLIENT_ID`                      | OAuth client ID of the Google Cloud Console (Web application); without it, Google sign-in is disabled                                                                        | — (optional)                                     |
| `GOOGLE_CLIENT_SECRET`                  | Secret of that client                                                                                                                                                        | — (optional)                                     |
| `GOOGLE_REDIRECT_URI`                   | Callback URL, identical to an authorized redirect URI of the client                                                                                                          | `http://localhost:5173/api/auth/google/callback` |
| `GOOGLE_LOGIN_ATTEMPT_TTL_MINUTES`      | Time allowed on Google's page before the sign-in attempt expires                                                                                                             | `10`                                             |
| `GOOGLE_HTTP_TIMEOUT_SECONDS`           | Timeout of the calls to Google (code exchange, public keys)                                                                                                                  | `10`                                             |
| `FRONTEND_DIST`                         | Vite build served by FastAPI; absent in development (Vite serves the frontend)                                                                                               | `frontend_dist/` next to `backend/`              |
| `APP_RELEASE`                           | Running version, reported by `/api/health`; written by the deployment                                                                                                        | `dev`                                            |
| `MAINTENANCE_ENABLED`                   | Nightly purges (deleted templates, unused images) in the app process                                                                                                         | `true`                                           |
| `MAINTENANCE_HOUR_UTC`                  | Hour of the nightly purges, UTC (0 to 23)                                                                                                                                    | `3`                                              |

Emails (`SMTP_*`, `EMAIL_FROM`, `FRONTEND_BASE_URL`, all optional) are described in the [emails guide](../docs/technical/emails.md). Authentication is described in the [authentication guide](../docs/technical/authentication.md), templates, their purge and the creation limit (`TEMPLATES_CREATED_PER_HOUR_MAX`) in the [templates guide](../docs/technical/templates.md), rooms, their default durations (`ROOM_DEFAULT_*`) and the guests (`GUEST_LINK_TTL_DAYS`, `ROOM_COOKIE_PATH`) in the [rooms guide](../docs/technical/rooms.md), the real-time channel (`ROOM_HEARTBEAT_*`, `ROOM_PRESENCE_GRACE_SECONDS`, `ROOM_AUTH_TIMEOUT_SECONDS`) in the [real-time guide](../docs/technical/realtime.md#3-in-the-code), tile images, their S3 storage (`IMAGE_S3_*`, `IMAGE_PUBLIC_BASE_URL`; SeaweedFS values in `.env.example`), the upload limit (`IMAGE_UPLOADS_PER_HOUR_MAX`) and the garbage collection (`UNUSED_IMAGE_RETENTION_DAYS`) in the [images guide](../docs/technical/images.md#24-limits-and-settings). Since the PostgreSQL container also reads `.env`, the authentication variables are passed to it too: harmless, as it ignores them.

The same file is read by the PostgreSQL container: changing the password **after** the volume was created has no effect on an existing database (you then need `docker compose down -v`, which deletes the data).

### Health probes

`GET /api/health` only says the application is running (`200 {"status": "ok", "release": "<APP_RELEASE>"}`), without touching the database: use it as the liveness probe of the hosting, so that a database outage does not make them restart a working application.

`GET /api/health/db` runs `SELECT 1`: `200 {"status": "ok", "release": …}` if the database answers, otherwise `503 {"detail": "Database unavailable", "code": "database_unavailable"}` (the detailed error is in the backend logs).

### Migrations (Alembic)

| Action                              | Command                                                   |
| ----------------------------------- | --------------------------------------------------------- |
| Create a migration from the models  | `uv run alembic revision --autogenerate -m "description"` |
| Apply migrations                    | `uv run alembic upgrade head`                             |
| Revert the last migration           | `uv run alembic downgrade -1`                             |
| Show the database's current version | `uv run alembic current`                                  |

Models must inherit from `app.db.base.Base` and be imported by `migrations/env.py` to be detected by `--autogenerate`. **Always review** a generated migration before applying it.

Constraint and index names follow the naming convention of `app/db/base.py` (`pk_users`, `uq_users_email`, `fk_refresh_tokens_user_id_users`, `ix_refresh_tokens_user_id`…): a migration can refer to them by name without guessing what PostgreSQL chose.

`tests/integration/test_migrations.py` fails when the models and the migrations no longer describe the same schema, or when a migration cannot be rolled back.

### Super admin role (local)

Super admins moderate the application ([authentication guide](../docs/technical/authentication.md#super-admins)). The role is never granted by the API: in local development, give it to an existing account with

```bash
uv run python scripts/set_super_admin.py alice@example.com            # grant
uv run python scripts/set_super_admin.py alice@example.com --revoke   # revoke
```

The email is case-insensitive; an unknown email exits with code `1`. Reload the page to see the moderation link. In staging and production, use the SQL command of the [deployment guide](../docs/technical/deployment.md#512-super-admins).

---

## 10. Logging

Application logs (loggers under `app`, e.g. `logging.getLogger(__name__)` in `app/...`) are configured by `app/core/logging.py`:

- written to stderr with the **same format as uvicorn**, plus the logger name: `ERROR:    app.main - Échec de la connexion à la base de données`;
- level set by `LOG_LEVEL` (in `.env` or the environment, default `INFO`); an invalid value stops the application at startup with a clear error;
- uvicorn's own logs keep their configuration: use `--log-level` on `fastapi dev` / `fastapi run` to change them;
- `ERROR` logs are also sent to Sentry when `SENTRY_DSN` is set (`SENTRY_ENVIRONMENT`, `SENTRY_TRACES_SAMPLE_RATE`; `app/core/monitoring.py`): see the [monitoring guide](../docs/technical/monitoring.md).

---

## 11. API contract (OpenAPI)

`openapi.json` is a snapshot of the API contract: the OpenAPI schema FastAPI builds from the routes and Pydantic models (the same one behind `/docs`). It is committed, so every PR shows whether it changes the API, and the frontend **generates its TypeScript types** from it (`pnpm gen:api`) instead of copying them by hand.

When you add or change a route or a Pydantic schema:

1. `uv run python scripts/export_openapi.py` (in `backend/`) updates `openapi.json`;
2. `pnpm gen:api` (in `frontend/`) regenerates the TypeScript types;
3. fix any `pnpm typecheck` error: it shows the frontend code affected by the change;
4. commit `backend/openapi.json` and `frontend/src/api/schema.d.ts` together.

If you forget step 1, the backend test `test_openapi_schema_is_up_to_date` fails; if you forget step 2, the CI step "Check API types are up to date" fails.

---

## 12. Error format

Every error response of the API has the same JSON shape, `ErrorResponse` (`app/core/errors.py`), exposed in the OpenAPI contract:

```json
{
  "detail": "Invalid request",
  "code": "validation_error",
  "errors": [
    {
      "field": "body.password",
      "message": "…",
      "code": "password_too_short",
      "params": { "min_length": 8 }
    }
  ]
}
```

- `code`: stable, machine-readable error code. **The frontend translates the error from `code` and `params`**: it does not display `detail`.
- `params` (optional): values used by the translation (e.g. `min_length`).
- `detail`: English text for developers and logs only.

| Case                                                            | Status        | Body                                                                                                                                                                                                                         |
| --------------------------------------------------------------- | ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `AppHTTPException` raised by a route (`app/exceptions/http.py`) | the one given | `detail` + its `code` (an `ErrorCode`) + optional `params`; headers kept (`WWW-Authenticate`, `set-cookie`)                                                                                                                  |
| Other `HTTPException` (e.g. FastAPI's 404/405)                  | the one given | `detail` + `code: "http_error"`                                                                                                                                                                                              |
| Invalid request (path, query, body)                             | `422`         | `code: "validation_error"` + `errors`: one entry per invalid field (`field` = location, `message`, `code` = Pydantic error type such as `missing` or `string_too_short`, `params` = its scalar context such as `min_length`) |
| Unexpected exception                                            | `500`         | `{"detail": "Internal server error", "code": "internal_error"}`: no internal detail is sent to the client; the error is logged with its traceback, method and path                                                           |

Error codes (`ErrorCode`, `app/constants/error_codes.py`):

| Code                              | Status          | Meaning                                                                                                                            |
| --------------------------------- | --------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| `internal_error`                  | 500             | Unexpected error                                                                                                                   |
| `validation_error`                | 422             | Invalid request (see `errors`)                                                                                                     |
| `http_error`                      | any             | `HTTPException` without a dedicated code                                                                                           |
| `database_unavailable`            | 503             | `GET /health/db`: the database does not answer                                                                                     |
| `not_authenticated`               | 401 / WS `4401` | Missing or invalid access token (realtime channel: no `auth` in time, or banned account)                                           |
| `email_already_registered`        | 409             | Registration with an email already used                                                                                            |
| `invalid_credentials`             | 401             | Wrong email or password                                                                                                            |
| `session_expired`                 | 401             | Expired or revoked refresh token (no cookie at all: `204`)                                                                         |
| `incorrect_password`              | 403             | Wrong password when deleting the account                                                                                           |
| `reauthentication_required`       | 403             | Google account whose last sign-in is too old to confirm the deletion                                                               |
| `invalid_token`                   | 400             | Link received by email invalid, expired, or no longer matching the account                                                         |
| `password_too_short`              | 422 (field)     | Password shorter than `PASSWORD_MIN_LENGTH`; `params.min_length`                                                                   |
| `email_not_verified`              | 403             | Template made public by an account whose email is not confirmed                                                                    |
| `template_not_found`              | 404 / 409       | Template unknown, deleted or owned by another user (indistinguishable); `409` when a game starts with a template deleted meanwhile |
| `image_unsupported_format`        | 415             | `POST /images`: not a JPEG, PNG or WebP image, or unreadable                                                                       |
| `image_too_large`                 | 413             | `POST /images`: file over `IMAGE_UPLOAD_MAX_BYTES`; `params.max_bytes`                                                             |
| `image_too_many_pixels`           | 422             | `POST /images`: decoded image over `IMAGE_MAX_SOURCE_PIXELS`                                                                       |
| `image_upload_limit_reached`      | 429             | `POST /images`: `IMAGE_UPLOADS_PER_HOUR_MAX` reached; `params.max_uploads`                                                         |
| `template_creation_limit_reached` | 429             | `POST /templates` and template copy: `TEMPLATES_CREATED_PER_HOUR_MAX` reached; `params.max_templates`                              |
| `image_not_found`                 | 404             | Tile `image_id` unknown or of another user                                                                                         |
| `tile_empty`                      | 422             | Tile without text nor image                                                                                                        |
| `super_admin_required`            | 403             | Route reserved to a super admin                                                                                                    |
| `account_not_found`               | 404             | Moderation: unknown account                                                                                                        |
| `account_banned`                  | 403             | Sign-in of an account banned for good; `params.reason`                                                                             |
| `account_banned_until`            | 403             | Sign-in of an account banned until a date; `params.reason`, `params.ends_at`                                                       |
| `cannot_ban_super_admin`          | 409             | A super admin or the official account cannot be banned                                                                             |
| `account_not_banned`              | 409             | Lifting a ban on an account that has none                                                                                          |
| `ban_end_in_past`                 | 422             | End of a ban not in the future                                                                                                     |
| `template_has_no_tiles`           | 409             | Room created, game started, or template made public, with a template without tiles                                                 |
| `template_hidden`                 | 409             | Room created, game started, or template made public, with a template hidden by the moderation                                      |
| `template_moderation_conflict`    | 409             | Moderation action that does not fit the state of the template                                                                      |
| `tier_not_found`                  | 404             | Unknown tier of the template (or of the game when placing)                                                                         |
| `last_tier`                       | 409             | Deleting the last tier of a template                                                                                               |
| `tile_not_found`                  | 404             | Unknown tile of the template                                                                                                       |
| `tile_limit_reached`              | 409             | Template already at its tile limit; `params.max_tiles`                                                                             |
| `tag_limit_reached`               | 409             | Template already at its tag limit; `params.max_tags`                                                                               |
| `official_template_locked`        | 409             | Another super admin holds the edit lease of the official template (`params.editor`), or the caller does not hold it                |
| `template_not_published`          | 409             | Featuring an official template that is a draft                                                                                     |
| `room_not_found`                  | 404 / WS `4404` | Unknown or closed room code                                                                                                        |
| `room_not_joined`                 | 403             | Reading a room without a seat in it                                                                                                |
| `room_admin_required`             | 403             | Action reserved to the room admin                                                                                                  |
| `room_settings_locked`            | 409             | Setting changed during a game (only late arrivals can be)                                                                          |
| `room_full`                       | 409             | Room already full; `params.max_participants`                                                                                       |
| `room_locked`                     | 409             | Joining during a game whose room is locked                                                                                         |
| `nickname_taken`                  | 409             | Guest nickname already used in the room                                                                                            |
| `guest_link_invalid`              | 404             | Guest personal link expired, or its room closed                                                                                    |
| `participant_not_found`           | 404             | Unknown participant of the room                                                                                                    |
| `cannot_remove_room_admin`        | 409             | Removing the room admin from their room                                                                                            |
| `room_banned`                     | 403 / WS `4411` | Account or browser banned from the room                                                                                            |
| `ban_not_found`                   | 404             | Unknown ban of the room                                                                                                            |
| `invalid_message`                 | WS `4400`       | Realtime channel: message that is not expected                                                                                     |
| `heartbeat_timeout`               | WS `4408`       | Realtime channel: no answer to the heartbeat                                                                                       |
| `removed_from_room`               | WS `4410`       | Realtime channel: removed by the room admin (or account deleted)                                                                   |
| `room_closed`                     | WS `4412`       | Realtime channel: the room was closed                                                                                              |
| `game_in_progress`                | 409             | Starting a game while another one is in progress                                                                                   |
| `no_placing_participant`          | 409             | Starting a game where nobody places the items                                                                                      |
| `round_not_in_progress`           | 409             | Placing, or moving on, when no round is in progress                                                                                |
| `not_a_placing_participant`       | 403             | The room admin who does not play places an item                                                                                    |
| `item_not_current`                | 409             | Placing an item that is not the one of the current round                                                                           |
| `item_not_in_game`                | 404             | Placing, during the final touches, an item that is not in the game                                                                 |
| `cooldown_not_in_progress`        | 409             | Ending the final touches when they are not in progress                                                                             |
| `cooldown_over`                   | 409             | Placing after the end of the final touches                                                                                         |
| `results_not_found`               | 404             | Unknown results link (or game hidden by the moderation)                                                                            |
| `image_moderation_conflict`       | 409             | Moderation action that does not fit the status of the image                                                                        |
| `report_target_not_found`         | 404             | Reporting a content that is unknown or already removed                                                                             |
| `report_already_open`             | 409             | Content already reported by the same person                                                                                        |
| `report_details_required`         | 422             | Reason `other` without details                                                                                                     |
| `report_limit_reached`            | 429             | Report limit per hour reached; `params.max_reports`                                                                                |
| `reports_not_open`                | 404             | Dismissing a content that has no open report                                                                                       |
| `nickname_not_found`              | 404             | Removing a nickname of no account nor guest                                                                                        |
| `game_not_found`                  | 404             | Moderation: unknown closed game                                                                                                    |
| `game_moderation_conflict`        | 409             | Moderation action that does not fit the status of the game                                                                         |
| `images_hiding_in_progress`       | 409             | `POST /moderation/accounts/{id}/hide-images` while a batch of the same account runs                                                |

For expected errors (not found, conflict…), raise an `AppHTTPException` with an `ErrorCode` and an English `detail` (`app/constants/messages.py`), and let unexpected errors reach the generic handler: never catch `Exception` in a route just to return a 500. **A new error code must be translated in every frontend language.** On the frontend, `ApiError` exposes `status`, `body`, and `detail` as its `message`.
