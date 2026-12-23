"""Tests for the background analysis: POST /analyze and GET /analyze/{job_id}.

All network access is faked, so the tests run offline.
"""
import asyncio
import threading
import time
from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient

import app.api.analyze as analyze_mod
from app.api import comments as comments_api
from app.core import audit_cache, job_store, url_guard
from app.main import app
from app.services import analysis_runner, fetcher, seo_engine
from app.services.comments_store import CommentsStore

STEPS = ["fetching_page", "checking_page", "checking_links", "scoring"]
URL = "https://example.com/?email=fake.person@example.com"


def _page(links: int) -> str:
    anchors = "".join(f'<a href="https://example.com/p{i}">p{i}</a>' for i in range(links))
    return f"<html><head><title>Hi</title></head><body>{anchors}</body></html>"


@pytest.fixture(autouse=True)
def _clean_state():
    def reset():
        job_store._jobs.clear()
        audit_cache._store.clear()
        analyze_mod._analyze_limiter._hits.clear()
        analyze_mod._poll_limiter._hits.clear()

    reset()
    yield
    reset()


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Starting the app also cleans up the comments database: use a temporary one.
    monkeypatch.setattr(comments_api, "_store", CommentsStore(tmp_path / "comments.db"))
    # The context manager keeps one event loop alive between requests, as uvicorn
    # does, so background analyses keep running after the POST has returned.
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def site(monkeypatch):
    """A fake website; tests change its page or make a stage wait on a gate."""
    fake = SimpleNamespace(html=_page(links=20), error=None,
                           page_gate=threading.Event(), links_gate=threading.Event(),
                           links_before_gate=1000)
    fake.page_gate.set()
    fake.links_gate.set()
    checked = {"links": 0}

    async def wait(gate):
        while not gate.is_set():
            await asyncio.sleep(0.002)

    async def fake_stream_get(client, url, max_bytes, **kwargs):
        await wait(fake.page_gate)
        if fake.error is not None:
            raise fake.error
        return "https://example.com", fake.html

    async def fake_get(client, url, **kwargs):
        return httpx.Response(200)

    async def fake_request(client, method, url, **kwargs):
        checked["links"] += 1
        if checked["links"] > fake.links_before_gate:
            await wait(fake.links_gate)
        return httpx.Response(200)

    monkeypatch.setattr(fetcher, "safe_stream_get", fake_stream_get)
    monkeypatch.setattr(seo_engine, "safe_get", fake_get)
    monkeypatch.setattr(seo_engine, "safe_request", fake_request)
    yield fake
    fake.page_gate.set()
    fake.links_gate.set()


def _start(client, url=URL) -> str:
    response = client.post("/analyze", json={"url": url})
    assert response.status_code == 202
    return response.json()["job_id"]


def _poll_until(client, job_id, condition, timeout=5.0) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        # Reset the poll limit: these loops poll far faster than a browser does.
        analyze_mod._poll_limiter._hits.clear()
        body = client.get(f"/analyze/{job_id}").json()
        if condition(body):
            return body
        time.sleep(0.005)
    pytest.fail(f"condition not reached, last response: {body}")


def _finish(client, job_id) -> dict:
    return _poll_until(client, job_id, lambda body: body["status"] != "running")


# ── POST /analyze ───────────────────────────────────────────────────────────
def test_post_returns_202_before_the_page_is_fetched(client, site):
    site.page_gate.clear()
    response = client.post("/analyze", json={"url": URL})
    assert response.status_code == 202
    assert set(response.json()) == {"job_id"}
    body = client.get(f"/analyze/{response.json()['job_id']}").json()
    assert body == {"status": "running", "progress": 10, "step": "fetching_page"}


def test_post_without_a_url_is_rejected(client):
    assert client.post("/analyze", json={}).status_code == 422


def test_post_and_the_old_get_share_one_rate_limit(client, site):
    for _ in range(5):
        _start(client)
        assert client.get("/analyze", params={"url": URL}).status_code == 200
    assert client.post("/analyze", json={"url": URL}).status_code == 429
    assert client.get("/analyze", params={"url": URL}).status_code == 429


def test_post_returns_503_when_too_many_analyses_are_running(client, site, monkeypatch):
    monkeypatch.setattr(job_store, "MAX_RUNNING", 2)
    site.page_gate.clear()
    first = _start(client)
    _start(client)
    assert client.post("/analyze", json={"url": URL}).status_code == 503
    site.page_gate.set()
    _finish(client, first)
    _start(client)      # a slot is free again


