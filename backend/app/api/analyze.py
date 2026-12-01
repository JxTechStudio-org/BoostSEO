"""SEO analysis endpoints: live audit and downloadable PDF report."""
import os
import tempfile
from datetime import date
from urllib.parse import urlparse

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from app.core import audit_cache
from app.core.rate_limit import RateLimiter, client_ip
from app.services.fetcher import fetch_and_audit
from app.services.pdf_report import build_pdf

router = APIRouter()

# Both endpoints fetch an external site, so they are expensive; cap each client
# to 10 requests per minute to keep one caller from overloading the backend.
_analyze_limiter = RateLimiter(max_calls=10, window_seconds=60)
_pdf_limiter = RateLimiter(max_calls=10, window_seconds=60)


def _report_filename(url: str) -> str:
    """Build the download filename from the site's domain and today's date."""
    host = urlparse(url if url.startswith("http") else f"https://{url}").hostname or "report"
    return f"SEO_Report_{host}_{date.today().isoformat()}.pdf"


@router.get("/analyze")
async def analyze_endpoint(url: str, request: Request) -> dict:
    """Fetch ``url``, store the result, and return the audit plus its report id.

    The ``report_id`` lets the download render this exact server-produced result
    (see /download-pdf), so the PDF always matches what the user saw.
    """
    _analyze_limiter.check(client_ip(request))
    result = await fetch_and_audit(url)
    result["report_id"] = audit_cache.store_result(result)
    return result


@router.get("/download-pdf")
async def download_pdf(report_id: str, request: Request) -> FileResponse:
    """Build the PDF from the stored result identified by ``report_id``.

    The report is rendered only from a result the server itself produced and
    stored, looked up by id — never from numbers sent by the caller. That keeps
    the PDF identical to the analysis the user saw and makes it impossible to
    fabricate a BoostSEO-branded report with made-up scores. It also ties the
    download to that result, not a URL, so editing the URL field afterwards can't
    change the report. An expired or unknown id returns 404 (run the audit again)
    instead of re-auditing. Each request writes to its own temp file, deleted
    after the response is sent, and the download is named after the site's domain.
    """
    _pdf_limiter.check(client_ip(request))
    data = audit_cache.get_result(report_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Report expired. Please run the audit again.")
    fd, file_path = tempfile.mkstemp(prefix="seo_report_", suffix=".pdf")
    os.close(fd)
    try:
        build_pdf(data, file_path)
    except Exception:
        # On a successful response the temp file is removed by the background
        # task below; if building the PDF fails there is no response to attach
        # that task to, so remove the empty temp file here before re-raising.
        os.remove(file_path)
        raise
    return FileResponse(
        file_path,
        filename=_report_filename(data["url"]),
        background=BackgroundTask(os.remove, file_path),
    )
