"""Handling requests from the people whose data we hold (COMPLIANCE: RGT-01 to RGT-05, RET-03 to RET-05).

All names and texts are synthetic.
"""
import json
import sqlite3
from datetime import UTC, datetime, timedelta

import pytest

from app.services import privacy_requests as pr
from app.services.comments_store import CONSENT_VERSION, CommentsStore


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "comments.db"


@pytest.fixture
def store(db_path):
    return CommentsStore(db_path)


def _add(store, name="Fake Person", body="Great tool!"):
    return store.insert_comment(name, body, consent_version=CONSENT_VERSION)


def _set_created(db_path, comment_id, created_at):
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE comments SET created_at = ? WHERE id = ?", (created_at, comment_id))
    conn.commit()
    conn.close()


def _rows(db_path, sql, params=()):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in conn.execute(sql, params)]
    finally:
        conn.close()


def _verified_request(db_path, store, request_type="deletion", body="Great tool!"):
    comment = _add(store, body=body)
    _set_created(db_path, comment["id"], "2026-12-01T10:00:00+00:00")
    request_id = pr.register(db_path, request_type)
    pr.verify(db_path, request_id, text=body, date="2026-12-01")
    return request_id, comment["id"]


def test_register_sets_a_30_day_deadline(db_path, store):
    received = datetime(2026, 12, 20, 9, 0, tzinfo=UTC)

    request_id = pr.register(db_path, "access", received_at=received)

    [row] = _rows(db_path, "SELECT * FROM data_subject_requests")
    assert row["id"] == request_id
    assert row["type"] == "access"
    assert row["channel"] == "email"
    assert row["status"] == "open"
    assert datetime.fromisoformat(row["due_at"]) - datetime.fromisoformat(row["received_at"]) == timedelta(days=30)


def test_register_rejects_an_unknown_type(db_path, store):
    with pytest.raises(pr.RequestError):
        pr.register(db_path, "marketing")


def test_open_requests_are_listed_by_deadline_with_days_left(db_path, store):
    now = datetime(2026, 12, 20, tzinfo=UTC)
    later = pr.register(db_path, "deletion", received_at=now - timedelta(days=1))
    sooner = pr.register(db_path, "objection", received_at=now - timedelta(days=25))
    closed = pr.register(db_path, "access", received_at=now - timedelta(days=29))
    pr.close(db_path, closed, outcome="no_data")

    listed = pr.list_open(db_path, now=now)

    assert [r["id"] for r in listed] == [sooner, later]
    assert [r["days_left"] for r in listed] == [5, 29]


def test_verify_links_the_comment_by_text_and_date(db_path, store):
    _request_id, comment_id = _verified_request(db_path, store)

    [row] = _rows(db_path, "SELECT comment_id, verified_at FROM data_subject_requests")
    assert row["comment_id"] == comment_id
    assert row["verified_at"]


def test_verify_uses_the_saudi_date(db_path, store):
    # 22:30 UTC on 30 Nov is 01:30 on 1 Dec in Riyadh.
    comment = _add(store)
    _set_created(db_path, comment["id"], "2026-11-30T22:30:00+00:00")
    request_id = pr.register(db_path, "deletion")

    assert pr.verify(db_path, request_id, text="Great tool!", date="2026-12-01") == comment["id"]


def test_verify_fails_when_text_or_date_do_not_match(db_path, store):
    comment = _add(store)
    _set_created(db_path, comment["id"], "2026-12-01T10:00:00+00:00")
    request_id = pr.register(db_path, "deletion")

    with pytest.raises(pr.RequestError):
        pr.verify(db_path, request_id, text="Something else", date="2026-12-01")
    with pytest.raises(pr.RequestError):
        pr.verify(db_path, request_id, text="Great tool!", date="2026-12-02")
    assert _rows(db_path, "SELECT verified_at FROM data_subject_requests") == [{"verified_at": None}]


def test_verify_asks_for_the_comment_id_when_several_match(db_path, store):
    first, second = _add(store), _add(store)
    for comment in (first, second):
        _set_created(db_path, comment["id"], "2026-12-01T10:00:00+00:00")
    request_id = pr.register(db_path, "deletion")

    with pytest.raises(pr.RequestError, match="--comment-id"):
        pr.verify(db_path, request_id, text="Great tool!", date="2026-12-01")
    assert pr.verify(
        db_path, request_id, text="Great tool!", date="2026-12-01", comment_id=second["id"]
    ) == second["id"]


