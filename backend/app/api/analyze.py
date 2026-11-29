"""SEO analysis endpoints: live audit and downloadable PDF report."""
import os
import tempfile
from datetime import date
from urllib.parse import urlparse

from fastapi import APIRouter
from fastapi.responses import FileResponse
from pydantic import BaseModel
from starlette.background import BackgroundTask

from app.services.fetcher import fetch_and_audit
from app.services.pdf_report import build_pdf

router = APIRouter()


# The audit payload the page shows. The PDF is rendered from exactly this, so the
# shape is validated here and a malformed body is rejected with 422 rather than
# crashing the PDF build.
class Check(BaseModel):
    name: str
    status: str
    message: str = ""
    category: str = ""
    value: str = ""
    weight: int = 0


class Category(BaseModel):
    name: str
    score: int
    checks: list[Check]


class AuditMeta(BaseModel):
    checks_total: int
    checks_passed: int
    checks_warned: int
    checks_failed: int
    response_time_ms: int


class AuditResult(BaseModel):
    url: str
    score: int
    summary: str = ""
    categories: list[Category]
    meta: AuditMeta


def _report_filename(url: str) -> str:
    """Build the download filename from the site's domain and today's date."""
    host = urlparse(url if url.startswith("http") else f"https://{url}").hostname or "report"
    return f"SEO_Report_{host}_{date.today().isoformat()}.pdf"


@router.get("/analyze")
async def analyze_endpoint(url: str) -> dict:
    """Fetch ``url`` and return the full SEO audit as JSON."""
    return await fetch_and_audit(url)


@router.post("/download-pdf")
async def download_pdf(result: AuditResult) -> FileResponse:
    """Build a PDF from the audit result the page is showing.

    The frontend posts back the exact result it displayed, so the PDF always
    matches what the user saw — there is no second audit and no cached copy that
    could expire or drift. The download also can't be thrown off by editing the
    URL field afterwards, since it carries the result, not a URL. Each request
    writes to its own temp file, deleted after the response is sent, and the
    download is named after the site's domain and the report date.
    """
    data = result.model_dump()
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
