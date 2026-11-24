# DevOps Practice API — URL Shortener

A small but complete **FastAPI** web application — a URL shortener with a web UI —
built to be the "workload" you practice **DevOps** on: containerizing it, building
CI/CD pipelines, deploying it to Kubernetes, and monitoring it.

> The application code is finished and fully tested. The DevOps infrastructure files
> (Dockerfile, CI workflows, Kubernetes manifests, …) are **intentionally left out**
> so you can build them yourself — see [DevOps exercises](#devops-exercises).

---

## Table of contents

1. [Features](#features)
2. [Tech stack](#tech-stack)
3. [Project structure](#project-structure)
4. [Quick start](#quick-start)
5. [Using the web UI](#using-the-web-ui)
6. [API reference](#api-reference)
7. [Configuration](#configuration)
8. [Database & migrations](#database--migrations)
9. [Security](#security)
10. [Testing & linting](#testing--linting)
11. [Troubleshooting](#troubleshooting)
12. [Known limitations](#known-limitations)
13. [DevOps exercises](#devops-exercises)

---

## Features

**URL shortener**
- Turn a long URL into a short link like `http://localhost:8000/r/aB3xY9`.
- Optional **custom alias** (e.g. `/r/summer-sale`) instead of a random code.
- **Click counting** — every visit to a short link is counted (safely, even under
  concurrent traffic).
- Optional **expiry date** — after it, the link answers `410 Gone`.
- **Enable / disable** a link without deleting it.
- **Pagination** with a total count for the link list.
- Rejects target URLs that point at `localhost` or private/internal IP addresses.

**Web UI** — a single page at `/` to create, copy, enable/disable and delete links.

**Production-style plumbing**
- **API key authentication** for the management API (`X-API-Key` header).
- **Rate limiting** per client IP (HTTP `429` when exceeded).
- **Consistent JSON errors** — every error has the same shape.
- **Database migrations** with Alembic, applied automatically at startup.
- **Health probes** for Kubernetes: `/healthz` (liveness) and `/readyz` (readiness).
- **Prometheus metrics** at `/metrics`.
- **12-factor configuration** — everything is set through environment variables.
- **Logging** as plain text (local) or JSON (production).
- **SQLite** by default (zero setup); switch to **PostgreSQL** with one variable.
- **45 automated tests** (pytest) and linting (ruff).

> There is also a small demo resource, **items** (`/api/v1/items`), left over from the
> original project template. It is a plain CRUD example, is not shown in the web UI,
> and can be used as a reference for how models, schemas and routers fit together.

---

## Tech stack

| Purpose            | Tool                                                         |
| ------------------ | ------------------------------------------------------------ |
| Language           | Python 3.12                                                  |
| Web framework      | [FastAPI](https://fastapi.tiangolo.com/) + Uvicorn           |
| Database / ORM     | SQLAlchemy 2 (SQLite by default, PostgreSQL supported)       |
| Migrations         | Alembic                                                      |
| Validation/config  | Pydantic v2, pydantic-settings                               |
| Rate limiting      | slowapi                                                      |
| Metrics            | prometheus-fastapi-instrumentator                            |
| Package manager    | [uv](https://docs.astral.sh/uv/)                             |
| Tests / lint       | pytest, ruff                                                 |
| Web UI             | Plain HTML + CSS + JavaScript (no build step)                |

---

## Project structure

```
app/
  main.py            # Creates the FastAPI app: routers, /metrics, web UI, startup logic
  config.py          # All settings, read from environment variables / .env
  database.py        # SQLAlchemy engine, session factory, get_db dependency
  models.py          # Database tables: Item, ShortLink
  schemas.py         # Request/response models (validation rules live here)
  crud.py            # Database operations (create, read, update, delete)
  security.py        # API key check (X-API-Key header)
  ratelimit.py       # Rate limiter setup (slowapi)
  migrations.py      # Runs Alembic migrations at startup
  exceptions.py      # Turns every error into the standard JSON error shape
  validators.py      # Rejects localhost / private-IP target URLs
  logging_config.py  # Text or JSON logging
  routers/
    health.py        # /health, /healthz, /readyz
    items.py         # /api/v1/items  (demo CRUD resource)
    links.py         # /api/v1/links  (management API) + /r/{code} (public redirect)
  static/
    index.html       # Web UI page
    styles.css       # Web UI styles (light + dark mode)
    app.js           # Web UI logic (calls the API)
alembic/
  env.py             # Alembic setup (uses the app's DATABASE_URL and models)
  versions/          # Migration scripts, one per schema change
tests/               # pytest test suite
main.py              # Optional launcher: `uv run python main.py`
pyproject.toml       # Project metadata, dependencies, ruff/pytest config
uv.lock              # Exact, locked dependency versions (used by uv)
requirements.txt     # Runtime dependencies for pip users (pinned)
requirements-dev.txt # requirements.txt + test/lint tools
.env                 # YOUR local settings — you create it; never committed to git
```

---

## Quick start

### 1. Prerequisites

- **Python 3.12** or newer
- **uv** — install it with the instructions at <https://docs.astral.sh/uv/getting-started/installation/>

### 2. Install dependencies

From the project folder:

```bash
uv sync --extra dev
```

This creates a virtual environment in `.venv/` and installs everything listed in
`uv.lock`, including the test and lint tools.

<details>
<summary>Using plain pip instead of uv</summary>

```bash
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements-dev.txt
```

Then drop the `uv run` prefix from the commands in this README.
</details>

### 3. Create your `.env` file (recommended)

Every setting has a default, so the app runs without a `.env` file — but then the
API is **not protected by an API key**. To turn protection on:

```bash
# Generate a random key
uv run python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Create a file named `.env` in the project root containing:

```
API_KEY=<paste the key you just generated>
```

See [Configuration](#configuration) for every other setting you can put there.

### 4. Run the server

```bash
uv run fastapi dev app/main.py
```

> ⚠️ Point the command at **`app/main.py`**, not at the root `main.py`. The root
> `main.py` is only a launcher and does not contain the app, so `fastapi dev main.py`
> fails with *"Could not find FastAPI app in module"*.

`fastapi dev` restarts automatically when you edit a `.py` file. It does **not**
reload `.env` — restart the server (`Ctrl + C`, then run it again) after changing it.

Alternatives: `uv run python main.py` or `uv run uvicorn app.main:app --reload`.

On startup the app applies any pending database migrations, then logs
`Application startup complete`.

### 5. Open it

| What                     | URL                              |
| ------------------------ | -------------------------------- |
| **Web UI**               | <http://127.0.0.1:8000>          |
| Interactive API docs     | <http://127.0.0.1:8000/docs>     |
| Alternative API docs     | <http://127.0.0.1:8000/redoc>    |
| App info (JSON)          | <http://127.0.0.1:8000/info>     |
| Liveness probe           | <http://127.0.0.1:8000/healthz>  |
| Readiness probe          | <http://127.0.0.1:8000/readyz>   |
| Prometheus metrics       | <http://127.0.0.1:8000/metrics>  |

Stop the server with `Ctrl + C`.

---

## Using the web UI

The interface is in **Vietnamese**; the original label is shown in *italics* below.

1. Open <http://127.0.0.1:8000>.
2. **If you set an `API_KEY`:** click **API key** (top right), paste the same key that
   is in your `.env`, and click **Save** (*Lưu*). The key is stored in your browser, so
   you only do this once per browser. If the key is missing or wrong, the page asks
   for it automatically. **Clear saved key** (*Xóa key đã lưu*) removes it.
3. Paste a long URL into **Original URL** (*Đường dẫn gốc*). Optionally fill in:
   - **Custom code** (*Mã tùy chỉnh*) — 3–32 characters: letters, digits, `_` or `-`.
   - **Expires at** (*Hết hạn lúc*) — a date/time after which the link stops working.
4. Click **Shorten** (*Rút gọn*). Your short link appears with a **Copy**
   (*Sao chép*) button.
5. The **Link list** (*Danh sách link*) table shows all links with their click count,
   status and expiry. Buttons on each row:
   - **Copy** (*Sao chép*) — copy the short link.
   - **Disable / Enable** (*Tắt / Bật*) — a disabled link returns `404` but keeps its data.
   - **Delete** (*Xóa*) — removes the link permanently (asks for confirmation).

Status badges: **Active** (*Hoạt động*) — works; **Expired** (*Hết hạn*) — past its
expiry date; **Disabled** (*Đã tắt*) — turned off manually.

The indicator in the top bar shows whether the server and database are healthy;
it refreshes every 15 seconds. The page follows your system's light/dark mode.

---

## API reference

The easiest way to explore the API is the interactive docs at
<http://127.0.0.1:8000/docs>: click **Authorize**, paste your API key, then use
**Try it out** on any endpoint.

### Authentication

The management API (`/api/v1/links/...` and `/api/v1/items/...`) requires the
API key in a header:

```
X-API-Key: <your key>
```

A missing or wrong key returns `401 Unauthorized`.

These are **always public** (no key needed): the short-link redirect `/r/{code}`,
the web UI `/`, `/info`, `/health`, `/healthz`, `/readyz`, `/metrics` and the docs.

If `API_KEY` is empty, authentication is switched off. That is only allowed when
`ENVIRONMENT=development` — in any other environment the app refuses to start.

### Error format

Every error response has the same JSON shape:

```json
{
  "error": {
    "code": 404,
    "message": "Link not found",
    "detail": null
  }
}
```

For validation errors (`422`), `detail` lists the problems field by field.

| Status | Meaning                                                            |
| ------ | ------------------------------------------------------------------ |
| `401`  | Missing or wrong API key                                           |
| `404`  | Not found (or the short link is disabled)                          |
| `409`  | Custom code is already taken                                       |
| `410`  | Short link has expired                                             |
| `422`  | Invalid input (bad URL, code format, past expiry date, …)          |
| `429`  | Too many requests — rate limit exceeded, wait and retry            |
| `500`  | Unexpected server error (details are logged, never sent to client) |

### Short link endpoints

| Method   | Path                    | Auth | Description                                   |
| -------- | ----------------------- | ---- | --------------------------------------------- |
| `POST`   | `/api/v1/links`         | ✅   | Create a short link (rate-limited)            |
| `GET`    | `/api/v1/links`         | ✅   | List links, newest first (`?skip=0&limit=100`) |
| `GET`    | `/api/v1/links/{code}`  | ✅   | Get one link and its click count              |
| `PATCH`  | `/api/v1/links/{code}`  | ✅   | Enable/disable a link or change its expiry    |
| `DELETE` | `/api/v1/links/{code}`  | ✅   | Delete a link (`204 No Content`)              |
| `GET`    | `/r/{code}`             | —    | **Public redirect** to the original URL (rate-limited) |

**`/r/{code}`** answers `307 Temporary Redirect` and adds one click. It returns `404`
if the code doesn't exist or the link is disabled, and `410` if it has expired.
A *temporary* redirect is used on purpose: browsers cache permanent (`301`)
redirects, which would make later clicks invisible to the counter.

**Create request body** (`POST /api/v1/links`):

| Field         | Required | Rules                                                                 |
| ------------- | -------- | --------------------------------------------------------------------- |
| `target_url`  | yes      | A public `http://` or `https://` URL — not `localhost` or a private IP |
| `custom_code` | no       | 3–32 characters: `A–Z a–z 0–9 _ -`. Must be unused.                   |
| `expires_at`  | no       | ISO 8601 date-time in the future, e.g. `2030-01-31T23:59:00Z`. A value without a timezone is treated as UTC. |

**Update request body** (`PATCH /api/v1/links/{code}`) — send only what you want to change:

| Field        | Effect                                                                      |
| ------------ | --------------------------------------------------------------------------- |
| `is_active`  | `false` disables the link, `true` enables it again                          |
| `expires_at` | New expiry date-time. `null` removes the expiry; a past time expires it now |

**Link object** (returned by create, get and update):

```json
{
  "id": 1,
  "code": "aB3xY9",
  "target_url": "https://www.example.com/a/very/long/path",
  "short_url": "http://127.0.0.1:8000/r/aB3xY9",
  "clicks": 42,
  "is_active": true,
  "is_expired": false,
  "expires_at": null,
  "created_at": "2026-11-24T06:44:18.678084"
}
```

Timestamps are stored in UTC. The URL may come back slightly normalized
(for example `https://www.python.org` → `https://www.python.org/`).

**List response** (`GET /api/v1/links`):

```json
{ "items": [ /* link objects */ ], "total": 57, "skip": 0, "limit": 100 }
```

`total` is the number of links overall, so a client can work out how many pages exist.

### Items endpoints (demo resource)

| Method   | Path                      | Description                     |
| -------- | ------------------------- | ------------------------------- |
| `GET`    | `/api/v1/items`           | List items (`?skip=0&limit=100`) |
| `POST`   | `/api/v1/items`           | Create an item                  |
| `GET`    | `/api/v1/items/{item_id}` | Get one item                    |
| `PUT`    | `/api/v1/items/{item_id}` | Update an item                  |
| `DELETE` | `/api/v1/items/{item_id}` | Delete an item                  |

All require the API key. Fields: `name` (1–100 characters, required),
`description` (optional, up to 1000 characters), `price` (≥ 0, default 0),
`is_active` (default `true`).

### Examples with curl

```bash
KEY="<your API key>"

# Create a short link
curl -X POST http://127.0.0.1:8000/api/v1/links \
  -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"target_url": "https://www.python.org", "custom_code": "py"}'

# Follow it (-i shows the 307 status and the Location header)
curl -i http://127.0.0.1:8000/r/py

# See its click count
curl -H "X-API-Key: $KEY" http://127.0.0.1:8000/api/v1/links/py

# Disable it
curl -X PATCH http://127.0.0.1:8000/api/v1/links/py \
  -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"is_active": false}'

# Delete it
curl -X DELETE -H "X-API-Key: $KEY" http://127.0.0.1:8000/api/v1/links/py
```

> **Windows users:** in Windows PowerShell, `curl` is an alias for a different command
> (`Invoke-WebRequest`), and JSON quoting works differently. Run the examples above in
> **Git Bash**, or call `curl.exe` explicitly — or simply use the **/docs** page.

---

## Configuration

All settings come from **environment variables**. For local development, put them in a
`.env` file in the project root (one `NAME=value` per line). Real environment variables
take precedence over `.env`.

`.env` is listed in `.gitignore`, so your secrets are never committed. **Every setting
is optional** — anything you don't set uses the default below.

| Variable                 | Default                | What it does                                                         |
| ------------------------ | ---------------------- | -------------------------------------------------------------------- |
| `APP_NAME`               | `DevOps Practice API`  | Name shown in `/docs` and `/info`                                    |
| `ENVIRONMENT`            | `development`          | Environment name. Anything other than `development` **requires** `API_KEY` |
| `DEBUG`                  | `false`                | `true` enables debug mode and logs every SQL statement               |
| `API_PREFIX`             | `/api/v1`              | URL prefix for the API routes                                        |
| `DATABASE_URL`           | `sqlite:///./app.db`   | Database connection string (see below)                               |
| `AUTO_MIGRATE`           | `true`                 | Apply database migrations automatically at startup                   |
| `API_KEY`                | *(empty)*              | Key required in the `X-API-Key` header. Empty = auth disabled (development only) |
| `RATE_LIMIT_ENABLED`     | `true`                 | `false` turns rate limiting off                                      |
| `RATE_LIMIT_CREATE`      | `10/minute`            | Max link creations per client IP                                     |
| `RATE_LIMIT_REDIRECT`    | `120/minute`           | Max short-link redirects per client IP                               |
| `RATE_LIMIT_STORAGE_URI` | `memory://`            | Where rate-limit counters live. Use `redis://host:6379` with several replicas |
| `LOG_LEVEL`              | `INFO`                 | `DEBUG`, `INFO`, `WARNING`, `ERROR`                                  |
| `LOG_JSON`               | `false`                | `true` writes logs as JSON (handy for log collectors)                |

Rate limits use the format `<number>/<second|minute|hour|day>`, e.g. `100/hour`.

**Example `.env`:**

```
ENVIRONMENT=development
API_KEY=<your generated key>
RATE_LIMIT_CREATE=20/minute
LOG_LEVEL=DEBUG
```

**Using PostgreSQL instead of SQLite:**

```
DATABASE_URL=postgresql+psycopg2://user:password@host:5432/dbname
```

The PostgreSQL driver (`psycopg2-binary`) is already installed.

> When you add a new setting to `app/config.py`, add a row to the table above too —
> this README is the reference list of settings.

---

## Database & migrations

The database schema is managed with **Alembic**. Each change to the tables is a
*migration* script in `alembic/versions/`, and the database remembers which ones it
has already applied.

**Automatic:** with `AUTO_MIGRATE=true` (the default) the app runs
`alembic upgrade head` on every startup, so new migrations are applied for you.

**When you change a model** (anything in `app/models.py`), you must create a migration —
otherwise the code expects a column the database doesn't have, and requests fail with
`500` errors:

```bash
# 1. Generate a migration by comparing the models with the database
uv run alembic revision --autogenerate -m "add title to short_links"

# 2. Review the new file in alembic/versions/ (autogenerate is good, not perfect)

# 3. Restart the app (applies it automatically) — or apply it by hand:
uv run alembic upgrade head
```

The test `test_models_match_migrations` fails if a model was changed without a
matching migration, so `pytest` catches this mistake for you.

**Other useful commands:**

```bash
uv run alembic current        # which migration the database is at
uv run alembic history        # list all migrations
uv run alembic downgrade -1   # undo the most recent migration
```

**Production note:** with several app replicas (e.g. in Kubernetes), all of them would
try to migrate at once. There, set `AUTO_MIGRATE=false` and run
`alembic upgrade head` once as a separate deploy step (a CI job or a Kubernetes Job).

---

## Security

| Protection                  | How it works                                                                 |
| --------------------------- | ---------------------------------------------------------------------------- |
| **API key**                 | Management endpoints need `X-API-Key`. Keys are compared in constant time (no timing leaks). Outside `development`, the app won't start without a key. |
| **Rate limiting**           | Per client IP, on link creation and redirects. Exceeding it returns `429`.   |
| **Target URL checks**       | Only `http`/`https`. Rejects `localhost`, `*.local`, `*.internal` and private, loopback, link-local and reserved IP addresses (e.g. `127.0.0.1`, `10.x.x.x`, `169.254.169.254`). |
| **Safe error messages**     | Unexpected errors are logged with a full traceback, but clients only see `Internal server error`. |
| **Secrets kept out of git** | `.env` and `*.db` are in `.gitignore`.                                       |

**Keeping your key safe:** use a long random key (the generator command above), never
put it in code, and if you think it leaked, generate a new one, update `.env`, restart
the app and enter the new key in the web UI.

---

## Testing & linting

```bash
uv run pytest                 # run all tests
uv run pytest -v              # show each test name
uv run pytest --cov=app       # with a code-coverage report
uv run ruff check .           # lint
uv run ruff check --fix .     # lint and fix what can be fixed automatically
```

Tests never touch your real `app.db`: each test gets its own temporary database, a
fixed test API key and fresh rate-limit counters, so your local `.env` doesn't affect
the results.

| Test file               | What it covers                                                |
| ----------------------- | ------------------------------------------------------------- |
| `test_links.py`         | Creating, listing, redirecting, expiring, disabling links     |
| `test_crud_links.py`    | Concurrency: no lost clicks, code-collision retry             |
| `test_auth.py`          | API key required, public endpoints stay public, startup check |
| `test_ratelimit.py`     | `429` after the limit, other endpoints unaffected             |
| `test_migrations.py`    | Migrations build the schema and match the models              |
| `test_errors.py`        | The standard error format                                     |
| `test_health.py`        | Health probes, metrics, web UI and static files               |
| `test_items.py`         | The demo items API                                            |

Generated migration scripts (`alembic/versions/`) are excluded from linting.

---

## Troubleshooting

| Problem | Cause and fix |
| ------- | ------------- |
| `Could not find FastAPI app in module, try using --app` | You ran `fastapi dev main.py`. Use **`uv run fastapi dev app/main.py`**. |
| `No solution found when resolving dependencies` | A bad entry in `pyproject.toml` dependencies (e.g. a package name that doesn't exist). Fix or remove it, then run `uv sync --extra dev`. |
| API returns `500` and the log says `no such column` | The database is behind the models. Create and apply a migration — see [Database & migrations](#database--migrations). |
| Startup fails: `Database has tables but no Alembic version` | The database was created before migrations existed. If its tables match the first migration, run `uv run alembic stamp 1e5933c2fb12` once and restart. |
| Startup fails: `API_KEY must be set when ENVIRONMENT is not 'development'` | Set `API_KEY` in `.env`, or use `ENVIRONMENT=development` locally. |
| Web UI keeps asking for the API key / API returns `401` | The key in the browser differs from `API_KEY` in `.env`. Click **API key** and paste the key from `.env`. Remember to restart the server after editing `.env`. |
| `429 Too many requests` | You hit a rate limit. Wait a minute, or raise `RATE_LIMIT_CREATE` / `RATE_LIMIT_REDIRECT` in `.env`. |
| `422` when creating a link | Read the message: the URL must be public http(s), the custom code 3–32 allowed characters, the expiry in the future. |
| Web UI looks outdated after an update | Hard-refresh the page with `Ctrl + F5`. |
| Readiness (`/readyz`) returns `503` | The app can't reach the database — check `DATABASE_URL` and that the database is running. |

---

## Known limitations

These are deliberate simplifications — good candidates for further practice:

- **Single shared key.** Anyone with the API key can see and manage *all* links.
  Per-user accounts (e.g. JWT login with a link owner) are not implemented.
- **Rate limits are per process** with the default `memory://` storage. With several
  replicas, point `RATE_LIMIT_STORAGE_URI` at Redis so they share counters.
- **Behind a reverse proxy** (Nginx, Kubernetes Ingress), `short_url` is built from the
  address the app *sees*, and rate limiting uses the proxy's IP. Run uvicorn with
  `--proxy-headers --forwarded-allow-ips=<proxy IP>`; a `PUBLIC_BASE_URL` setting
  would be the next improvement.
- **No malicious-link scanning.** Public shorteners usually check targets against a
  blocklist or Google Safe Browsing to stop phishing links.
- **Click counts only** — no per-click analytics (time, referrer, country).

---

## DevOps exercises

The app already provides what infrastructure needs: health probes, metrics,
environment-based config, migrations, and a fixed port (8000). Your job is to build
the infrastructure around it:

1. **Docker** — write a `Dockerfile` (tips: multi-stage build, run as a non-root user,
   add a `HEALTHCHECK` that calls `/healthz`) and a `.dockerignore`.
2. **docker-compose** — run `api` + `postgres` together (optionally `redis` for rate
   limits, plus `prometheus` and `grafana`).
3. **CI** — a GitHub Actions workflow that runs `ruff` and `pytest`, then builds the image.
4. **CD / registry** — push the image to Docker Hub or GitHub Container Registry.
5. **Kubernetes** — Deployment (`livenessProbe: /healthz`, `readinessProbe: /readyz`),
   Service, ConfigMap, Secret (for `API_KEY` and `DATABASE_URL`), HPA, Ingress, and a
   Job that runs migrations (with `AUTO_MIGRATE=false` on the Deployment).
6. **Monitoring** — scrape `/metrics` with Prometheus and build a Grafana dashboard
   (requests per second, error rate, latency, redirects).
7. **Advanced** — ~~replace `create_all` with Alembic migrations~~ *(done)*;
   centralized structured logging (`LOG_JSON=true`); alerting rules.
