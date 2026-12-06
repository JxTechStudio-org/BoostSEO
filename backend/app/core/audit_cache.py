"""Short-lived in-memory store for audit results.

Each audit result the server produces is kept briefly under a random report id.
The PDF download then renders the stored result found by that id — never numbers
supplied by the caller. This is what keeps a report trustworthy: the PDF can only
ever contain a real analysis the server ran, so no one can send made-up scores
and get a BoostSEO-branded report. The id (not a URL) is the key, so changing the
URL field after an audit can't change which result is rendered either. An expired
id is reported to the caller rather than silently re-audited.
"""
import time
import uuid

TTL_SECONDS = 3600     # keep each result for an hour
MAX_ENTRIES = 512      # cap on the number of stored results

# report_id -> (saved_at, result)
_store: dict[str, tuple[float, dict]] = {}


def store_result(result: dict) -> str:
    """Store a result under a new random id and return the id."""
    _prune()
    if len(_store) >= MAX_ENTRIES:
        oldest = min(_store, key=lambda k: _store[k][0])   # drop the oldest
        del _store[oldest]
    report_id = uuid.uuid4().hex
    _store[report_id] = (time.time(), result)
    return report_id


def get_result(report_id: str) -> dict | None:
    """Return the stored result if the id is present and still fresh, else None."""
    entry = _store.get(report_id)
    if entry is None:
        return None
    saved_at, result = entry
    if time.time() - saved_at > TTL_SECONDS:   # expired
        del _store[report_id]
        return None
    return result


def _prune() -> None:
    """Drop expired entries so the store doesn't keep stale results around."""
    now = time.time()
    for key in [k for k, (saved_at, _) in _store.items() if now - saved_at > TTL_SECONDS]:
        del _store[key]
