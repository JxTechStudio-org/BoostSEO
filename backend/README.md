# BoostSEO Backend

The BoostSEO backend is a FastAPI service. Given a public URL it fetches the
page, runs a set of technical SEO checks, scores the result, and returns it as
JSON or as a downloadable PDF report. It also stores the page comments shown on
the site.

## Requirements

- Python 3.11 or newer
- Runtime dependencies are listed in `requirements.txt`
- Test dependencies are listed in `requirements-dev.txt`

## Run locally

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API runs at `http://127.0.0.1:8000`. In production the frontend calls the
API under `/api`, which nginx proxies to this service; running locally you can
call the endpoints directly (for example `http://127.0.0.1:8000/analyze`).

## Run with Docker

From the repository root:

```bash
# first time only: create the external volume that holds the comments database
docker volume create boostseo_boostseo-comments-data

docker compose up --build
```

The frontend is served on `http://127.0.0.1:3012` and proxies `/api` to the
backend container.

## Project structure

```text
app/
  main.py            # application setup: CORS and routers
  api/               # HTTP endpoints
    analyze.py       #   /analyze and /download-pdf
    comments.py      #   /comments
  services/          # business logic
    fetcher.py       #   fetch the page (SSRF-safe, streamed, size-capped)
    seo_engine.py    #   run the checks and scoring
    pdf_report.py    #   build the PDF report
    comments_store.py#   read/write the comments database
  core/              # shared helpers
    url_guard.py     #   SSRF protection (validate + pin DNS)
    rate_limit.py    #   per-client rate limiting
    audit_cache.py   #   short-lived store for audit results
    constants.py     #   shared constants and CORS configuration
tests/               # pytest suite
```

## API

Base URL in production: `https://boostseo.jxtechstudio.com/api`

### GET /analyze

Fetches the page and returns the full SEO audit as JSON.

- Query parameter: `url` (required) — the website to audit.
- Response: `score`, `summary`, `categories` (each with its `checks`), `meta`
  (passed / warned / failed counts and response time), and a `report_id`.
- The `report_id` identifies this exact result so the PDF can be downloaded for
  it without running the audit again.

### GET /download-pdf

Returns a PDF report for a result produced by `/analyze`.

- Query parameter: `report_id` (required) — the id returned by `/analyze`.
- Rendering the stored result keeps the PDF identical to what the screen showed
  and ties the download to that result rather than to a URL.
- If the result has expired the endpoint returns `404`; run the audit again to
  get a fresh `report_id`.

### GET /comments

Returns the list of page comments.

### POST /comments

Adds a comment. Body: `name`, `email`, `body`, plus a hidden `website` field
used as a spam honeypot.

### POST /contact

Sends a contact message. Body: `email`, `message`. (In progress.)

## Security

- **SSRF protection:** every fetched URL must be http/https and must not resolve
  to an internal address; the host is resolved once and the request is pinned to
  that IP (IPv4 preferred) to prevent DNS rebinding, and the check runs again on
  every redirect.
- **Response limits:** the page is streamed and stopped past a size cap, with a
  request timeout, so a very large or slow page cannot exhaust resources.
- **Rate limiting:** the audit and PDF endpoints are limited per client IP.
- **CORS:** disabled by default and driven by the `CORS_ALLOWED_ORIGINS`
  environment variable; in production the frontend and API share one origin, so
  no cross-origin access is allowed.
- **Security headers** (HSTS and related) are set at the server-level nginx, not
  in this repository.

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest
```
