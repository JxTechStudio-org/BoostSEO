"""Tests for the audit store and PDF/screen consistency (task 5)."""
from fastapi.testclient import TestClient

from app.core import audit_cache
from app.main import app
from app.api import analyze

client = TestClient(app)

_AUDIT = {
    "url": "http://x",
    "score": 50,
    "summary": "",
    "categories": [],
    "meta": {"checks_total": 1, "checks_passed": 1, "checks_warned": 0,
             "checks_failed": 0, "response_time_ms": 1},
}


def test_store_and_get_by_id():
    audit_cache._store.clear()
    rid = audit_cache.store_result({"score": 1})
    assert isinstance(rid, str) and rid
    assert audit_cache.get_result(rid) == {"score": 1}


def test_each_result_gets_its_own_id():
    audit_cache._store.clear()
    a = audit_cache.store_result({"url": "http://a"})
    b = audit_cache.store_result({"url": "http://b"})
    assert a != b


def test_unknown_id_returns_none():
    audit_cache._store.clear()
    assert audit_cache.get_result("nope") is None


def test_result_expires():
    audit_cache._store.clear()
    rid = audit_cache.store_result({"score": 1})
    saved_at, result = audit_cache._store[rid]
    audit_cache._store[rid] = (saved_at - audit_cache.TTL_SECONDS - 1, result)
    assert audit_cache.get_result(rid) is None


def test_pdf_uses_server_stored_result(monkeypatch):
    """The PDF is built from the result /analyze produced, found by report id
    (no second audit) — so it always matches what the screen showed."""
    audit_cache._store.clear()
    runs = {"n": 0}

    async def fake_audit(url):
        runs["n"] += 1
        return {**_AUDIT, "run": runs["n"], "url": url}

    captured = {}

    def fake_build(data, path):
        captured["data"] = data
        open(path, "wb").close()

    monkeypatch.setattr(analyze, "fetch_and_audit", fake_audit)
    monkeypatch.setattr(analyze, "build_pdf", fake_build)

    rid = client.get("/analyze", params={"url": "http://x"}).json()["report_id"]
    resp = client.get("/download-pdf", params={"report_id": rid})

    assert resp.status_code == 200
    assert captured["data"]["run"] == 1
    assert runs["n"] == 1   # the download did not run a second audit


def test_cannot_forge_a_report_without_a_real_analysis():
    """Finding (review): a report can't be fabricated. The download takes only a
    server-issued id, so a made-up id — with no server analysis behind it —
    returns 404 instead of a PDF. The caller can't supply its own numbers."""
    audit_cache._store.clear()
    resp = client.get("/download-pdf", params={"report_id": "made-up-id"})
    assert resp.status_code == 404


def test_expired_report_returns_404(monkeypatch):
    """An expired result is reported, not silently re-audited with new numbers."""
    audit_cache._store.clear()

    async def fake_audit(url):
        return {**_AUDIT, "url": url}

    monkeypatch.setattr(analyze, "fetch_and_audit", fake_audit)
    rid = client.get("/analyze", params={"url": "http://x"}).json()["report_id"]
    saved_at, result = audit_cache._store[rid]
    audit_cache._store[rid] = (saved_at - audit_cache.TTL_SECONDS - 1, result)

    resp = client.get("/download-pdf", params={"report_id": rid})
    assert resp.status_code == 404