# ── GET /analyze/{job_id} ───────────────────────────────────────────────────
def test_done_result_matches_the_old_endpoint(client, site):
    body = _finish(client, _start(client))
    assert set(body) == {"status", "progress", "result"}
    assert (body["status"], body["progress"]) == ("done", 100)

    old = client.get("/analyze", params={"url": URL}).json()
    new = body["result"]
    assert audit_cache.get_result(new.pop("report_id")) is not None
    old.pop("report_id")
    for result in (old, new):       # the measured time differs from run to run
        result["meta"].pop("response_time_ms")
        for checks in [result["checks"], *(c["checks"] for c in result["categories"])]:
            for check in checks:
                if check["category"] == "Performance":
                    check.pop("value")
                    check.pop("message")
    assert new == old


def test_result_can_be_downloaded_as_pdf(client, site):
    report_id = _finish(client, _start(client))["result"]["report_id"]
    response = client.get("/download-pdf", params={"report_id": report_id})
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")


def test_progress_moves_with_the_links_that_finished(client, site):
    site.links_before_gate = 9
    site.links_gate.clear()
    job_id = _start(client)
    # robots.txt + sitemap + 9 of 20 links = 11 of 22 checks, half of 50..90
    body = _poll_until(client, job_id, lambda b: b.get("progress") == 70)
    assert body == {"status": "running", "progress": 70, "step": "checking_links"}
    time.sleep(0.05)
    assert client.get(f"/analyze/{job_id}").json()["progress"] == 70    # no fake movement
    site.links_gate.set()
    assert _finish(client, job_id)["status"] == "done"


@pytest.mark.parametrize("links", [0, 3, 20])
def test_steps_run_in_order_and_progress_never_goes_back(site, monkeypatch, links):
    site.html = _page(links)
    seen = []
    real_update = job_store.update_job

    def record(job_id, step, progress):
        seen.append((step, progress))
        real_update(job_id, step, progress)

    monkeypatch.setattr(job_store, "update_job", record)

    async def go():
        job_id = analysis_runner.start_analysis(URL)
        await asyncio.gather(*analysis_runner._tasks)
        return job_store.get_job(job_id)

    # Not asyncio.run(): it clears the current loop that test_seo_engine.py uses.
    loop = asyncio.new_event_loop()
    try:
        assert loop.run_until_complete(go()).status == "done"
    finally:
        loop.close()
    assert list(dict.fromkeys(step for step, _ in seen)) == STEPS
    progress = [value for _, value in seen]
    assert progress == sorted(progress)
    first = {step: value for step, value in reversed(seen)}
    assert first == {"fetching_page": 10, "checking_page": 40, "checking_links": 50, "scoring": 95}
    assert [v for s, v in seen if s == "checking_links"][-1] == 90
    assert len([s for s, _ in seen if s == "checking_links"]) == 1 + 2 + links


def test_server_answers_while_the_page_checks_run(client, site, monkeypatch):
    """The page checks are CPU work: they must not block the polling requests."""
    release = threading.Event()
    real_check = seo_engine._check_title

    def slow_check(soup):
        release.wait(5)
        return real_check(soup)

    monkeypatch.setattr(seo_engine, "_check_title", slow_check)
    job_id = _start(client)
    try:
        body = _poll_until(client, job_id, lambda b: b.get("step") == "checking_page", timeout=2)
        assert body["progress"] == 40
    finally:
        release.set()
    assert _finish(client, job_id)["status"] == "done"


def test_unknown_job_returns_404(client):
    assert client.get("/analyze/made-up-id").status_code == 404


def test_expired_job_returns_404(client, site):
    job_id = _start(client)
    _finish(client, job_id)
    job_store._jobs[job_id].finished_at -= job_store.TTL_SECONDS + 1
    assert client.get(f"/analyze/{job_id}").status_code == 404
    assert job_id not in job_store._jobs


def test_polling_has_its_own_limit(client, site):
    job_id = _start(client)
    _finish(client, job_id)
    analyze_mod._poll_limiter._hits.clear()
    for _ in range(120):
        assert client.get(f"/analyze/{job_id}").status_code == 200
    assert client.get(f"/analyze/{job_id}").status_code == 429
    _start(client)      # polling did not use up the analysis limit