def test_hide_and_unhide_a_comment_under_objection(db_path, store):
    request_id, comment_id = _verified_request(db_path, store, "objection")

    pr.hide(db_path, request_id)
    assert store.list_comments() == []

    pr.unhide(db_path, request_id)
    assert [c["id"] for c in store.list_comments()] == [comment_id]


def test_delete_needs_a_verified_request(db_path, store):
    _add(store)
    request_id = pr.register(db_path, "deletion")

    with pytest.raises(pr.RequestError, match="verify"):
        pr.delete(db_path, request_id)
    assert len(store.list_comments()) == 1


def test_delete_removes_the_comment_logs_it_and_closes_the_request(db_path, store):
    request_id, comment_id = _verified_request(db_path, store)

    pr.delete(db_path, request_id)

    assert _rows(db_path, "SELECT id FROM comments") == []
    assert b"Great tool!" not in db_path.read_bytes()
    [entry] = _rows(db_path, "SELECT * FROM deletion_log")
    assert entry["subject_ref"] == f"comment:{comment_id}"
    assert entry["data_category"] == "comment"
    assert entry["records"] == 1
    assert entry["reason"] == "user_request"
    assert entry["technique"] == "hard_delete"
    assert entry["request_id"] == request_id
    [request] = _rows(db_path, "SELECT status, outcome, closed_at FROM data_subject_requests")
    assert request["status"] == "closed"
    assert request["outcome"] == "deleted"
    assert request["closed_at"]


def test_withdrawing_consent_deletes_the_comment(db_path, store):
    # COMPLIANCE: CON-05
    request_id, _ = _verified_request(db_path, store, "withdraw_consent")

    pr.delete(db_path, request_id)

    assert store.list_comments() == []
    [entry] = _rows(db_path, "SELECT reason FROM deletion_log")
    assert entry["reason"] == "consent_withdrawn"


def test_reports_and_corrections_are_separate_from_deletion(db_path, store):
    assert "report" in pr.REQUEST_TYPES
    assert "correction" in pr.REQUEST_TYPES


def test_access_and_correction_requests_cannot_delete(db_path, store):
    for request_type in ("access", "correction"):
        request_id, _ = _verified_request(db_path, store, request_type, body=request_type)
        with pytest.raises(pr.RequestError, match="does not delete"):
            pr.delete(db_path, request_id)


def test_export_returns_the_comment_as_json(db_path, store):
    # COMPLIANCE: RGT-01 (a copy in a common electronic format)
    request_id, comment_id = _verified_request(db_path, store, "access")

    exported = json.loads(pr.export(db_path, request_id))

    assert exported == {
        "id": comment_id,
        "name": "Fake Person",
        "body": "Great tool!",
        "created_at": "2026-12-01T10:00:00+00:00",
        "consent_version": CONSENT_VERSION,
        "consent_text": {
            "ar": "أوافق على نشر اسمي وتعليقي",
            "en": "I agree to publish my name and comment.",
        },
        "consent_at": exported["consent_at"],
        "hidden": False,
    }


def test_close_rejects_an_unknown_outcome(db_path, store):
    request_id = pr.register(db_path, "access")

    with pytest.raises(pr.RequestError):
        pr.close(db_path, request_id, outcome="whatever")


def test_deletion_log_entries_expire_after_five_years(db_path, store):
    # COMPLIANCE: RET-05 retention of the log itself
    now = datetime(2031, 12, 21, tzinfo=UTC)
    conn = sqlite3.connect(db_path)
    conn.executemany(
        "INSERT INTO deletion_log (subject_ref, data_category, records, reason, technique, scope,"
        " executed_at) VALUES ('comment:1', 'comment', 1, 'user_request', 'hard_delete', 'db', ?)",
        [("2026-12-20T00:00:00+00:00",), ("2026-12-22T00:00:00+00:00",)],
    )
    conn.commit()
    conn.close()

    removed = pr.purge_expired_deletion_log(db_path, now=now)

    assert removed == 1
    assert [r["executed_at"] for r in _rows(db_path, "SELECT executed_at FROM deletion_log")] == [
        "2026-12-22T00:00:00+00:00"
    ]


