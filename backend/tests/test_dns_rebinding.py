"""DNS rebinding tests (task 3, finding 1 review follow-up).

Validating a hostname and then letting the HTTP client resolve it a second time
is a TOCTOU gap: the name can return a public IP during the check and an
internal one when the client connects (DNS rebinding). The guard now resolves
once and pins the request to the validated IP, keeping the hostname only in the
Host header and the TLS SNI. These tests prove the request is pinned.
"""
import asyncio

import httpx
import pytest

from app.core.url_guard import UnsafeURLError, safe_get, safe_stream_get


def run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


class _RecordingClient:
    """Stands in for an httpx client and records the request it is handed."""

    def __init__(self):
        self.calls = []

    async def request(self, method, url, **kwargs):
        self.calls.append({"method": method, "url": str(url), **kwargs})
        # Mirror httpx: the response carries the request it was made with, whose
        # URL is the pinned IP (that is what callers would wrongly see).
        return httpx.Response(200, text="ok", request=httpx.Request(method, url))


def test_request_is_pinned_to_validated_ip(monkeypatch):
    # The hostname resolves to a public IP at validation time.
    async def fake_resolve(host):
        return {"8.8.8.8"}

    monkeypatch.setattr("app.core.url_guard._resolve", fake_resolve)

    client = _RecordingClient()
    resp = run(safe_get(client, "https://rebind.example.com/path?q=1"))
    assert resp.status_code == 200

    call = client.calls[0]
    # The connection goes to the validated IP, not the hostname (so the client
    # cannot re-resolve the name to an internal address).
    assert "8.8.8.8" in call["url"]
    assert "rebind.example.com" not in call["url"]
    assert "q=1" in call["url"]  # path and query are preserved
    # The hostname is preserved for routing and TLS certificate verification.
    assert call["headers"]["Host"] == "rebind.example.com"
    assert call["extensions"] == {"sni_hostname": "rebind.example.com"}


def test_response_url_keeps_real_host_not_pinned_ip(monkeypatch):
    # Finding 1 review follow-up: the connection is pinned to the IP, but the
    # response URL must still read as the real hostname. Everything downstream
    # (run_audit, the origin for robots.txt/sitemap, broken-link resolution, and
    # the report's URL) is built from response.url, so if it were the pinned IP
    # the Host would be wrong on follow-up requests and the report would show an
    # IP. This test fails if the IP leaks into response.url.
    async def fake_resolve(host):
        return {"8.8.8.8"}

    monkeypatch.setattr("app.core.url_guard._resolve", fake_resolve)

    client = _RecordingClient()
    resp = run(safe_get(client, "https://seo.example.com/page?q=1"))

    # Connection still went to the validated IP (pinning intact)...
    assert "8.8.8.8" in client.calls[0]["url"]
    # ...but callers see the real hostname URL, not the IP.
    assert str(resp.url) == "https://seo.example.com/page?q=1"
    assert "8.8.8.8" not in str(resp.url)


def test_dual_stack_host_pins_to_ipv4(monkeypatch):
    # Finding 1 review follow-up: a host with both IPv4 and IPv6 must be pinned
    # to the IPv4 address — the container has no IPv6 route, and a plain
    # sorted(ips)[0] would pick the IPv6 address and the connection would hang.
    async def fake_resolve(host):
        return {"2606:2800:21f:cb07:6820:80da:af6b:8b2c", "93.184.215.14"}

    monkeypatch.setattr("app.core.url_guard._resolve", fake_resolve)

    client = _RecordingClient()
    run(safe_get(client, "https://dual.example.com/"))

    call = client.calls[0]
    assert "93.184.215.14" in call["url"]
    assert "2606:2800" not in call["url"]


class _StreamResp:
    def __init__(self, body=b"<html>ok</html>"):
        self._body = body
        self.is_redirect = False
        self.headers = {}
        self.encoding = "utf-8"

    async def aiter_bytes(self):
        yield self._body


class _RecordingStreamClient:
    """Stands in for an httpx client's .stream() and records the request."""

    def __init__(self):
        self.calls = []

    def stream(self, method, url, **kwargs):
        self.calls.append({"method": method, "url": str(url), **kwargs})

        class _Ctx:
            async def __aenter__(self_inner):
                return _StreamResp()

            async def __aexit__(self_inner, *exc):
                return False

        return _Ctx()


def test_stream_get_is_pinned_to_validated_ip(monkeypatch):
    # The streaming fetch used by the audit (task 4) must pin to the validated IP
    # exactly like safe_get, so streaming the body can't reopen DNS rebinding.
    async def fake_resolve(host):
        return {"8.8.8.8"}

    monkeypatch.setattr("app.core.url_guard._resolve", fake_resolve)

    client = _RecordingStreamClient()
    final_url, html = run(
        safe_stream_get(client, "https://rebind.example.com/path?q=1", 5_000_000)
    )
    assert html == "<html>ok</html>"

    call = client.calls[0]
    # Connection goes to the validated IP, not the hostname (no re-resolution).
    assert "8.8.8.8" in call["url"]
    assert "rebind.example.com" not in call["url"]
    assert "q=1" in call["url"]
    # Hostname kept for routing and TLS; caller still sees the real URL.
    assert call["headers"]["Host"] == "rebind.example.com"
    assert call["extensions"] == {"sni_hostname": "rebind.example.com"}
    assert final_url == "https://rebind.example.com/path?q=1"


def test_pinned_request_still_blocks_internal_resolution(monkeypatch):
    # A name that resolves to an internal address is rejected before any
    # request is made (pinning never reaches a blocked IP).
    async def fake_resolve(host):
        return {"169.254.169.254"}

    monkeypatch.setattr("app.core.url_guard._resolve", fake_resolve)

    client = _RecordingClient()
    with pytest.raises(UnsafeURLError):
        run(safe_get(client, "https://rebind.example.com/"))
    assert client.calls == []  # no request was ever sent
