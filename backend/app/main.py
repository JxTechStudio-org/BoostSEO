"""BoostSEO API application setup.

Wires together the CORS middleware and the feature routers. All endpoint
logic lives in ``app.api`` and all business logic in ``app.services`` so this
module stays a thin composition root.
"""
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.concurrency import run_in_threadpool

from app.api import comments as comments_api
from app.api.analyze import router as analyze_router
from app.api.comments import router as comments_router
from app.core.constants import ALLOWED_ORIGINS
from app.core.log_redaction import install_log_redaction
from app.services.privacy_requests import purge_expired_records

# COMPLIANCE: SEC-06 - no query strings or exception messages in the logs.
install_log_redaction()

logger = logging.getLogger("uvicorn.error")
CLEANUP_INTERVAL_SECONDS = 24 * 60 * 60


async def _daily_cleanup() -> None:
    """Remove expired records at start-up and then once a day.

    COMPLIANCE: RET-02, RET-05 - deletion_log, data_actions_log and closed
    data_subject_requests are kept for five years.
    """
    while True:
        try:
            removed = await run_in_threadpool(
                purge_expired_records, comments_api.get_store().db_path
            )
            for table, count in removed.items():
                if count:
                    logger.info("Removed %d expired %s entries", count, table)
        except Exception:
            logger.exception("Daily clean-up failed")
        await asyncio.sleep(CLEANUP_INTERVAL_SECONDS)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    task = asyncio.create_task(_daily_cleanup())
    await asyncio.sleep(0)          # let the first clean-up start before serving
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(title="BoostSEO API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(analyze_router)
app.include_router(comments_router)
