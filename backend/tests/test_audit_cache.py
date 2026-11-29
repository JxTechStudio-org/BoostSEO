"""Tests for the audit store and PDF/screen consistency (task 5, finding: mismatch)."""
from fastapi.testclient import TestClient

from app.core import audit_cache
from app.main import app
from app.api import analyze


def test_store_and_get_by_id():
    audit_cache._store.clear()
    rid = audit_cache.store_result({"score": 1})
    assert isinstance(rid, str) and rid
    assert audit_cache.get_result(rid) == {"score": 1}


def test_each_result_gets_its_own_id():
    audit_cache._store.clear()
    rid_a = audit_cache.store_result({"url": "http://a"})
    rid_b = audit_cache.store_result({"url": "http://b"})
    assert rid_a != rid_b
    assert audit_cache.get_result(rid_a) == {"url": "http://a"}
    assert audit_cache.get_result(rid_b) == {"url": "http://b"}


def test_unknown_id_returns_none():
    audit_cache._store.clear()
    assert audit_cache.get_result("does-not-exist") is None


def test_result_expires():
    audit_cache._store.clear()
    rid = audit_cache.store_result({"score": 1})
    saved_at, result = audit_cache._store[rid]
    audit_cache._store[rid] = (saved_at - audit_cache.TTL_SECONDS - 1, result)
    assert audit_cache.get_result(rid) is None


def test_pdf_reuses_screen_result_by_id(monkeypatch):
    """The PDF uses the exact result /analyze produced, found by report id."""
    audit_cache._store.clear()
    runs = {"n": 0}

    async def fake_audit(url):
        runs["n"] += 1
        return {"run": runs["n"], "url": url}

    captured = {}

    def fake_build_pdf(data, path):
        captured["data"] = data
        open(path, "wb").close()

    monkeypatch.setattr(analyze, "fetch_and_audit", fake_audit)
    monkeypatch.setattr(analyze, "build_pdf", fake_build_pdf)

    client = TestClient(app)
    screen = client.get("/analyze", params={"url": "http://x"}).json()
    report_id = screen["report_id"]
    resp = client.get("/download-pdf", params={"report_id": report_id})

    assert resp.status_code == 200
    # The PDF was built from the same result (no second audit ran).
    assert captured["data"]["run"] == 1
    assert runs["n"] == 1


def test_download_is_tied_to_id_not_the_url(monkeypatch):
    """Finding: changing the URL field after an audit must not change the PDF.

    The download takes a report id, not a URL, so a stale/unknown id can only
    return 404 — it can never silently audit and report a different site.
    """
    audit_cache._store.clear()

    async def fake_audit(url):
        return {"url": url}

    monkeypatch.setattr(analyze, "fetch_and_audit", fake_audit)

    client = TestClient(app)
    # A URL that was never analyzed has no report id, so its download 404s
    # instead of re-auditing.
    resp = client.get("/download-pdf", params={"report_id": "never-analyzed"})
    assert resp.status_code == 404


def test_expired_report_returns_404(monkeypatch):
    """An expired result is reported, not silently re-audited with new numbers."""
    audit_cache._store.clear()

    async def fake_audit(url):
        return {"url": url, "score": 1}

    monkeypatch.setattr(analyze, "fetch_and_audit", fake_audit)

    client = TestClient(app)
    report_id = client.get("/analyze", params={"url": "http://x"}).json()["report_id"]
    # Age the entry past its TTL.
    saved_at, result = audit_cache._store[report_id]
    audit_cache._store[report_id] = (saved_at - audit_cache.TTL_SECONDS - 1, result)

    resp = client.get("/download-pdf", params={"report_id": report_id})
    assert resp.status_code == 404
