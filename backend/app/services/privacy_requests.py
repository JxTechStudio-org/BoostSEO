"""Requests from people about their data, handled by the team (COMPLIANCE: RGT-01 to RGT-05).

Requests arrive by email to info@jxtechstudio.com. There is no public endpoint:
the team runs these functions through ``python -m app.cli`` (see
docs/compliance/requests-runbook.md). Identity is checked by asking the person
for the exact text and date of their comment (RGT-03).
"""
import json
import sqlite3
from datetime import UTC, datetime, timedelta, timezone
from datetime import date as date_cls
from pathlib import Path

from app.core.contact_filter import CONTACT_DETAILS_MESSAGE, contains_contact_details
from app.services import database
from app.services.comments_store import BODY_MAX_LENGTH, CONSENT_TEXTS, NAME_MAX_LENGTH

RESPONSE_DAYS = 30                          # COMPLIANCE: RGT-02
REPORT_HOURS = 72                           # COMPLIANCE: DIS-04, reported comments
RECORDS_RETENTION_DAYS = 5 * 365 + 1        # five years, leap day included
DELETION_LOG_RETENTION_DAYS = RECORDS_RETENTION_DAYS
RIYADH = timezone(timedelta(hours=3))       # Saudi Arabia has no daylight saving time

REQUEST_TYPES = ("deletion", "withdraw_consent", "objection", "access", "correction", "report")
OUTCOMES = (
    "deleted", "hidden", "unhidden", "access_provided", "corrected",
    "rejected_unverified", "no_data", "not_upheld",
)
# Request types that may delete a comment, and the reason written to deletion_log.
DELETION_REASONS = {
    "deletion": "user_request",
    "withdraw_consent": "consent_withdrawn",  # COMPLIANCE: CON-05, withdrawal = deletion
    "objection": "objection",
    "report": "reported_content",            # COMPLIANCE: DIS-04
}


class RequestError(Exception):
    """A request cannot be processed as asked. The message says why."""


def register(
    db_path: Path,
    request_type: str,
    received_at: datetime | None = None,
    comment_id: int | None = None,
) -> int:
    """Record a new request received by email and return its id.

    A report about someone else's comment names the comment at once and is due
    in 72 hours (DIS-04). Every other request is linked later, by ``verify``.
    """
    if request_type not in REQUEST_TYPES:
        raise RequestError(f"Unknown type '{request_type}'. Use one of: {', '.join(REQUEST_TYPES)}")
    if request_type == "report" and comment_id is None:
        raise RequestError("A report needs the reported comment: pass --comment-id.")
    if request_type != "report" and comment_id is not None:
        raise RequestError("Only reports take --comment-id here. Link this request with verify.")
    received = (received_at or datetime.now(UTC)).astimezone(UTC)
    if request_type == "report":
        due = received + timedelta(hours=REPORT_HOURS)
    else:
        due = received + timedelta(days=RESPONSE_DAYS)
    conn = database.connect(db_path)
    try:
        if comment_id is not None and conn.execute(
            "SELECT 1 FROM comments WHERE id = ?", (comment_id,)
        ).fetchone() is None:
            raise RequestError(f"Comment {comment_id} not found.")
        with database.transaction(conn):
            cursor = conn.execute(
                "INSERT INTO data_subject_requests (type, channel, received_at, due_at, comment_id)"
                " VALUES (?, 'email', ?, ?, ?)",
                (request_type, received.isoformat(), due.isoformat(), comment_id),
            )
    finally:
        conn.close()
    return cursor.lastrowid


