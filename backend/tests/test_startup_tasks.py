"""Scheduled clean-up runs when the app starts (COMPLIANCE: RET-02, RET-05)."""
import sqlite3

from fastapi.testclient import TestClient

from app import main
from app.api import comments as comments_api
from app.services.comments_store import CommentsStore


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

    with TestClient(main.app):
        pass

    conn = sqlite3.connect(db_path)
    remaining = conn.execute(
        "SELECT COUNT(*) FROM deletion_log WHERE executed_at LIKE '2000%'"
    ).fetchone()[0]
    conn.close()
    assert remaining == 0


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

    with TestClient(main.app):
        pass

    conn = sqlite3.connect(db_path)
    remaining = conn.execute("SELECT COUNT(*) FROM data_subject_requests").fetchone()[0]
    conn.close()
    assert remaining == 0
