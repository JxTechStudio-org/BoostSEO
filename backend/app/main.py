"""BoostSEO API application setup.

Wires together the CORS middleware and the feature routers. All endpoint
logic lives in ``app.api`` and all business logic in ``app.services`` so this
module stays a thin composition root.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.constants import ALLOWED_ORIGINS
from app.core.log_redaction import install_log_redaction
from app.api.analyze import router as analyze_router
from app.api.comments import router as comments_router

# COMPLIANCE: SEC-06 - no query strings or exception messages in the logs.
install_log_redaction()

app = FastAPI(title="BoostSEO API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(analyze_router)
app.include_router(comments_router)