def _insert_log(db_path, table, executed_at):
    conn = sqlite3.connect(db_path)
    if table == "data_actions_log":
        conn.execute(
            "INSERT INTO data_actions_log (action, data_category, records, reason, executed_at)"
            " VALUES ('hide', 'comment', 1, 'no_consent_record', ?)", (executed_at,),
        )
    conn.commit()
    conn.close()


def test_closed_requests_expire_after_five_years_open_ones_never(db_path, store):
    # Jana's decision: data_subject_requests are kept for five years after closing.
    now = datetime(2031, 12, 21, tzinfo=UTC)
    old_closed = pr.register(db_path, "access", received_at=datetime(2026, 11, 1, tzinfo=UTC))
    recent_closed = pr.register(db_path, "access", received_at=datetime(2026, 11, 1, tzinfo=UTC))
    still_open = pr.register(db_path, "deletion", received_at=datetime(2026, 11, 1, tzinfo=UTC))
    for request_id in (old_closed, recent_closed):
        pr.close(db_path, request_id, outcome="no_data")
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE data_subject_requests SET closed_at = '2026-12-20T00:00:00+00:00'"
                 " WHERE id = ?", (old_closed,))
    conn.execute("UPDATE data_subject_requests SET closed_at = '2026-12-22T00:00:00+00:00'"
                 " WHERE id = ?", (recent_closed,))
    conn.commit()
    conn.close()

    removed = pr.purge_expired_records(db_path, now=now)

    assert removed["data_subject_requests"] == 1
    ids = [r["id"] for r in _rows(db_path, "SELECT id FROM data_subject_requests ORDER BY id")]
    assert ids == [recent_closed, still_open]


def test_purge_also_covers_deletion_log_and_actions_log(db_path, store):
    now = datetime(2031, 12, 21, tzinfo=UTC)
    _insert_log(db_path, "data_actions_log", "2026-12-20T00:00:00+00:00")
    _insert_log(db_path, "data_actions_log", "2026-12-22T00:00:00+00:00")

    removed = pr.purge_expired_records(db_path, now=now)

    assert removed["data_actions_log"] == 1
    assert removed["deletion_log"] == 0
    assert len(_rows(db_path, "SELECT id FROM data_actions_log")) == 1


# ── correction requests (RGT-01) ─────────────────────────────────────────────

def test_correct_changes_the_text_and_closes_the_request(db_path, store):
    request_id, _ = _verified_request(db_path, store, "correction")

    pr.correct(db_path, request_id, body="Great tool, thanks!")

    [row] = _rows(db_path, "SELECT name, body, created_at FROM comments")
    assert row["body"] == "Great tool, thanks!"
    assert row["name"] == "Fake Person"
    assert row["created_at"] == "2026-12-01T10:00:00+00:00"
    [request] = _rows(db_path, "SELECT status, outcome FROM data_subject_requests")
    assert request == {"status": "closed", "outcome": "corrected"}


def test_correct_can_change_the_name(db_path, store):
    request_id, _ = _verified_request(db_path, store, "correction")

    pr.correct(db_path, request_id, name="Fake P.")

    assert _rows(db_path, "SELECT name, body FROM comments") == [
        {"name": "Fake P.", "body": "Great tool!"}
    ]


def test_correct_needs_a_verified_correction_request(db_path, store):
    _add(store)
    unverified = pr.register(db_path, "correction")
    with pytest.raises(pr.RequestError, match="verify"):
        pr.correct(db_path, unverified, body="New text")

    deletion, _ = _verified_request(db_path, store, "deletion", body="Other text")
    with pytest.raises(pr.RequestError, match="correction"):
        pr.correct(db_path, deletion, body="New text")


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({}, "nothing to change"),
        ({"body": "   "}, "must not be empty"),
        ({"body": "x" * 2001}, "2000"),
        ({"name": "x" * 101}, "100"),
        ({"body": "call me on 0551234567"}, "phone"),
    ],
)
def test_correct_applies_the_same_rules_as_posting(db_path, store, changes, message):
    request_id, _ = _verified_request(db_path, store, "correction")

    with pytest.raises(pr.RequestError, match=message):
        pr.correct(db_path, request_id, **changes)
    assert _rows(db_path, "SELECT body FROM comments") == [{"body": "Great tool!"}]


# ── reported comments (DIS-04) ───────────────────────────────────────────────

