"""Scheduled clean-up runs when the app starts (COMPLIANCE: RET-02, RET-05)."""
import sqlite3
import time
from pathlib import Path

from fastapi.testclient import TestClient

from app import main
from app.api import comments as comments_api
from app.services.comments_store import CommentsStore


def _rows_left_after_startup(db_path: Path, query: str, timeout: float = 5.0) -> int:
    """Start the app and return the row count once it reaches 0 or time runs out.

    The clean-up runs in a background thread, so it can finish after start-up does.
    """
    conn = sqlite3.connect(db_path)
    try:
        with TestClient(main.app):
            deadline = time.monotonic() + timeout
            while (rows := conn.execute(query).fetchone()[0]) and time.monotonic() < deadline:
                time.sleep(0.01)
        return rows
    finally:
        conn.close()


def test_startup_removes_expired_deletion_log_entries(tmp_path, monkeypatch):
    db_path = tmp_path / "comments.db"
    CommentsStore(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO deletion_log (subject_ref, data_category, records, reason, technique, scope,"
        " executed_at) VALUES ('comment:1', 'comment', 1, 'user_request', 'hard_delete', 'db',"
        " '2000-01-01T00:00:00+00:00')"
    )
    conn.commit()
    conn.close()
    monkeypatch.setattr(comments_api, "_store", CommentsStore(db_path))

    query = "SELECT COUNT(*) FROM deletion_log WHERE executed_at LIKE '2000%'"
    assert _rows_left_after_startup(db_path, query) == 0


def test_startup_removes_requests_closed_more_than_five_years_ago(tmp_path, monkeypatch):
    db_path = tmp_path / "comments.db"
    CommentsStore(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO data_subject_requests (type, channel, received_at, due_at, status, outcome,"
        " closed_at) VALUES ('access', 'email', '2000-01-01T00:00:00+00:00',"
        " '2000-01-31T00:00:00+00:00', 'closed', 'no_data', '2000-01-02T00:00:00+00:00')"
    )
    conn.commit()
    conn.close()
    monkeypatch.setattr(comments_api, "_store", CommentsStore(db_path))

    query = "SELECT COUNT(*) FROM data_subject_requests"
    assert _rows_left_after_startup(db_path, query) == 0
