"""SEO analysis endpoints: live audit and downloadable PDF report."""
import os
import tempfile
from datetime import date
from urllib.parse import urlparse

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from app.core import audit_cache
from app.services.fetcher import fetch_and_audit
from app.services.pdf_report import build_pdf

router = APIRouter()


def _report_filename(url: str) -> str:
    """Build the download filename from the site's domain and today's date."""
    host = urlparse(url if url.startswith("http") else f"https://{url}").hostname or "report"
    return f"SEO_Report_{host}_{date.today().isoformat()}.pdf"


@router.get("/analyze")
async def analyze_endpoint(url: str) -> dict:
    """Fetch ``url``, store the result, and return the audit plus its report id.

    The ``report_id`` lets the download render this exact result (see
    /download-pdf), so the PDF always matches what the screen showed.
    """
    result = await fetch_and_audit(url)
    result["report_id"] = audit_cache.store_result(result)
    return result


@router.get("/download-pdf")
async def download_pdf(report_id: str) -> FileResponse:
    """Build the PDF from the stored result identified by ``report_id``.

    Rendering the stored result keeps the PDF's numbers identical to the audit
    the user saw, and ties the download to that result rather than to a URL — so
    editing the URL field afterwards can't change which site is reported. If the
    result has expired we return 404 and ask the user to run the audit again,
    instead of silently re-auditing and returning different numbers. Each request
    writes to its own temp file, deleted after the response is sent, and the
    download is named after the site's domain and the report date.
    """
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