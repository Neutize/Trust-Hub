"""Tests for the proxy client."""

import pytest

from trusthub.exceptions import UpstreamServiceError
from trusthub.gateway.config import ServiceRegistration
from trusthub.gateway.proxy import ProxyClient, ProxyResult


class TestProxyResult:
    def test_create_result(self):
        result = ProxyResult(status_code=200, body=b'{"ok": true}')
        assert result.status_code == 200
        assert result.body == b'{"ok": true}'
        assert result.headers == {}

    def test_result_with_headers(self):
        result = ProxyResult(
            status_code=200,
            body=b"ok",
            headers={"content-type": "text/plain"},
        )
        assert result.headers["content-type"] == "text/plain"


class TestProxyClient:
    def test_register_service(self):
        client = ProxyClient()
        svc = ServiceRegistration(name="payment", url="http://localhost:9001")
        client.register_service(svc)
        assert client.get_service("payment") is not None
        assert "payment" in client.list_services()

    def test_get_unknown_service(self):
        client = ProxyClient()
        assert client.get_service("unknown") is None

    def test_list_services(self):
        client = ProxyClient({
            "a": ServiceRegistration(name="a", url="http://a"),
            "b": ServiceRegistration(name="b", url="http://b"),
        })
        services = client.list_services()
        assert "a" in services
        assert "b" in services

    @pytest.mark.asyncio
    async def test_forward_unknown_service(self):
        client = ProxyClient()
        with pytest.raises(UpstreamServiceError, match="Unknown service"):
            await client.forward("nonexistent")

    @pytest.mark.asyncio
    async def test_forward_unreachable(self):
        client = ProxyClient({
            "bad": ServiceRegistration(name="bad", url="http://127.0.0.1:1"),
        })
        with pytest.raises(UpstreamServiceError, match="Upstream request failed"):
            await client.forward("bad", timeout=1.0)

    @pytest.mark.parametrize("path", [
        "../admin", "..;/..;/admin", "..%2Fadmin", "%2e%2e/admin", "%252e%252e/admin", "a/..\\admin", "a?all=1",
        "a%3Fall=1", "a#b", "a\r\nb",
    ])
    async def test_the_path_stays_inside_the_service(self, path):
        client = ProxyClient({"svc": ServiceRegistration(name="svc", url="http://127.0.0.1:1/v1")})
        with pytest.raises(UpstreamServiceError, match="not allowed"):
            await client.forward("svc", path=path)

    async def test_method_and_connection_headers_are_controlled(self, monkeypatch):
        import httpx

        sent = []

        async def record(self, **request):
            sent.append(request)
            return httpx.Response(200)

        monkeypatch.setattr(httpx.AsyncClient, "request", record)
        client = ProxyClient({"svc": ServiceRegistration(name="svc", url="http://svc/v1/",
                                                         forward_headers=["X-Team"])})
        with pytest.raises(UpstreamServiceError, match="Method"):
            await client.forward("svc", method="CONNECT")
        await client.forward("svc", path="items/1", headers={
            "Host": "admin", "X-Forwarded-For": "127.0.0.1", "X_Forwarded_For": "127.0.0.1",
            "X-Original-URL": "/admin", "X-HTTP-Method-Override": "DELETE", "X-Team": "a", "Accept": "text/plain"})
        assert sent[0]["url"] == "http://svc/v1/items/1"
        assert sent[0]["headers"] == {"Accept": "text/plain", "X-Team": "a"}
