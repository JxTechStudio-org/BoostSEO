import sqlite3

from app.services.comments_store import CONSENT_VERSION, CommentsStore


def _add(store, name="Jane", body="Great tool!"):
    return store.insert_comment(name, body, consent_version=CONSENT_VERSION)


def test_insert_comment_returns_the_public_fields_only(tmp_path):
    store = CommentsStore(tmp_path / "test.db")

    result = _add(store)

    assert set(result) == {"id", "name", "body", "created_at"}
    assert result["name"] == "Jane"
    assert result["body"] == "Great tool!"
    assert isinstance(result["id"], int)


def test_insert_comment_stores_consent_version_and_time(tmp_path):
    # COMPLIANCE: CON-03
    db_path = tmp_path / "test.db"
    store = CommentsStore(db_path)

    result = _add(store)

    conn = sqlite3.connect(db_path)
    row = conn.execute(
        "SELECT consent_version, consent_at, hidden FROM comments WHERE id = ?", (result["id"],)
    ).fetchone()
    conn.close()
    assert row == (CONSENT_VERSION, result["created_at"], 0)


def test_new_database_has_no_email_column(tmp_path):
    db_path = tmp_path / "test.db"
    CommentsStore(db_path)

    conn = sqlite3.connect(db_path)
    columns = [row[1] for row in conn.execute("PRAGMA table_info(comments)")]
    conn.close()
    assert "email" not in columns


def test_list_comments_returns_newest_first(tmp_path):
    store = CommentsStore(tmp_path / "test.db")
    _add(store, "Alice", "First comment")
    _add(store, "Bob", "Second comment")

    assert [c["name"] for c in store.list_comments()] == ["Bob", "Alice"]


def test_list_comments_respects_limit(tmp_path):
    store = CommentsStore(tmp_path / "test.db")
    for i in range(5):
        _add(store, f"User{i}")

    assert len(store.list_comments(limit=2)) == 2


def test_list_comments_skips_hidden_comments(tmp_path):
    # COMPLIANCE: RGT-05
    store = CommentsStore(tmp_path / "test.db")
    hidden = _add(store, "Alice")
    _add(store, "Bob")

    store.set_hidden(hidden["id"], True)

    assert [c["name"] for c in store.list_comments()] == ["Bob"]


def test_store_creates_data_directory_and_table(tmp_path):
    db_path = tmp_path / "nested" / "comments.db"

    store = CommentsStore(db_path)

    assert db_path.parent.is_dir()
    assert store.list_comments() == []
