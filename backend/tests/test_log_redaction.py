"""Personal data must not reach the server logs (COMPLIANCE: SEC-06).

All values here are synthetic.
"""
import logging
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

from app.core.log_redaction import RedactAccessLog, RedactExceptions

BACKEND_DIR = Path(__file__).resolve().parents[1]
FAKE_EMAIL = "fake.person@example.com"


def _access_record(path: str) -> logging.LogRecord:
    return logging.LogRecord(
        "uvicorn.access", logging.INFO, __file__, 1,
        '%s - "%s %s HTTP/%s" %d',
        ("127.0.0.1:5000", "GET", path, "1.1", 200), None,
    )


def _format_exception(exc: BaseException) -> str:
    """Raise ``exc``, log it through the filter, and return the final log text."""
    try:
        raise exc
    except type(exc):
        record = logging.LogRecord(
            "uvicorn.error", logging.ERROR, __file__, 1,
            "Exception in ASGI application\n", (), sys.exc_info(),
        )
    assert RedactExceptions().filter(record)
    return logging.Formatter("%(message)s").format(record)


def test_access_log_drops_the_query_string():
    record = _access_record(f"/analyze?url=https://example.com/?email={FAKE_EMAIL}")
    assert RedactAccessLog().filter(record)
    line = record.getMessage()
    assert FAKE_EMAIL not in line
    assert '"GET /analyze?[redacted] HTTP/1.1" 200' in line


def test_access_log_keeps_a_path_without_a_query():
    record = _access_record("/comments")
    assert RedactAccessLog().filter(record)
    assert '"GET /comments HTTP/1.1" 200' in record.getMessage()


def test_access_log_leaves_unexpected_records_alone():
    record = logging.LogRecord("uvicorn.access", logging.INFO, __file__, 1, "hello", (), None)
    assert RedactAccessLog().filter(record)
    assert record.getMessage() == "hello"


def test_exception_log_keeps_type_and_location_but_not_the_message():
    text = _format_exception(RuntimeError(f"failed for {FAKE_EMAIL}"))
    assert FAKE_EMAIL not in text
    assert "RuntimeError" in text
    assert "test_log_redaction.py" in text
    assert "_format_exception" in text


def test_exception_log_redacts_chained_exceptions():
    error = RuntimeError(f"outer {FAKE_EMAIL}")
    error.__cause__ = ValueError(f"inner {FAKE_EMAIL}")
    text = _format_exception(error)
    assert FAKE_EMAIL not in text
    assert "ValueError" in text and "RuntimeError" in text


def test_exception_log_redacts_exceptions_inside_a_group():
    text = _format_exception(
        ExceptionGroup(f"group {FAKE_EMAIL}", [ValueError(f"inner {FAKE_EMAIL}")])
    )
    assert FAKE_EMAIL not in text
    assert "ExceptionGroup" in text and "ValueError" in text


@pytest.fixture
def live_server(tmp_path):
    """Run the app with the same uvicorn command as production, logging to a file."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    log_path = tmp_path / "server.log"
    with log_path.open("w") as log_file:
        process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app",
             "--host", "127.0.0.1", "--port", str(port)],
            cwd=BACKEND_DIR, stdout=log_file, stderr=subprocess.STDOUT,
            env={**os.environ, "PYTHONUNBUFFERED": "1"},
        )
        try:
            base_url = f"http://127.0.0.1:{port}"
            for _ in range(100):
                try:
                    httpx.get(f"{base_url}/openapi.json", timeout=1)
                    break
                except httpx.TransportError:
                    time.sleep(0.1)
            else:
                pytest.fail("server did not start: " + log_path.read_text())
            yield base_url, log_path
        finally:
            process.terminate()
            process.wait(timeout=10)


def test_running_server_writes_no_personal_data_to_its_logs(live_server):
    base_url, log_path = live_server
    # Rejected by the SSRF guard before any outbound request is made.
    httpx.get(f"{base_url}/analyze", params={"url": f"http://127.0.0.1/?email={FAKE_EMAIL}"})
    time.sleep(0.3)
    log = log_path.read_text()
    assert "GET /analyze" in log
    assert "fake.person" not in log


def test_background_analysis_writes_no_personal_data_to_the_logs(live_server):
    base_url, log_path = live_server
    # The first URL is rejected by the SSRF guard, the second is malformed.
    for url in (f"http://127.0.0.1/?email={FAKE_EMAIL}", f"https://[{FAKE_EMAIL}"):
        job_id = httpx.post(f"{base_url}/analyze", json={"url": url}).json()["job_id"]
        for _ in range(50):
            body = httpx.get(f"{base_url}/analyze/{job_id}").json()
            if body["status"] != "running":
                break
            time.sleep(0.05)
        assert body["status"] == "failed"
        assert "fake.person" not in str(body)
    time.sleep(0.3)
    log = log_path.read_text()
    assert "POST /analyze" in log
    assert "fake.person" not in log
