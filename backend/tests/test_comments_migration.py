"""Upgrading an existing comments database (COMPLIANCE: DATA-01, RET-04, RET-05).

The tests start from the exact table the previous release created, filled with
synthetic data, and check that the upgrade keeps every comment but removes the
stored email addresses for good.
"""
import sqlite3

import pytest

from app.services.comments_store import CommentsStore

# The table exactly as the previous release created it.
OLD_TABLE = """
                CREATE TABLE IF NOT EXISTS comments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    body TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """

OLD_ROWS = [
    ("Fake Person", "fake.person@example.com", "Great tool!", "2026-07-15T10:00:00+00:00"),
    ("Test User", "test.user@example.org", "Very useful", "2026-08-01T21:30:00+00:00"),
    ("Sample Name", "sample.name@example.net", "Thanks", "2026-09-09T08:15:00+00:00"),
]


def _make_old_database(db_path, rows=OLD_ROWS, delete_last=False):
    conn = sqlite3.connect(db_path)
    conn.execute(OLD_TABLE)
    conn.executemany(
        "INSERT INTO comments (name, email, body, created_at) VALUES (?, ?, ?, ?)", rows
    )
    if delete_last:
        conn.execute("DELETE FROM comments WHERE id = (SELECT MAX(id) FROM comments)")
    conn.commit()
    conn.close()


def _columns(db_path, table):
    conn = sqlite3.connect(db_path)
    try:
        return [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]
    finally:
        conn.close()


def _deletion_log(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in conn.execute("SELECT * FROM deletion_log")]
    finally:
        conn.close()


def _actions_log(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in conn.execute("SELECT * FROM data_actions_log")]
    finally:
        conn.close()


def test_upgrade_keeps_every_comment(tmp_path):
    db_path = tmp_path / "comments.db"
    _make_old_database(db_path)

    store = CommentsStore(db_path)

    conn = sqlite3.connect(db_path)
    rows = conn.execute("SELECT id, name, body, created_at FROM comments ORDER BY id").fetchall()
    conn.close()
    assert rows == [
        (i + 1, name, body, created_at)
        for i, (name, _email, body, created_at) in enumerate(OLD_ROWS)
    ]
    # Kept in the table, but hidden: they have no recorded consent (see below).
    assert store.list_comments() == []


def test_upgrade_removes_the_email_column(tmp_path):
    db_path = tmp_path / "comments.db"
    _make_old_database(db_path)

    CommentsStore(db_path)

    assert "email" not in _columns(db_path, "comments")


def test_upgrade_leaves_no_email_in_the_database_file(tmp_path):
    db_path = tmp_path / "comments.db"
    _make_old_database(db_path)

    CommentsStore(db_path)

    raw = db_path.read_bytes()
    for _name, email, _body, _created in OLD_ROWS:
        assert email.encode() not in raw
    assert not (tmp_path / "comments.db-journal").exists()


def test_upgrade_records_the_deletion(tmp_path):
    db_path = tmp_path / "comments.db"
    _make_old_database(db_path)

    CommentsStore(db_path)

    [entry] = _deletion_log(db_path)
    assert entry["data_category"] == "comment_email"
    assert entry["records"] == len(OLD_ROWS)
    assert entry["reason"] == "data_minimization"
    assert entry["technique"] == "hard_delete"
    assert entry["scope"] == "db"
    assert entry["executed_at"]
    # The log records the category, never the deleted content.
    assert not any("@" in str(value) for value in entry.values())


def test_upgrade_runs_only_once(tmp_path):
    db_path = tmp_path / "comments.db"
    _make_old_database(db_path)

    CommentsStore(db_path)
    CommentsStore(db_path)

    assert len(_deletion_log(db_path)) == 1
    assert len(_actions_log(db_path)) == 1


def test_upgrade_never_reuses_the_id_of_a_deleted_comment(tmp_path):
    db_path = tmp_path / "comments.db"
    _make_old_database(db_path, delete_last=True)        # ids 1 and 2 remain, 3 was used

    store = CommentsStore(db_path)
    new = store.insert_comment("New Person", "New comment", consent_version="comment-publish-v1")

    assert new["id"] == 4


def test_old_comments_without_recorded_consent_are_hidden(tmp_path):
    # COMPLIANCE: CON-03 - publishing needs consent we can prove; old comments have none.
    db_path = tmp_path / "comments.db"
    _make_old_database(db_path)

    store = CommentsStore(db_path)

    conn = sqlite3.connect(db_path)
    rows = conn.execute("SELECT consent_version, consent_at, hidden FROM comments").fetchall()
    conn.close()
    assert rows == [(None, None, 1)] * len(OLD_ROWS)
    assert store.list_comments() == []


def test_upgrade_records_how_many_comments_were_hidden(tmp_path):
    db_path = tmp_path / "comments.db"
    _make_old_database(db_path)

    CommentsStore(db_path)

    [entry] = _actions_log(db_path)
    assert entry["action"] == "hide"
    assert entry["data_category"] == "comment"
    assert entry["records"] == len(OLD_ROWS)
    assert entry["reason"] == "no_consent_record"
    assert entry["executed_at"]


def test_new_comments_after_the_upgrade_are_visible(tmp_path):
    db_path = tmp_path / "comments.db"
    _make_old_database(db_path)

    store = CommentsStore(db_path)
    store.insert_comment("New Person", "New comment", consent_version="comment-publish-v1")

    assert [c["name"] for c in store.list_comments()] == ["New Person"]


def test_empty_old_table_is_upgraded_without_a_deletion_entry(tmp_path):
    db_path = tmp_path / "comments.db"
    _make_old_database(db_path, rows=[])

    CommentsStore(db_path)

    assert "email" not in _columns(db_path, "comments")
    assert _deletion_log(db_path) == []
    assert _actions_log(db_path) == []


def test_an_unexpected_table_stops_the_upgrade_without_changes(tmp_path):
    db_path = tmp_path / "comments.db"
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE comments (id INTEGER PRIMARY KEY, name TEXT, extra TEXT)")
    conn.execute("INSERT INTO comments (name, extra) VALUES ('Fake Person', 'keep me')")
    conn.commit()
    conn.close()

    with pytest.raises(RuntimeError, match="Unexpected comments table"):
        CommentsStore(db_path)

    assert _columns(db_path, "comments") == ["id", "name", "extra"]
