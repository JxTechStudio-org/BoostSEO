"""Fetch a page and run the SEO audit on its HTML."""
import time

import httpx
from fastapi import HTTPException

from app.core.constants import BROWSER_HEADERS
from app.core.url_guard import PageTooLargeError, UnsafeURLError, safe_stream_get
from app.services.seo_engine import run_audit

FETCH_TIMEOUT_SECONDS = 20.0
MAX_PAGE_BYTES = 5_000_000          # 5 MB — reject pages too large to analyze


class FetchError(HTTPException):
    """A page that could not be fetched: an HTTP error plus a stable error code."""

    def __init__(self, status_code: int, code: str, detail: str):
        super().__init__(status_code=status_code, detail=detail)
        self.code = code


async def fetch_page(url: str) -> tuple[str, str, float]:
    """Fetch the page at ``url`` and return (html, final_url, response_time_ms).

    The URL is validated against SSRF and pinned to a validated IP on every hop
    (so a host can't rebind to an internal address mid-request), and the body is
    streamed and capped at MAX_PAGE_BYTES. Bad URLs, slow sites and oversized
    pages return a clear HTTP error instead of crashing the server.
    """
    if not url.startswith("http"):
        url = "https://" + url
    async with httpx.AsyncClient(
        timeout=FETCH_TIMEOUT_SECONDS, headers=BROWSER_HEADERS
    ) as client:
        t0 = time.time()
        try:
            final_url, html = await safe_stream_get(client, url, MAX_PAGE_BYTES)
        except UnsafeURLError as e:
            raise FetchError(400, e.code, f"URL not allowed: {e}")
        except PageTooLargeError:
            raise FetchError(413, "page_too_large", "The page is too large to analyze.")
        except httpx.TimeoutException:
            raise FetchError(504, "fetch_timeout", "The site took too long to respond.")
        except (httpx.RequestError, OSError):
            raise FetchError(502, "fetch_failed", "Could not connect to the site.")
        response_time_ms = (time.time() - t0) * 1000

    return html, final_url, response_time_ms


async def fetch_and_audit(url: str) -> dict:
    """Fetch the page at ``url`` and return its SEO audit."""
    html, final_url, response_time_ms = await fetch_page(url)
    return await run_audit(html, final_url, response_time_ms)