# ── Errors ──────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("error, code", [
    (url_guard.UnsafeURLError("Blocked internal address: 10.0.0.1"), "blocked_url"),
    (url_guard.PageTooLargeError(), "page_too_large"),
    (httpx.ReadTimeout("secret detail"), "fetch_timeout"),
    (httpx.ConnectError("secret detail"), "fetch_failed"),
    (OSError("secret detail"), "fetch_failed"),
    (RuntimeError("secret detail"), "internal_error"),
])
def test_failures_have_a_stable_code_and_a_safe_message(client, site, error, code):
    site.error = error
    body = _finish(client, _start(client))
    assert set(body) == {"status", "error"}
    assert body["status"] == "failed"
    assert body["error"] == {"code": code, "message": analysis_runner.ERROR_MESSAGES[code]}
    for leaked in ("secret", "10.0.0.1", "example.com"):
        assert leaked not in str(body)


@pytest.mark.parametrize("url, code", [
    ("", "invalid_url"),
    ("httpfoo", "invalid_url"),
    ("https://[bad", "invalid_url"),
    ("https://a..b", "invalid_url"),
    ("http://127.0.0.1", "blocked_url"),
    ("http://169.254.169.254/latest", "blocked_url"),
])
def test_bad_urls_are_reported_by_the_real_guard(client, url, code):
    assert _finish(client, _start(client, url))["error"]["code"] == code


def test_too_many_redirects_is_a_fetch_failure(client, monkeypatch):
    async def fake_ips(url):
        return "example.com", {"93.184.216.34"}

    real_client = httpx.AsyncClient
    transport = httpx.MockTransport(
        lambda request: httpx.Response(302, headers={"location": "https://example.com/again"}))
    monkeypatch.setattr(url_guard, "_validated_ips", fake_ips)
    monkeypatch.setattr(fetcher.httpx, "AsyncClient",
                        lambda **kwargs: real_client(transport=transport, **kwargs))
    assert _finish(client, _start(client))["error"]["code"] == "fetch_failed"


def test_a_bug_in_the_checks_is_an_internal_error(client, site, monkeypatch):
    def broken(soup):
        raise ValueError("secret detail")

    monkeypatch.setattr(seo_engine, "_check_title", broken)
    assert _finish(client, _start(client))["error"]["code"] == "internal_error"


def test_analysis_that_never_ends_is_stopped(client, site, monkeypatch):
    monkeypatch.setattr(analysis_runner, "ANALYSIS_TIMEOUT_SECONDS", 0.05)
    site.page_gate.clear()
    assert _finish(client, _start(client))["error"]["code"] == "analysis_timeout"


@pytest.mark.parametrize("href", ["http://[bad", "//[bad"])
def test_a_malformed_link_counts_as_broken_and_the_analysis_continues(client, monkeypatch, href):
    async def fake_stream_get(client, url, max_bytes, **kwargs):
        return "https://example.com", f'<a href="{href}">x</a>'

    async def fake_get(client, url, **kwargs):
        return httpx.Response(200)

    # safe_request stays real: it must reject the link without any network access.
    monkeypatch.setattr(fetcher, "safe_stream_get", fake_stream_get)
    monkeypatch.setattr(seo_engine, "safe_get", fake_get)
    body = _finish(client, _start(client))
    assert body["status"] == "done"
    links = next(c for c in body["result"]["checks"] if c["name"] == "Broken Links")
    assert (links["status"], links["value"]) == ("Failed", "1/1 broken")
    assert client.get("/analyze", params={"url": URL}).status_code == 200


# ── Job store ───────────────────────────────────────────────────────────────
def test_store_limits():
    assert job_store.TTL_SECONDS == 600
    assert job_store.MAX_JOBS == 200
    assert job_store.MAX_RUNNING == 20


def test_full_store_drops_the_oldest_finished_job_and_never_a_running_one(monkeypatch):
    monkeypatch.setattr(job_store, "MAX_JOBS", 3)
    running, older, newer = (job_store.create_job() for _ in range(3))
    job_store.finish_job(older, {})
    job_store.fail_job(newer, "fetch_failed", "x")
    job_store._jobs[older].finished_at -= 5
    job_store.create_job()
    assert job_store.get_job(older) is None
    assert job_store.get_job(running) is not None
    assert job_store.get_job(newer) is not None


def test_expired_jobs_are_removed_when_a_new_one_starts():
    old = job_store.create_job()
    job_store.finish_job(old, {})
    job_store._jobs[old].finished_at -= job_store.TTL_SECONDS + 1
    job_store.create_job()
    assert old not in job_store._jobs
