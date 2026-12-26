"""Run an analysis in the background and record its progress in the job store."""
import asyncio
import logging

import httpx

from app.core import audit_cache, job_store
from app.services.fetcher import FetchError, fetch_page
from app.services.seo_engine import run_audit

# The fetch timeout covers each network operation, not the whole analysis, so a
# site that sends its page slowly could keep a job running forever without this.
ANALYSIS_TIMEOUT_SECONDS = 120

# step -> (progress when it starts, progress when all its work is done)
STEP_PROGRESS = {
    "fetching_page": (10, 40),
    "checking_page": (40, 50),
    "checking_links": (50, 90),
    "scoring": (95, 100),
}

# Fixed texts: an exception message can contain the URL or an internal address
# (COMPLIANCE: SEC-06). The frontend translates the code, so codes must not change.
ERROR_MESSAGES = {
    "invalid_url": "The URL is not valid.",
    "blocked_url": "This URL is not allowed.",
    "fetch_timeout": "The site took too long to respond.",
    "page_too_large": "The page is too large to analyze.",
    "fetch_failed": "Could not connect to the site.",
    "analysis_timeout": "The analysis took too long.",
    "internal_error": "Something went wrong. Please try again.",
}

# uvicorn's error logger removes exception messages (see log_redaction).
_logger = logging.getLogger("uvicorn.error")

# asyncio keeps only weak references to tasks, so hold them until they finish.
_tasks: set[asyncio.Task] = set()


def start_analysis(url: str) -> str:
    """Start analyzing ``url`` and return the job id without waiting for it."""
    job_id = job_store.create_job()
    _report(job_id, "fetching_page")
    task = asyncio.create_task(_run(job_id, url))
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)
    return job_id


async def _run(job_id: str, url: str) -> None:
    try:
        async with asyncio.timeout(ANALYSIS_TIMEOUT_SECONDS):
            result = await _analyze(job_id, url)
        result["report_id"] = audit_cache.store_result(result)
        job_store.finish_job(job_id, result)
    except FetchError as e:
        _fail(job_id, e.code)
    except TimeoutError:
        _fail(job_id, "analysis_timeout")
    except Exception as e:
        _logger.error("Analysis failed", exc_info=e)
        _fail(job_id, "internal_error")


async def _analyze(job_id: str, url: str) -> dict:
    try:
        html, final_url, response_time_ms = await fetch_page(url)
    except (ValueError, httpx.InvalidURL) as e:
        # A URL that cannot be parsed or encoded, e.g. "https://[bad".
        raise FetchError(400, "invalid_url", ERROR_MESSAGES["invalid_url"]) from e
    return await run_audit(
        html, final_url, response_time_ms,
        on_progress=lambda step, done, total: _report(job_id, step, done, total),
    )


def _report(job_id: str, step: str, done: int = 0, total: int = 1) -> None:
    start, end = STEP_PROGRESS[step]
    job_store.update_job(job_id, step, start + (end - start) * done // total)


def _fail(job_id: str, code: str) -> None:
    job_store.fail_job(job_id, code, ERROR_MESSAGES[code])
