"""Tests for the PDF endpoint using a per-request temp file (task 3, finding 4)."""
import glob
import os
import tempfile

from fastapi.testclient import TestClient

from app.main import app
from app.api import analyze

client = TestClient(app)
# A client that returns the 500 instead of re-raising, so we can assert on the
# response and then check that no temp file was left behind.
err_client = TestClient(app, raise_server_exceptions=False)

_SAMPLE = {
    "url": "https://example.com",
    "score": 80,
    "summary": "Good.",
    "categories": [
        {"name": "Meta & Social", "score": 100, "checks": [
            {"name": "Title Tag", "status": "Passed", "message": "OK"},
        ]},
    ],
    "meta": {"checks_total": 1, "checks_passed": 1, "checks_warned": 0,
             "checks_failed": 0, "response_time_ms": 5},
}


async def _fake_fetch(url):
    return dict(_SAMPLE)


def _report_id(monkeypatch):
    monkeypatch.setattr(analyze, "fetch_and_audit", _fake_fetch)
    return client.get("/analyze", params={"url": "example.com"}).json()["report_id"]


def test_download_pdf_uses_temp_file_not_fixed_name(tmp_path, monkeypatch):
    # run from an empty cwd and confirm no fixed file is created there
    monkeypatch.chdir(tmp_path)
    report_id = _report_id(monkeypatch)
    r = client.get("/download-pdf", params={"report_id": report_id})
    assert r.status_code == 200
    assert r.content[:4] == b"%PDF"
    assert not os.path.exists(tmp_path / "SEO_Detailed_Report.pdf")


def test_download_pdf_removes_temp_file_when_build_fails(tmp_path, monkeypatch):
    # If building the PDF raises, the temp file must not be left on disk.
    report_id = _report_id(monkeypatch)

    def _boom(data, path):
        raise RuntimeError("render failed")

    monkeypatch.setattr(analyze, "build_pdf", _boom)

    # Create the temp files inside tmp_path so we can assert the dir is clean.
    real_mkstemp = tempfile.mkstemp

    def _mkstemp(*args, **kwargs):
        kwargs["dir"] = str(tmp_path)
        return real_mkstemp(*args, **kwargs)

    monkeypatch.setattr(analyze.tempfile, "mkstemp", _mkstemp)

    r = err_client.get("/download-pdf", params={"report_id": report_id})
    assert r.status_code == 500
    assert glob.glob(str(tmp_path / "seo_report_*.pdf")) == []
