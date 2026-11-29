"""Tests for PDF/screen consistency (task 5): the PDF is built from the result the
page posts, so it always matches the screen — no second audit, no cache to drift."""
from fastapi.testclient import TestClient

from app.main import app
from app.api import analyze

client = TestClient(app)

_SAMPLE = {
    "url": "https://acme.com",
    "score": 62,
    "summary": "Average SEO.",
    "categories": [
        {"name": "Meta & Social", "score": 50, "checks": [
            {"name": "Meta Description", "status": "Failed", "message": "Missing.",
             "category": "Meta & Social", "value": "", "weight": 3},
        ]},
    ],
    "meta": {"checks_total": 21, "checks_passed": 17, "checks_warned": 3,
             "checks_failed": 1, "response_time_ms": 1500},
}


def test_download_renders_exactly_the_posted_result(monkeypatch):
    captured = {}

    def fake_build(data, path):
        captured["data"] = data
        open(path, "wb").close()

    monkeypatch.setattr(analyze, "build_pdf", fake_build)

    r = client.post("/download-pdf", json=_SAMPLE)
    assert r.status_code == 200
    # The PDF was built from the posted result as-is (not re-audited).
    assert captured["data"]["url"] == _SAMPLE["url"]
    assert captured["data"]["meta"]["checks_total"] == 21
    assert captured["data"]["categories"][0]["checks"][0]["status"] == "Failed"


def test_download_names_file_after_the_posted_domain():
    r = client.post("/download-pdf", json=_SAMPLE)
    assert r.status_code == 200
    assert "SEO_Report_acme.com_" in r.headers["content-disposition"]


def test_download_rejects_malformed_body():
    # A body missing required fields is rejected (422) instead of crashing the
    # PDF build.
    r = client.post("/download-pdf", json={"url": "https://x", "score": 1})
    assert r.status_code == 422
