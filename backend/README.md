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
    analyze.py       #   /analyze, /analyze/{job_id} and /download-pdf
    comments.py      #   /comments
  services/          # business logic
    fetcher.py       #   fetch the page (SSRF-safe, streamed, size-capped)
    seo_engine.py    #   run the checks and scoring
    analysis_runner.py #  run an analysis in the background, map progress and errors
    pdf_report.py    #   build the PDF report
    comments_store.py#   read/write the comments database
    database.py      #   schema and upgrades of the SQLite database
    privacy_requests.py # privacy requests and the deletion log
  cli.py             # command-line tool for privacy requests
  core/              # shared helpers
    url_guard.py     #   SSRF protection (validate + pin DNS)
    rate_limit.py    #   per-client rate limiting
    job_store.py     #   state of background analyses (in memory)
    audit_cache.py   #   stored audit results for the PDF (in memory)
    constants.py     #   shared constants and CORS configuration
    contact_filter.py #  refuse emails, phone and ID numbers in comments
    log_redaction.py #   keep personal data out of the logs
tests/               # pytest suite
```

## API

Base URL in production: `https://boostseo.jxtechstudio.com/api`

### POST /analyze

Starts an analysis in the background and returns its id at once. Follow it with
`GET /analyze/{job_id}`.

Request:

```http
POST /api/analyze
Content-Type: application/json

{ "url": "example.com" }
```

Response, `202 Accepted`:

```json
{ "job_id": "17a1a1b2772840a59a5ae415298cbb02" }
```

| Status | When |
| --- | --- |
| `202` | The analysis started. A bad URL also returns `202`; the poll then reports it as `failed`. |
| `422` | The body is missing `url`, or `url` is not text. |
| `429` | More than 10 analyses per minute from one IP (shared with `GET /analyze`). |
| `503` | 20 analyses are already running. Try again shortly. |

The URL is sent in the body, not in the address, so it never reaches the access log.

### GET /analyze/{job_id}

Returns the state of an analysis. Poll it once per second.

Running:

```json
{ "status": "running", "progress": 40, "step": "checking_page" }
```

Done. `result` is exactly what `GET /analyze` returns, `report_id` included
(shortened here):

```json
{
  "status": "done",
  "progress": 100,
  "result": {
    "url": "https://example.com",
    "score": 86,
    "summary": "Good SEO foundation. Fix 5 issue(s) to improve further.",
    "checks": [],
    "categories": [],
    "meta": {
      "checks_total": 21,
      "checks_passed": 16,
      "checks_warned": 4,
      "checks_failed": 1,
      "response_time_ms": 512
    },
    "report_id": "5602f23ae85044cfb69b2eaded187336"
  }
}
```

Failed (the HTTP status is still `200`):

```json
{
  "status": "failed",
  "error": { "code": "fetch_failed", "message": "Could not connect to the site." }
}
```

| Status | When |
| --- | --- |
| `200` | The job exists, whether it is running, done or failed. |
| `404` | The id is unknown, or the analysis finished more than 10 minutes ago. |
| `429` | More than 120 polls per minute from one IP. Polls do not count as analyses. |

Steps, in order:

| `step` | `progress` | Work |
| --- | --- | --- |
| `fetching_page` | 10 | Fetch the page. |
| `checking_page` | 40 | Run the checks that need only the page itself. |
| `checking_links` | 50 to 90 | robots.txt, sitemap.xml and up to 20 links. Moves as each one finishes. |
| `scoring` | 95 | Compute the scores. |

`progress` never goes down. `checking_page` and `scoring` are usually too quick
for a poll to see, so do not rely on every step appearing.

Error codes. These are stable; `message` is a fixed English text that never
contains the URL or an exception message:

| `code` | Meaning |
| --- | --- |
| `invalid_url` | The URL is empty or malformed. |
| `blocked_url` | The URL points at an internal address. |
| `fetch_timeout` | The site took too long to respond. |
| `page_too_large` | The page is larger than 5 MB. |
| `fetch_failed` | Could not connect: unknown domain, refused connection or too many redirects. |
| `analysis_timeout` | The whole analysis took more than 120 seconds. |
| `internal_error` | An unexpected error on our side. |

#### لهند

<div dir="rtl">