def test_report_is_linked_to_the_comment_with_a_72_hour_deadline(db_path, store):
    comment = _add(store)
    received = datetime(2026, 12, 20, 9, 0, tzinfo=UTC)

    request_id = pr.register(db_path, "report", received_at=received, comment_id=comment["id"])

    [row] = _rows(db_path, "SELECT * FROM data_subject_requests")
    assert row["id"] == request_id
    assert row["comment_id"] == comment["id"]
    assert row["verified_at"] is None          # the reporter is not the author
    assert datetime.fromisoformat(row["due_at"]) - received == timedelta(hours=72)


def test_report_needs_an_existing_comment(db_path, store):
    with pytest.raises(pr.RequestError, match="--comment-id"):
        pr.register(db_path, "report")
    with pytest.raises(pr.RequestError, match="not found"):
        pr.register(db_path, "report", comment_id=99)
    assert _rows(db_path, "SELECT id FROM data_subject_requests") == []


def test_only_reports_take_a_comment_id_at_registration(db_path, store):
    comment = _add(store)

    with pytest.raises(pr.RequestError, match="verify"):
        pr.register(db_path, "deletion", comment_id=comment["id"])


def test_report_can_hide_then_delete_the_comment(db_path, store):
    comment = _add(store)
    request_id = pr.register(db_path, "report", comment_id=comment["id"])

    pr.hide(db_path, request_id)
    assert store.list_comments() == []
    pr.delete(db_path, request_id)

    assert _rows(db_path, "SELECT id FROM comments") == []
    [entry] = _rows(db_path, "SELECT subject_ref, reason, request_id FROM deletion_log")
    assert entry == {
        "subject_ref": f"comment:{comment['id']}",
        "reason": "reported_content",
        "request_id": request_id,
    }
    [request] = _rows(db_path, "SELECT status, outcome FROM data_subject_requests")
    assert request == {"status": "closed", "outcome": "deleted"}


def test_a_rejected_report_shows_the_comment_again(db_path, store):
    comment = _add(store)
    request_id = pr.register(db_path, "report", comment_id=comment["id"])
    pr.hide(db_path, request_id)

    pr.unhide(db_path, request_id)
    pr.close(db_path, request_id, outcome="not_upheld")

    assert [c["id"] for c in store.list_comments()] == [comment["id"]]


def test_report_cannot_verify_export_or_correct(db_path, store):
    # The reporter is not the author: they never get the data or change it.
    comment = _add(store)
    request_id = pr.register(db_path, "report", comment_id=comment["id"])

    with pytest.raises(pr.RequestError, match="report"):
        pr.verify(db_path, request_id, text="Great tool!", date="2026-12-01")
    with pytest.raises(pr.RequestError, match="report"):
        pr.export(db_path, request_id)
    with pytest.raises(pr.RequestError, match="correction"):
        pr.correct(db_path, request_id, body="New text")


def test_list_shows_hours_left(db_path, store):
    comment = _add(store)
    now = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
    pr.register(db_path, "report", received_at=now - timedelta(hours=2), comment_id=comment["id"])

    [listed] = pr.list_open(db_path, now=now)

    assert listed["hours_left"] == 70
    assert listed["days_left"] == 2


# ── comments posted before consent was recorded (CON-03) ─────────────────────

def _add_without_consent(db_path, store):
    """A comment as the upgrade leaves it: no consent record, hidden."""
    comment = _add(store)
    conn = sqlite3.connect(db_path)
    conn.execute(
        "UPDATE comments SET consent_version = NULL, consent_at = NULL, hidden = 1 WHERE id = ?",
        (comment["id"],),
    )
    conn.commit()
    conn.close()
    return comment["id"]


def test_a_comment_without_consent_cannot_be_shown_again(db_path, store):
    # Jana's decision, 2026-12-23: these comments stay hidden.
    comment_id = _add_without_consent(db_path, store)
    request_id = pr.register(db_path, "report", comment_id=comment_id)

    with pytest.raises(pr.RequestError, match="no recorded consent"):
        pr.unhide(db_path, request_id)

    assert _rows(db_path, "SELECT hidden FROM comments") == [{"hidden": 1}]
    pr.close(db_path, request_id, outcome="not_upheld")     # the request can still be closed
    assert store.list_comments() == []


def test_a_comment_without_consent_can_still_be_deleted(db_path, store):
    comment_id = _add_without_consent(db_path, store)
    request_id = pr.register(db_path, "report", comment_id=comment_id)

    pr.delete(db_path, request_id)

    assert _rows(db_path, "SELECT id FROM comments") == []
