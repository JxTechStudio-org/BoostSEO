import sqlite3
import time

import pytest
from fastapi.testclient import TestClient

from app.api import comments as comments_api
from app.main import app
from app.services.comments_store import CONSENT_VERSION, CommentsStore


@pytest.fixture
def db_path(tmp_path):
    return tmp_path / "test_comments.db"


@pytest.fixture
def client(db_path):
    test_store = CommentsStore(db_path)
    app.dependency_overrides[comments_api.get_store] = lambda: test_store
    comments_api._last_submission.clear()
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_valid_submission_returns_201(client):
    response = client.post(
        "/comments",
        json={"name": "Jane", "body": "Great tool!", "consent": True},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Jane"
    assert data["body"] == "Great tool!"
    assert "email" not in data
    assert "id" in data
    assert "created_at" in data


def test_missing_body_returns_422(client):
    response = client.post("/comments", json={"name": "Jane", "consent": True})

    assert response.status_code == 422


def test_blank_field_returns_422(client):
    response = client.post(
        "/comments",
        json={"name": "   ", "body": "Great tool!", "consent": True},
    )

    assert response.status_code == 422


def test_body_too_long_returns_422(client):
    response = client.post(
        "/comments",
        json={"name": "Jane", "body": "x" * 2001, "consent": True},
    )

    assert response.status_code == 422


def test_rapid_repeat_submission_returns_429(client):
    payload = {"name": "Jane", "body": "Great tool!", "consent": True}

    first = client.post("/comments", json=payload)
    second = client.post("/comments", json=payload)

    assert first.status_code == 201
    assert second.status_code == 429


def test_different_forwarded_ips_are_not_rate_limited_against_each_other(client):
    payload = {"name": "Jane", "body": "Great tool!", "consent": True}

    first = client.post("/comments", json=payload, headers={"X-Forwarded-For": "1.2.3.4"})
    second = client.post("/comments", json=payload, headers={"X-Forwarded-For": "5.6.7.8"})

    assert first.status_code == 201
    assert second.status_code == 201


def test_same_forwarded_ip_rapid_repeat_returns_429(client):
    payload = {"name": "Jane", "body": "Great tool!", "consent": True}

    first = client.post("/comments", json=payload, headers={"X-Forwarded-For": "9.9.9.9"})
    second = client.post("/comments", json=payload, headers={"X-Forwarded-For": "9.9.9.9"})

    assert first.status_code == 201
    assert second.status_code == 429


def test_spoofed_forwarded_for_cannot_bypass_rate_limit_when_real_ip_matches(client):
    # Simulates real nginx behavior: X-Real-IP is always the true socket
    # peer (nginx overwrites it, so it can't be spoofed), while
    # X-Forwarded-For can be freely set/prepended by the client. A previous
    # version of the rate limiter trusted the first X-Forwarded-For hop,
    # letting an attacker bypass the limit by varying that header on every
    # request. With the same real IP but different (attacker-controlled)
    # X-Forwarded-For values, the second request must still be rate limited.
    payload = {"name": "Jane", "body": "Great tool!", "consent": True}

    first = client.post(
        "/comments",
        json=payload,
        headers={"X-Real-IP": "9.9.9.9", "X-Forwarded-For": "spoofed-1"},
    )
    second = client.post(
        "/comments",
        json=payload,
        headers={"X-Real-IP": "9.9.9.9", "X-Forwarded-For": "spoofed-2"},
    )

    assert first.status_code == 201
    assert second.status_code == 429


def test_last_submission_entries_are_pruned_after_expiry(client):
    payload = {"name": "Jane", "body": "Great tool!", "consent": True}

    response = client.post(
        "/comments", json=payload, headers={"X-Real-IP": "42.42.42.42"}
    )
    assert response.status_code == 201
    assert "42.42.42.42" in comments_api._last_submission

    # Backdate the recorded submission time so it looks like it happened
    # longer ago than the rate-limit window, without a real sleep.
    comments_api._last_submission["42.42.42.42"] = (
        time.time() - comments_api.RATE_LIMIT_SECONDS - 1
    )

    # A submission from a *different* IP triggers the pruning sweep inside
    # create_comment, which should evict the now-expired entry above.
    other_response = client.post(
        "/comments", json=payload, headers={"X-Real-IP": "1.1.1.1"}
    )
    assert other_response.status_code == 201
    assert "42.42.42.42" not in comments_api._last_submission


def test_honeypot_field_returns_fake_success_without_persisting(client):
    response = client.post(
        "/comments",
        json={
            "name": "Bot",
                        "body": "Buy cheap stuff now!",
            "consent": True,
            "website": "http://spam.example.com",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Bot"
    assert data["body"] == "Buy cheap stuff now!"
    assert "id" in data
    assert "created_at" in data

    listed = client.get("/comments")
    assert listed.status_code == 200
    assert listed.json() == []


def test_honeypot_field_does_not_trigger_rate_limit(client):
    payload = {
        "name": "Bot",
                "body": "Spam!",
        "consent": True,
        "website": "http://spam.example.com",
    }

    first = client.post("/comments", json=payload, headers={"X-Real-IP": "7.7.7.7"})
    assert first.status_code == 201

    # A real submission from the same IP right after should still succeed,
    # proving the honeypot POST never touched the rate limiter for this IP.
    real = client.post(
        "/comments",
        json={"name": "Jane", "body": "Great tool!", "consent": True},
        headers={"X-Real-IP": "7.7.7.7"},
    )
    assert real.status_code == 201


def test_absent_website_field_still_works_as_before(client):
    response = client.post(
        "/comments",
        json={"name": "Jane", "body": "Great tool!", "consent": True},
    )

    assert response.status_code == 201
    listed = client.get("/comments")
    assert len(listed.json()) == 1


def test_get_comments_never_includes_email(client):
    client.post(
        "/comments",
        json={"name": "Jane", "body": "Nice!", "consent": True},
    )

    response = client.get("/comments")

    assert response.status_code == 200
    comments = response.json()
    assert len(comments) == 1
    assert "email" not in comments[0]
    assert comments[0]["name"] == "Jane"


# ── Email is no longer collected (COMPLIANCE: DATA-01) ───────────────────────

def test_an_email_sent_by_an_old_client_is_ignored_and_not_stored(client, db_path):
    response = client.post(
        "/comments",
        json={"name": "Jane", "email": "fake.person@example.com", "body": "Hi", "consent": True},
    )

    assert response.status_code == 201
    assert "email" not in response.json()
    assert b"fake.person@example.com" not in db_path.read_bytes()


# ── Consent to publish (COMPLIANCE: CON-02, CON-03, DIS-01) ──────────────────

def _consent_error(response) -> str:
    assert response.status_code == 422
    [error] = [e for e in response.json()["detail"] if e["loc"][-1] == "consent"]
    return error["msg"]


def test_missing_consent_is_rejected_with_a_clear_error(client):
    response = client.post("/comments", json={"name": "Jane", "body": "Great tool!"})

    assert _consent_error(response) == "Field required"


def test_consent_false_is_rejected_with_a_clear_error(client):
    response = client.post(
        "/comments", json={"name": "Jane", "body": "Great tool!", "consent": False}
    )

    assert "agree to publish your name and comment" in _consent_error(response)


def test_consent_must_be_a_real_boolean(client):
    response = client.post(
        "/comments", json={"name": "Jane", "body": "Great tool!", "consent": "true"}
    )

    assert _consent_error(response)


def test_rejected_consent_stores_nothing(client):
    client.post("/comments", json={"name": "Jane", "body": "Great tool!", "consent": False})

    assert client.get("/comments").json() == []


def test_consent_version_and_time_are_stored_with_the_comment(client, db_path):
    created = client.post(
        "/comments", json={"name": "Jane", "body": "Great tool!", "consent": True}
    ).json()

    conn = sqlite3.connect(db_path)
    row = conn.execute(
        "SELECT consent_version, consent_at FROM comments WHERE id = ?", (created["id"],)
    ).fetchone()
    conn.close()
    assert row == (CONSENT_VERSION, created["created_at"])


# ── Contact details are refused (COMPLIANCE: DIS-04) ────────────────────────

@pytest.mark.parametrize("field", ["name", "body"])
def test_contact_details_are_rejected_in_name_and_body(client, field):
    payload = {"name": "Jane", "body": "Great tool!", "consent": True}
    payload[field] = "call me on 0551234567"

    response = client.post("/comments", json=payload)

    assert response.status_code == 422
    [error] = [e for e in response.json()["detail"] if e["loc"][-1] == field]
    assert "email addresses, phone numbers and ID numbers" in error["msg"]
    assert client.get("/comments").json() == []


def test_hidden_comments_are_not_returned(client, db_path):
    created = client.post(
        "/comments", json={"name": "Jane", "body": "Great tool!", "consent": True}
    ).json()

    CommentsStore(db_path).set_hidden(created["id"], True)

    assert client.get("/comments").json() == []


def test_comments_without_recorded_consent_are_never_returned(client, db_path):
    # COMPLIANCE: CON-03 - even if the hidden flag were cleared by mistake.
    client.post("/comments", json={"name": "Jane", "body": "Great tool!", "consent": True})
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO comments (name, body, created_at, hidden)"
        " VALUES ('Fake Person', 'Old comment', '2026-07-15T10:00:00+00:00', 0)"
    )
    conn.commit()
    conn.close()

    assert [c["body"] for c in client.get("/comments").json()] == ["Great tool!"]
