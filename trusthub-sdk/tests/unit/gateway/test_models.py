"""Tests for gateway request/response models."""

from datetime import datetime, timezone

from trusthub.gateway.models import ErrorResponse, GatewayRequest, GatewayResponse


class TestGatewayRequest:
    def test_create_request(self):
        req = GatewayRequest(
            agent_did="did:trusthub:acme:abc",
            signature="deadbeef",
            algorithm="ML-DSA-65",
            fingerprint="abc123",
            target_service="payment",
            target_path="/process",
            method="POST",
            body='{"amount": 100}',
        )
        assert req.agent_did == "did:trusthub:acme:abc"
        assert req.target_service == "payment"
        assert req.body == '{"amount": 100}'

    def test_request_defaults(self):
        req = GatewayRequest(
            agent_did="did:trusthub:acme:abc",
            signature="sig",
            algorithm="ML-DSA-65",
            fingerprint="fp",
            target_service="svc",
        )
        assert req.method == "POST"
        assert req.target_path == ""
        assert req.headers == {}
        assert req.body is None
        assert req.session_id is None
        assert req.timestamp is not None

    def test_request_serialization(self):
        req = GatewayRequest(
            agent_did="did:trusthub:acme:abc",
            signature="sig",
            algorithm="ML-DSA-65",
            fingerprint="fp",
            target_service="svc",
        )
        data = req.model_dump(mode="json")
        assert data["agent_did"] == "did:trusthub:acme:abc"
        req2 = GatewayRequest(**data)
        assert req2.agent_did == req.agent_did


class TestGatewayResponse:
    def test_success_response(self):
        resp = GatewayResponse(
            request_id="req-123",
            status="ok",
            status_code=200,
            data={"result": "done"},
            audit_entry_id="entry-456",
            gateway_did="did:trusthub:gw:xyz",
        )
        assert resp.status == "ok"
        assert resp.data == {"result": "done"}

    def test_error_response(self):
        resp = GatewayResponse(
            request_id="req-789",
            status="error",
            status_code=403,
            data=None,
        )
        assert resp.status_code == 403


class TestErrorResponse:
    def test_create_error(self):
        err = ErrorResponse(error="PolicyDenied", detail="Access denied by policy")
        assert err.error == "PolicyDenied"
        assert err.detail == "Access denied by policy"
