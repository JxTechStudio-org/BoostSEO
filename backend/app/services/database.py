"""The SQLite database that holds comments and the privacy records.

There is no migration tool, so ``prepare`` brings any existing database up to the
current schema when the app or the CLI opens it. Every step is safe to run again.
"""
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

COMMENTS_TABLE = """
CREATE TABLE {name} (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL,
    consent_version TEXT,                   -- NULL for comments posted before consent existed
    consent_at TEXT,
    hidden INTEGER NOT NULL DEFAULT 0 CHECK (hidden IN (0, 1))
)
"""
COMMENTS_COLUMNS = ["id", "name", "body", "created_at", "consent_version", "consent_at", "hidden"]
# The table as releases before 2026-12-20 created it, with the email column.
LEGACY_COMMENTS_COLUMNS = ["id", "name", "email", "body", "created_at"]

# COMPLIANCE: RET-05 - what was destroyed (category, never content), when, how and why.
DELETION_LOG_TABLE = """
CREATE TABLE IF NOT EXISTS deletion_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_ref TEXT NOT NULL,
    data_category TEXT NOT NULL,
    records INTEGER NOT NULL,
    reason TEXT NOT NULL CHECK (reason IN ('user_request', 'consent_withdrawn', 'objection',
                                           'reported_content', 'data_minimization',
                                           'retention_expired')),
    technique TEXT NOT NULL,
    scope TEXT NOT NULL,
    request_id INTEGER,
    executed_at TEXT NOT NULL
)
"""

# COMPLIANCE: RGT-04 - every request, its status and its deadline.
REQUESTS_TABLE = """
CREATE TABLE IF NOT EXISTS data_subject_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL CHECK (type IN ('deletion', 'withdraw_consent', 'objection',
                                       'access', 'correction', 'report')),
    channel TEXT NOT NULL CHECK (channel IN ('email')),
    received_at TEXT NOT NULL,
    due_at TEXT NOT NULL,
    comment_id INTEGER,
    verified_at TEXT,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'closed')),
    outcome TEXT,
    closed_at TEXT
)
"""

# Changes to personal data that are not deletions, such as hiding comments in bulk.
# Like deletion_log it holds counts and categories, never content.
DATA_ACTIONS_LOG_TABLE = """
CREATE TABLE IF NOT EXISTS data_actions_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action TEXT NOT NULL CHECK (action IN ('hide')),
    data_category TEXT NOT NULL,
    records INTEGER NOT NULL,
    reason TEXT NOT NULL CHECK (reason IN ('no_consent_record')),
    executed_at TEXT NOT NULL
)
"""


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def connect(db_path: Path) -> sqlite3.Connection:
    """Open the database in autocommit mode; use ``transaction`` for writes."""
    conn = sqlite3.connect(db_path, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    # COMPLIANCE: RET-04 - overwrite deleted content instead of leaving it in free pages.
    conn.execute("PRAGMA secure_delete = ON")
    return conn


@contextmanager
def transaction(conn: sqlite3.Connection):
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    conn.execute("COMMIT")


def prepare(db_path: Path) -> None:
    """Create the tables, or upgrade an older database to the current schema."""
    conn = connect(db_path)
    try:
        with transaction(conn):
            conn.execute(DELETION_LOG_TABLE)
            conn.execute(REQUESTS_TABLE)
            conn.execute(DATA_ACTIONS_LOG_TABLE)
            columns = [row["name"] for row in conn.execute("PRAGMA table_info(comments)")]
            if not columns:
                conn.execute(COMMENTS_TABLE.format(name="comments"))
                rebuilt = False
            elif columns == LEGACY_COMMENTS_COLUMNS:
                _upgrade_legacy_comments(conn)
                rebuilt = True
            elif columns == COMMENTS_COLUMNS:
                rebuilt = False
            else:
                # Stop rather than guess, so no column is ever dropped by accident.
                raise RuntimeError(f"Unexpected comments table columns: {columns}")
        if rebuilt:
            # Rewrite the file so no page of the old table (with the emails) is left on disk.
            conn.execute("VACUUM")
    finally:
        conn.close()


def _upgrade_legacy_comments(conn: sqlite3.Connection) -> None:
    """Move comments to the current table without the email column.

    COMPLIANCE: DATA-01 - the email column is not copied, so stored emails are
    destroyed, and the destruction is recorded in deletion_log (RET-05).

    COMPLIANCE: CON-03 - old comments have no consent record (NULL), so they are
    hidden; the number hidden is recorded in data_actions_log. Hiding can be undone.
    """
    emails = conn.execute(
        "SELECT COUNT(*) FROM comments WHERE email IS NOT NULL AND email != ''"
    ).fetchone()[0]
    old_seq = conn.execute(
        "SELECT seq FROM sqlite_sequence WHERE name = 'comments'"
    ).fetchone()

    conn.execute("DROP TABLE IF EXISTS comments_new")
    conn.execute(COMMENTS_TABLE.format(name="comments_new"))
    hidden = conn.execute(
        "INSERT INTO comments_new (id, name, body, created_at, hidden)"
        " SELECT id, name, body, created_at, 1 FROM comments"
    ).rowcount
    conn.execute("DROP TABLE comments")
    conn.execute("ALTER TABLE comments_new RENAME TO comments")

    # Keep the id counter, so the id of an already deleted comment is never reused.
    if old_seq is not None:
        updated = conn.execute(
            "UPDATE sqlite_sequence SET seq = MAX(seq, ?) WHERE name = 'comments'",
            (old_seq["seq"],),
        ).rowcount
        if not updated:
            conn.execute(
                "INSERT INTO sqlite_sequence (name, seq) VALUES ('comments', ?)",
                (old_seq["seq"],),
            )

    if emails:
        log_deletion(
            conn,
            subject_ref="all_commenters",
            data_category="comment_email",
            records=emails,
            reason="data_minimization",
        )
    if hidden:
        conn.execute(
            "INSERT INTO data_actions_log (action, data_category, records, reason, executed_at)"
            " VALUES ('hide', 'comment', ?, 'no_consent_record', ?)",
            (hidden, now_iso()),
        )


def log_deletion(
    conn: sqlite3.Connection,
    *,
    subject_ref: str,
    data_category: str,
    records: int,
    reason: str,
    request_id: int | None = None,
) -> None:
    """Record a destruction in deletion_log. Call inside the deleting transaction.

    The scope is the database only: backups on the server are not touched here
    and are tracked separately (see docs/compliance/security.md, SEC-07).
    """
    conn.execute(
        "INSERT INTO deletion_log (subject_ref, data_category, records, reason, technique,"
        " scope, request_id, executed_at) VALUES (?, ?, ?, ?, 'hard_delete', 'db', ?, ?)",
        (subject_ref, data_category, records, reason, request_id, now_iso()),
    )