1. **ابدئي التحليل:** أرسلي `POST /api/analyze` والرابط في الـbody: `{ "url": "example.com" }`. احذفي المسافات من أول الرابط وآخره (`trim`). الرد `202` وفيه `job_id`.
2. **اسألي عن الحالة كل ثانية:** `GET /api/analyze/{job_id}`. انتظري الرد قبل ما ترسلين الطلب اللي بعده.
3. **لو `status` يساوي `running`:** اعرضي `progress` كنسبة، وترجمي `step` لاسم الخطوة. بعض الخطوات سريعة وممكن ما تظهر لك، فلا تعتمدين على ظهورها كلها.
4. **لو `status` يساوي `done`:** وقفي الـpolling واعرضي `result`. هو نفس رد `GET /analyze` القديم بالضبط، و`report_id` داخله لتحميل الـPDF.
5. **لو `status` يساوي `failed`:** وقفي الـpolling، وترجمي `error.code` (مو `message`)، واعرضي زر إعادة المحاولة. كود الـHTTP هنا `200`، فلا تعتمدين على الـ`catch`.
6. **زر إعادة المحاولة:** يرسل `POST` جديد ويأخذ `job_id` جديد. الـ`job_id` القديم ما يشتغل من جديد.
7. **أخطاء الـHTTP:**
   - `404` من الـpolling: التحليل انتهت مدته أو السيرفر أعاد التشغيل. وقفي واعرضي زر إعادة المحاولة.
   - `429` من الـ`POST`: المستخدم وصل 10 تحاليل بالدقيقة. اطلبي منه ينتظر شوي.
   - `429` من الـpolling: انتظري كم ثانية وكملي بنفس الـ`job_id`.
   - `503` من الـ`POST`: السيرفر مشغول. اعرضي زر إعادة المحاولة.
8. لو المستخدم طلع من الصفحة، وقفي الـpolling.

| `step` | ترجمة مقترحة |
| --- | --- |
| `fetching_page` | جلب الصفحة |
| `checking_page` | فحص الصفحة |
| `checking_links` | فحص الروابط |
| `scoring` | حساب النتيجة |

| `code` | ترجمة مقترحة |
| --- | --- |
| `invalid_url` | الرابط غير صحيح. تأكد منه وحاول مرة ثانية. |
| `blocked_url` | ما نقدر نحلل هذا الرابط. |
| `fetch_timeout` | الموقع تأخر في الرد. |
| `page_too_large` | الصفحة أكبر من الحد المسموح (5 ميجابايت). |
| `fetch_failed` | ما قدرنا نتصل بالموقع. تأكد من الرابط. |
| `analysis_timeout` | التحليل أخذ وقت أطول من المتوقع. |
| `internal_error` | صار خطأ غير متوقع. |

</div>

### GET /analyze (deprecated)

> Still works as before, but will be removed once the frontend has moved to
> `POST /analyze`. Do not use it in new code.

Fetches the page, runs the audit, stores the result, and returns it as JSON.

- Query parameter: `url` (required) — the website to audit.
- Response: `score`, `summary`, `categories` (each with its `checks`), `meta`
  (passed / warned / failed counts and response time), and `report_id` — an id
  for the stored result, used to download its PDF (see below).
- Rate limited per client IP; exceeding the limit returns `429`.

### GET /download-pdf

Returns the PDF report for a stored audit result.

- Query parameter: `report_id` (required) — the `report_id` in the analysis result.
- The PDF is built on the server from the stored result for that id, never from
  data sent by the caller, so it always matches what the page showed and can't be
  forged with made-up numbers.
- Stored results expire and there is a cap on how many are kept, so an unknown or
  expired `report_id` returns `404` — run the analysis again to get a fresh one.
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
- **Rate limiting:** the audit, progress and PDF endpoints are limited per client IP.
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

## Known limits

- **One worker only.** Background analyses, stored results and rate limits live
  in the memory of one process, so uvicorn must run with a single worker (the
  default, and what the Dockerfile uses). With more, a poll could reach a worker
  that does not know the job and get a `404`.
- **A restart loses running analyses.** Their `job_id` then returns `404` and the
  user has to start again.
- **Job limits:** a finished job is kept for 10 minutes, at most 200 jobs are
  stored (the oldest finished one is dropped first) and at most 20 run at once.
  The result itself stays available for the PDF for an hour, as before.

## Future improvements

- **Remove `GET /analyze`** once the frontend uses `POST /analyze`.
- **Persist stored results.** Jobs and audit results are kept in memory, so they don't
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
