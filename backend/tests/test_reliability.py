"""Reliability tests: bad input, slow sites and oversized pages (task 4).

The page fetch now goes through url_guard.safe_stream_get, which pins the request
to a validated IP (SSRF protection, task 3) while streaming the body and capping
its size (task 4). These tests drive it with a fake streaming client so they stay
offline and deterministic.
"""
import asyncio

import httpx
import pytest
from fastapi import HTTPException

import app.core.url_guard as url_guard
import app.services.fetcher as fetcher


def run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


class _FakeStreamResp:
    def __init__(self, status=200, headers=None, body=b"", chunks=None):
        self.status_code = status
        self.is_redirect = status in (301, 302, 303, 307, 308)
        self.headers = headers or {}
        self.encoding = "utf-8"
        self._chunks = chunks if chunks is not None else [body]
        self._gen = None

    def aiter_bytes(self):
        self._gen = self._agen()
        return self._gen

    async def _agen(self):
        for chunk in self._chunks:
            yield chunk

    async def aclose(self):
        if self._gen is not None:
            await self._gen.aclose()


class _FakeStreamClient:
    """Stands in for an httpx client's .stream(), one queued response per hop.

    The context manager closes the body iterator on exit, mirroring how httpx
    releases a streamed response — including when the read is aborted early.
    """

    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []

    def stream(self, method, url, **kwargs):
        self.calls.append({"method": method, "url": str(url), **kwargs})
        resp = self._responses.pop(0)

        class _Ctx:
            async def __aenter__(self_inner):
                return resp

            async def __aexit__(self_inner, *exc):
                await resp.aclose()
                return False

        return _Ctx()


@pytest.fixture(autouse=True)
def _offline_dns(monkeypatch):
    # safe_stream_get resolves the host for SSRF; return a fixed public IP so the
    # tests stay offline. Pinning then rewrites the connect URL to this IP.
    async def fake_validated_ips(url):
        return "e.com", {"93.184.216.34"}

    monkeypatch.setattr(url_guard, "_validated_ips", fake_validated_ips)


# ── safe_stream_get: streaming + size cap ──────────────────────────────────
def test_stream_returns_text_for_normal_page():
    client = _FakeStreamClient([_FakeStreamResp(body=b"<html>ok</html>")])
    final_url, html = run(
        url_guard.safe_stream_get(client, "https://e.com", fetcher.MAX_PAGE_BYTES)
    )
    assert "<html>ok</html>" in html
    assert final_url == "https://e.com"


def test_stream_follows_redirects():
    client = _FakeStreamClient([
        _FakeStreamResp(302, headers={"location": "https://e.com/final"}),
        _FakeStreamResp(body=b"final page"),
    ])
    final_url, html = run(
        url_guard.safe_stream_get(client, "https://e.com", fetcher.MAX_PAGE_BYTES)
    )
    assert "final page" in html
    assert final_url.endswith("/final")


def test_stream_aborts_on_oversized_body():
    # Body streamed in chunks that together exceed the cap: aborted mid-stream.
    chunks = [b"a" * 1000] * ((fetcher.MAX_PAGE_BYTES // 1000) + 2)
    client = _FakeStreamClient([_FakeStreamResp(chunks=chunks)])
    with pytest.raises(url_guard.PageTooLargeError):
        run(url_guard.safe_stream_get(client, "https://e.com", fetcher.MAX_PAGE_BYTES))


def test_stream_rejects_large_declared_content_length():
    client = _FakeStreamClient([
        _FakeStreamResp(headers={"content-length": str(fetcher.MAX_PAGE_BYTES + 1)}, body=b"x")
    ])
    with pytest.raises(url_guard.PageTooLargeError):
        run(url_guard.safe_stream_get(client, "https://e.com", 10))  # tiny cap


# ── fetch_and_audit: failures map to clear status codes ────────────────────
def test_slow_site_returns_504(monkeypatch):
    async def slow(client, url, max_bytes):
        raise httpx.ReadTimeout("too slow")

    monkeypatch.setattr(fetcher, "safe_stream_get", slow)
    with pytest.raises(HTTPException) as exc:
        run(fetcher.fetch_and_audit("example.com"))
    assert exc.value.status_code == 504


def test_connection_error_returns_502(monkeypatch):
    async def broken(client, url, max_bytes):
        raise httpx.ConnectError("no route")

    monkeypatch.setattr(fetcher, "safe_stream_get", broken)
    with pytest.raises(HTTPException) as exc:
        run(fetcher.fetch_and_audit("example.com"))
    assert exc.value.status_code == 502


def test_oversized_page_returns_413(monkeypatch):
    async def huge(client, url, max_bytes):
        raise url_guard.PageTooLargeError

    monkeypatch.setattr(fetcher, "safe_stream_get", huge)
    with pytest.raises(HTTPException) as exc:
        run(fetcher.fetch_and_audit("example.com"))
    assert exc.value.status_code == 413


def test_bad_url_returns_400(monkeypatch):
    async def unsafe(client, url, max_bytes):
        raise url_guard.UnsafeURLError("blocked")

    monkeypatch.setattr(fetcher, "safe_stream_get", unsafe)
    with pytest.raises(HTTPException) as exc:
        run(fetcher.fetch_and_audit("example.com"))
    assert exc.value.status_code == 400


def test_normal_page_is_audited(monkeypatch):
    async def ok(client, url, max_bytes):
        return "https://example.com", "<html></html>"

    async def fake_audit(html, final_url, ms):
        return {"ok": True}

    monkeypatch.setattr(fetcher, "safe_stream_get", ok)
    monkeypatch.setattr(fetcher, "run_audit", fake_audit)
    assert run(fetcher.fetch_and_audit("https://example.com")) == {"ok": True}