def list_open(db_path: Path, now: datetime | None = None) -> list[dict]:
    """Open requests, the closest deadline first, with the whole days and hours left."""
    now = now or datetime.now(UTC)
    conn = database.connect(db_path)
    try:
        rows = conn.execute(
            "SELECT id, type, received_at, due_at, comment_id, verified_at"
            " FROM data_subject_requests WHERE status = 'open' ORDER BY due_at, id"
        ).fetchall()
    finally:
        conn.close()
    result = []
    for row in rows:
        item = dict(row)
        left = datetime.fromisoformat(row["due_at"]) - now
        item["days_left"] = left.days
        item["hours_left"] = int(left.total_seconds() // 3600)
        result.append(item)
    return result


def verify(
    db_path: Path, request_id: int, *, text: str, date: str, comment_id: int | None = None
) -> int:
    """Link the request to the comment whose exact text and Saudi date match.

    Raise RequestError when no comment, or more than one, matches; with several
    matches, pass ``comment_id`` to choose among them.
    """
    try:
        wanted_date = date_cls.fromisoformat(date)
    except ValueError:
        raise RequestError("The date must look like 2026-12-01") from None
    conn = database.connect(db_path)
    try:
        if _open_request(conn, request_id)["type"] == "report":
            raise RequestError("A report needs no identity check: it names the comment already.")
        rows = conn.execute(
            "SELECT id, created_at FROM comments WHERE body = ?", (text.strip(),)
        ).fetchall()
        matches = [
            row["id"] for row in rows
            if datetime.fromisoformat(row["created_at"]).astimezone(RIYADH).date() == wanted_date
        ]
        if comment_id is not None:
            matches = [m for m in matches if m == comment_id]
        if not matches:
            raise RequestError("No comment matches this text and date. Identity not verified.")
        if len(matches) > 1:
            raise RequestError(
                f"{len(matches)} comments match (ids {matches}). "
                "Ask the person which one and pass --comment-id."
            )
        with database.transaction(conn):
            conn.execute(
                "UPDATE data_subject_requests SET comment_id = ?, verified_at = ? WHERE id = ?",
                (matches[0], database.now_iso(), request_id),
            )
    finally:
        conn.close()
    return matches[0]


def hide(db_path: Path, request_id: int) -> None:
    """Hide the linked comment while an objection or a report is checked (RGT-05, DIS-04)."""
    _set_hidden(db_path, request_id, True)


def unhide(db_path: Path, request_id: int) -> None:
    """Show the linked comment again, unless it has no recorded consent (CON-03)."""
    _set_hidden(db_path, request_id, False)


def delete(db_path: Path, request_id: int) -> None:
    """Delete the linked comment, log the deletion and close the request.

    COMPLIANCE: RET-03, RET-05 - the database row is destroyed, never soft-deleted.
    """
    conn = database.connect(db_path)
    try:
        request = _verified_request(conn, request_id)
        reason = DELETION_REASONS.get(request["type"])
        if reason is None:
            raise RequestError(f"A '{request['type']}' request does not delete a comment.")
        with database.transaction(conn):
            deleted = conn.execute(
                "DELETE FROM comments WHERE id = ?", (request["comment_id"],)
            ).rowcount
            if not deleted:
                raise RequestError(f"Comment {request['comment_id']} no longer exists.")
            database.log_deletion(
                conn,
                subject_ref=f"comment:{request['comment_id']}",
                data_category="comment",
                records=deleted,
                reason=reason,
                request_id=request_id,
            )
            _close(conn, request_id, "deleted")
    finally:
        conn.close()


def export(db_path: Path, request_id: int) -> str:
    """The linked comment as JSON, to send to the person (COMPLIANCE: RGT-01)."""
    conn = database.connect(db_path)
    try:
        request = _verified_request(conn, request_id)
        if request["type"] == "report":
            # The reporter is not the author, so they never receive the data.
            raise RequestError("A report does not give access to the comment.")
        row = conn.execute(
            "SELECT id, name, body, created_at, consent_version, consent_at, hidden"
            " FROM comments WHERE id = ?",
            (request["comment_id"],),
        ).fetchone()
    finally:
        conn.close()
    if row is None:
        raise RequestError(f"Comment {request['comment_id']} no longer exists.")
    data = dict(row)
    data["consent_text"] = CONSENT_TEXTS.get(data["consent_version"])
    data["hidden"] = bool(data["hidden"])
    ordered = ["id", "name", "body", "created_at", "consent_version", "consent_text",
               "consent_at", "hidden"]
    return json.dumps({key: data[key] for key in ordered}, ensure_ascii=False, indent=2)


def correct(
    db_path: Path, request_id: int, *, name: str | None = None, body: str | None = None
) -> None:
    """Change the name or text of the linked comment and close the request.

    COMPLIANCE: RGT-01 (correction). The new values follow the same rules as a new
    comment, contact details included (DIS-04).
    """
    changes = {}
    for field, value, limit in (("name", name, NAME_MAX_LENGTH), ("body", body, BODY_MAX_LENGTH)):
        if value is None:
            continue
        value = value.strip()
        if not value:
            raise RequestError(f"The new {field} must not be empty.")
        if len(value) > limit:
            raise RequestError(f"The new {field} must be at most {limit} characters.")
        if contains_contact_details(value):
            raise RequestError(CONTACT_DETAILS_MESSAGE)
        changes[field] = value
    if not changes:
        raise RequestError("There is nothing to change: pass --name or --body.")

    conn = database.connect(db_path)
    try:
        request = _verified_request(conn, request_id)
        if request["type"] != "correction":
            raise RequestError(f"Only a correction request can change a comment, not '{request['type']}'.")
        with database.transaction(conn):
            updated = conn.execute(
                "UPDATE comments SET name = COALESCE(?, name), body = COALESCE(?, body)"
                " WHERE id = ?",
                (changes.get("name"), changes.get("body"), request["comment_id"]),
            ).rowcount
            if not updated:
                raise RequestError(f"Comment {request['comment_id']} no longer exists.")
            _close(conn, request_id, "corrected")
    finally:
        conn.close()


def close(db_path: Path, request_id: int, outcome: str) -> None:
    if outcome not in OUTCOMES:
        raise RequestError(f"Unknown outcome '{outcome}'. Use one of: {', '.join(OUTCOMES)}")
    conn = database.connect(db_path)
    try:
        _open_request(conn, request_id)
        with database.transaction(conn):
            _close(conn, request_id, outcome)
    finally:
        conn.close()


# Records kept for five years, and the time each one is counted from. Open
# requests have no closed_at, so they are never removed.
_EXPIRING_RECORDS = (
    ("deletion_log", "DELETE FROM deletion_log WHERE executed_at < ?"),
    ("data_actions_log", "DELETE FROM data_actions_log WHERE executed_at < ?"),
    ("data_subject_requests",
     "DELETE FROM data_subject_requests WHERE status = 'closed' AND closed_at < ?"),
)


def purge_expired_records(db_path: Path, now: datetime | None = None) -> dict[str, int]:
    """Delete records older than five years and return how many went from each table.

    COMPLIANCE: RET-02, RET-05. Five years for data_subject_requests is Jana's decision.
    """
    cutoff = (now or datetime.now(UTC)) - timedelta(days=RECORDS_RETENTION_DAYS)
    removed = {}
    conn = database.connect(db_path)
    try:
        with database.transaction(conn):
            for table, sql in _EXPIRING_RECORDS:
                removed[table] = conn.execute(sql, (cutoff.isoformat(),)).rowcount
    finally:
        conn.close()
    return removed


def purge_expired_deletion_log(db_path: Path, now: datetime | None = None) -> int:
    """Delete deletion_log entries older than five years (COMPLIANCE: RET-05, RET-02)."""
    return purge_expired_records(db_path, now)["deletion_log"]


# ── helpers ──────────────────────────────────────────────────────────────────

def _open_request(conn: sqlite3.Connection, request_id: int) -> sqlite3.Row:
    row = conn.execute(
        "SELECT * FROM data_subject_requests WHERE id = ?", (request_id,)
    ).fetchone()
    if row is None:
        raise RequestError(f"Request {request_id} not found.")
    if row["status"] != "open":
        raise RequestError(f"Request {request_id} is already closed.")
    return row


def _verified_request(conn: sqlite3.Connection, request_id: int) -> sqlite3.Row:
    """An open request linked to its comment: verified, or a report that names it."""
    row = _open_request(conn, request_id)
    if row["type"] == "report":
        return row
    if row["verified_at"] is None or row["comment_id"] is None:
        raise RequestError(f"Request {request_id} is not verified yet. Run verify first.")
    return row


def _set_hidden(db_path: Path, request_id: int, hidden: bool) -> None:
    conn = database.connect(db_path)
    try:
        request = _verified_request(conn, request_id)
        if not hidden and conn.execute(
            "SELECT 1 FROM comments WHERE id = ? AND consent_version IS NULL",
            (request["comment_id"],),
        ).fetchone():
            # COMPLIANCE: CON-03 - comments posted before consent was recorded stay hidden.
            raise RequestError(
                f"Comment {request['comment_id']} has no recorded consent, so it stays hidden."
                " Close the request without unhide."
            )
        with database.transaction(conn):
            updated = conn.execute(
                "UPDATE comments SET hidden = ? WHERE id = ?",
                (int(hidden), request["comment_id"]),
            ).rowcount
        if not updated:
            raise RequestError(f"Comment {request['comment_id']} no longer exists.")
    finally:
        conn.close()


def _close(conn: sqlite3.Connection, request_id: int, outcome: str) -> None:
    conn.execute(
        "UPDATE data_subject_requests SET status = 'closed', outcome = ?, closed_at = ?"
        " WHERE id = ?",
        (outcome, database.now_iso(), request_id),
    )
