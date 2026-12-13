# BoostSEO

BoostSEO runs an instant technical SEO audit on any public URL. You enter a site, it fetches the page, runs 21 checks, and returns a health score, grouped results, and a downloadable PDF report.

---

## Features

* **21 technical checks** across Meta & Social, Content, Technical, Performance, and Crawlability.
* **Weighted score out of 100** with each check's status (Passed / Warning / Failed).
* **Fix recommendations** — every Warning or Failed check comes with a short, specific tip.
* **PDF report** — matches the on-screen result exactly and is named after the site's domain and date. The report is built only from the server's own analysis, so its numbers can't be tampered with.
* **Comments** — visitors can leave and read comments.
* **Hardened backend** — SSRF protection with IP pinning, security headers, per-client rate limiting, and a page-size cap so bad, slow, or oversized sites return a clear error instead of crashing.

---

## Tech Stack

* **Backend:** [FastAPI](https://fastapi.tiangolo.com/) (Python 3.11)
* **Analysis:** [HTTPX](https://www.python-httpx.org/) + [BeautifulSoup4](https://www.crummy.com/software/BeautifulSoup/)
* **PDF:** [ReportLab](https://www.reportlab.com/)
* **Frontend:** [React](https://react.dev/) + [Vite](https://vitejs.dev/), styled with [Tailwind CSS](https://tailwindcss.com/)
* **Runtime:** Docker Compose

---

## Project Structure

```text
/backend    # FastAPI app: API routes, SEO engine, PDF generation, security guards
/frontend   # React dashboard and API integration
docker-compose.yml
```

The backend is organized as `app/api` (endpoints), `app/services` (analysis, fetching, PDF), and `app/core` (security, rate limiting, constants).

---

## API

| Method | Path            | Description                                             |
|--------|-----------------|---------------------------------------------------------|
| GET    | `/analyze`      | Audit a URL. Returns the results and a `report_id`.     |
| GET    | `/download-pdf` | Download the PDF for a `report_id` from `/analyze`.     |
| POST   | `/comments`     | Add a comment.                                          |
| GET    | `/comments`     | List comments.                                          |

---

## Getting Started

### With Docker (recommended)

From the project root:

```bash
# On a fresh machine, create the comments volume once
docker volume create boostseo_boostseo-comments-data

# Build and run backend + frontend
docker compose up -d --build
```

The app is served at `http://localhost:3012`.

### Local development

**Backend:**

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
# API at http://127.0.0.1:8000
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev
# Dashboard at http://localhost:5173
```

---

## Running Tests

Tests run in a clean environment through the Docker `test` stage, the same way CI does:

```bash
docker build -f backend/Dockerfile --target test -t boostseo-test .
docker run --rm boostseo-test
```

To run them locally instead:

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

---

## Contributing

Branch from `development`, open a pull request, and make sure CI is green before requesting a review.
