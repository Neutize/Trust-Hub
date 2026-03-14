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
