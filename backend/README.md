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
    database.py      #   schema and upgrades of the SQLite database
    privacy_requests.py # privacy requests and the deletion log
  cli.py             # command-line tool for privacy requests
  core/              # shared helpers
    url_guard.py     #   SSRF protection (validate + pin DNS)
    rate_limit.py    #   per-client rate limiting
    constants.py     #   shared constants and CORS configuration
    contact_filter.py #  refuse emails, phone and ID numbers in comments
    log_redaction.py #   keep personal data out of the logs
tests/               # pytest suite
```

## API

Base URL in production: `https://boostseo.jxtechstudio.com/api`

### GET /analyze

Fetches the page, runs the audit, stores the result, and returns it as JSON.

- Query parameter: `url` (required) — the website to audit.
- Response: `score`, `summary`, `categories` (each with its `checks`), `meta`
  (passed / warned / failed counts and response time), and `report_id` — an id
  for the stored result, used to download its PDF (see below).
- Rate limited per client IP; exceeding the limit returns `429`.

### GET /download-pdf

Returns the PDF report for a stored audit result.

- Query parameter: `report_id` (required) — the id returned by `/analyze`.
- The PDF is built on the server from the stored result for that id, never from
  data sent by the caller, so it always matches what the page showed and can't be
  forged with made-up numbers.
- Stored results expire and there is a cap on how many are kept, so an unknown or
  expired `report_id` returns `404` — run `/analyze` again to get a fresh one.
- Rate limited per client IP; exceeding the limit returns `429`.

### GET /comments

Returns the latest 100 visible comments: `id`, `name`, `body`, `created_at`.
Hidden comments are not returned: those under an objection or a report, and
those posted before consent was recorded.

### POST /comments

Adds a comment. Body:

- `name` (up to 100 characters) and `body` (up to 2000), not blank, with no
  email address, phone number or Saudi ID number (otherwise `422`).
- `consent`: must be the JSON value `true`, meaning the visitor ticked
  "أوافق على نشر اسمي وتعليقي" ("I agree to publish my name and comment.");
  missing or `false` returns `422`. The server
  stores the consent text version and time with the comment.
- `website`: hidden spam honeypot.

An `email` field is no longer collected: if sent, it is ignored and never stored.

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

## Privacy requests

Requests arrive by email and are handled with a command-line tool inside the
container, for example `docker exec boostseo-backend python -m app.cli list`.
See `docs/compliance/requests-runbook.md`.

The production container runs as uid 10001. An existing volume owned by root
must be changed once before deploying; see `docs/compliance/security.md`.

## Future improvements

- **Persist stored results.** Audit results are kept in memory, so they don't
  survive a restart and aren't shared across multiple workers or instances. A
  shared store such as Redis would fix both and let the PDF download scale past a
  single worker.
- **Lift the report cap.** The in-memory store keeps only the 512 most recent
  results and drops the oldest beyond that; a persistent store would remove this
  limit.
- **Finish the contact endpoint** (`POST /contact`), currently in progress.

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest
```
