"""Tests for gateway configuration."""

from pathlib import Path

from trusthub.constants import DEFAULT_GATEWAY_HOST, DEFAULT_GATEWAY_PORT, DEFAULT_RATE_LIMIT_RPM
from trusthub.gateway.config import GatewayConfig, ServiceRegistration


class TestServiceRegistration:
    def test_create(self):
        svc = ServiceRegistration(name="payment", url="http://localhost:9001")
        assert svc.name == "payment"
        assert svc.url == "http://localhost:9001"
        assert svc.required_capabilities == []

    def test_with_capabilities(self):
        svc = ServiceRegistration(
            name="payment",
            url="http://localhost:9001",
            required_capabilities=["tool:payment_api"],
            description="Payment processing service",
        )
        assert svc.required_capabilities == ["tool:payment_api"]
        assert svc.description == "Payment processing service"


class TestGatewayConfig:
    def test_defaults(self):
        config = GatewayConfig()
        assert config.host == DEFAULT_GATEWAY_HOST
        assert config.port == DEFAULT_GATEWAY_PORT
        assert config.rate_limit_rpm == DEFAULT_RATE_LIMIT_RPM
        assert config.require_encryption is False
        assert config.security_level == 3
        assert config.policy_path is None
        assert config.upstream_services == {}

    def test_custom_config(self):
        config = GatewayConfig(
            host="0.0.0.0",
            port=9000,
            policy_path=Path("/etc/trusthub/policy.yaml"),
            rate_limit_rpm=120,
            require_encryption=True,
            security_level=5,
            gateway_org="my-org",
        )
        assert config.host == "0.0.0.0"
        assert config.port == 9000
        assert config.security_level == 5
        assert config.gateway_org == "my-org"

    def test_with_upstream_services(self):
        config = GatewayConfig(
            upstream_services={
                "payment": ServiceRegistration(name="payment", url="http://localhost:9001"),
                "search": ServiceRegistration(name="search", url="http://localhost:9002"),
            }
        )
        assert len(config.upstream_services) == 2
        assert config.upstream_services["payment"].url == "http://localhost:9001"
