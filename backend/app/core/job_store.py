"""Short-lived in-memory store for the state of background analyses.

POST /analyze creates a job here and the browser polls its state by id. Only the
progress and the outcome are kept, never the submitted URL on its own
(COMPLIANCE: DATA-01). A finished job expires after TTL_SECONDS; expired jobs are
dropped on the next access (COMPLIANCE: RET-01, RET-02). A running job never
expires and is never dropped to make room: the runner's time limit ends it.

The state lives in this process only, so the server must run a single worker.
"""
import time
import uuid
from dataclasses import dataclass

TTL_SECONDS = 600      # keep a finished job for 10 minutes
MAX_JOBS = 200         # cap on stored jobs, running ones included
MAX_RUNNING = 20       # cap on analyses running at the same time


class TooManyJobsError(Exception):
    """Raised when MAX_RUNNING analyses are already running."""


@dataclass
class Job:
    status: str = "running"             # running, done or failed
    step: str = "fetching_page"
    progress: int = 0
    result: dict | None = None
    error: dict | None = None
    finished_at: float | None = None    # None while the job is running


_jobs: dict[str, Job] = {}


def create_job() -> str:
    """Store a new running job and return its random id."""
    _prune()
    finished = [job_id for job_id, job in _jobs.items() if job.finished_at is not None]
    if len(_jobs) - len(finished) >= MAX_RUNNING:
        raise TooManyJobsError
    if len(_jobs) >= MAX_JOBS and finished:
        del _jobs[min(finished, key=lambda job_id: _jobs[job_id].finished_at)]
    job_id = uuid.uuid4().hex
    _jobs[job_id] = Job()
    return job_id


def get_job(job_id: str) -> Job | None:
    """Return the job, or None if the id is unknown or expired."""
    _prune()
    return _jobs.get(job_id)


def update_job(job_id: str, step: str, progress: int) -> None:
    job = _jobs[job_id]
    job.step = step
    job.progress = progress


def finish_job(job_id: str, result: dict) -> None:
    job = _jobs[job_id]
    job.status, job.progress, job.result = "done", 100, result
    job.finished_at = time.monotonic()


def fail_job(job_id: str, code: str, message: str) -> None:
    job = _jobs[job_id]
    job.status, job.error = "failed", {"code": code, "message": message}
    job.finished_at = time.monotonic()


def _prune() -> None:
    now = time.monotonic()
    for job_id in [job_id for job_id, job in _jobs.items()
                   if job.finished_at is not None and now - job.finished_at > TTL_SECONDS]:
        del _jobs[job_id]
