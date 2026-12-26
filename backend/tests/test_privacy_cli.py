"""The command-line tool the team uses for privacy requests (COMPLIANCE: RGT-01 to RGT-04)."""
import sqlite3

from app import cli
from app.services.comments_store import CONSENT_VERSION, CommentsStore


def test_cli_walks_a_deletion_request_from_start_to_end(tmp_path, capsys):
    db_path = tmp_path / "comments.db"
    comment = CommentsStore(db_path).insert_comment(
        "Fake Person", "Great tool!", consent_version=CONSENT_VERSION
    )
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE comments SET created_at = '2026-12-01T10:00:00+00:00' WHERE id = ?",
        (comment["id"],),
    )
    conn.commit()
    conn.close()
    db = ["--db", str(db_path)]

    assert cli.main([*db, "register", "--type", "deletion"]) == 0
    assert "Request 1" in capsys.readouterr().out

    assert cli.main([*db, "list"]) == 0
    assert "deletion" in capsys.readouterr().out

    assert cli.main([*db, "verify", "1", "--text", "Great tool!", "--date", "2026-12-01"]) == 0
    assert cli.main([*db, "delete", "1"]) == 0
    capsys.readouterr()

    assert cli.main([*db, "list"]) == 0
    assert "No open requests" in capsys.readouterr().out
    assert CommentsStore(db_path).list_comments() == []


def test_cli_reports_errors_without_a_traceback(tmp_path, capsys):
    db = ["--db", str(tmp_path / "comments.db")]

    assert cli.main([*db, "delete", "99"]) == 1
    assert "Error:" in capsys.readouterr().err


def test_cli_handles_a_report_and_a_correction(tmp_path, capsys):
    db_path = tmp_path / "comments.db"
    store = CommentsStore(db_path)
    reported = store.insert_comment("Fake Person", "Spam text", consent_version=CONSENT_VERSION)
    own = store.insert_comment("Test User", "Nice tool", consent_version=CONSENT_VERSION)
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE comments SET created_at = '2026-12-01T10:00:00+00:00'")
    conn.commit()
    conn.close()
    db = ["--db", str(db_path)]

    assert cli.main([*db, "register", "--type", "report", "--comment-id", str(reported["id"])]) == 0
    assert "72 hours" in capsys.readouterr().out
    assert cli.main([*db, "list"]) == 0
    assert "hours left" in capsys.readouterr().out
    assert cli.main([*db, "delete", "1"]) == 0

    assert cli.main([*db, "register", "--type", "correction"]) == 0
    assert cli.main([*db, "verify", "2", "--text", "Nice tool", "--date", "2026-12-01"]) == 0
    assert cli.main([*db, "correct", "2", "--body", "Very nice tool"]) == 0
    capsys.readouterr()

    assert [(c["id"], c["body"]) for c in store.list_comments()] == [(own["id"], "Very nice tool")]
