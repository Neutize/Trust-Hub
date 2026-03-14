"""Proxy route — the main forwarding endpoint."""

from __future__ import annotations

import time
import uuid

from fastapi import APIRouter, HTTPException, Request

from trusthub.exceptions import (
    DIDNotFoundError,
    PolicyDeniedError,
    RateLimitExceededError,
    UpstreamServiceError,
    VerificationError,
)
from trusthub.gateway.models import GatewayRequest, GatewayResponse

router = APIRouter(prefix="/proxy", tags=["proxy"])


@router.post("/{service_name}/{path:path}")
async def proxy_request(
    request: Request,
    service_name: str,
    path: str,
    body: GatewayRequest,
):
    """Forward a verified request to an upstream service.

    The request must include Trust Hub identity headers (agent_did, signature, etc.).
    The gateway verifies identity, enforces policy, rate-limits, and audit-logs.
    """
    app = request.app
    request_id = str(uuid.uuid4())
    start_time = time.monotonic()

    identity_verifier = app.state.identity_verifier
    policy_enforcer = app.state.policy_enforcer
    rate_limiter = app.state.rate_limiter
    audit_mw = app.state.audit_middleware
    proxy_client = app.state.proxy_client
    gateway_agent = app.state.gateway_agent

    # 1. Rate limit check
    try:
        rate_limiter.check(body.agent_did)
    except RateLimitExceededError as e:
        audit_mw.log_response(body.agent_did, "proxy", "failure", request_id, 429)
        raise HTTPException(status_code=429, detail=str(e))

    # 2. Identity verification
    payload = (body.body or "").encode()
    try:
        identity_verifier.verify(
            body.agent_did, body.signature, body.algorithm, payload,
        )
    except DIDNotFoundError as e:
        audit_mw.log_response(body.agent_did, "proxy", "failure", request_id, 404)
        raise HTTPException(status_code=404, detail=str(e))
    except VerificationError as e:
        audit_mw.log_response(body.agent_did, "proxy", "failure", request_id, 401)
        raise HTTPException(status_code=401, detail=str(e))

    # 3. Policy enforcement
    try:
        policy_enforcer.enforce(body.agent_did, "tool_call", f"service:{service_name}")
    except PolicyDeniedError as e:
        audit_mw.log_response(body.agent_did, "proxy", "failure", request_id, 403)
        raise HTTPException(status_code=403, detail=str(e))

    # 4. Log request
    audit_mw.log_request(body.agent_did, "proxy", f"service:{service_name}", request_id)

    # 5. Forward to upstream
    try:
        result = await proxy_client.forward(
            service_name=service_name,
            path=path,
            method=body.method,
            headers=body.headers,
            body=payload if body.body else None,
        )
    except UpstreamServiceError as e:
        duration = (time.monotonic() - start_time) * 1000
        audit_mw.log_response(body.agent_did, "proxy", "error", request_id, 502, duration)
        raise HTTPException(status_code=502, detail=str(e))

    # 6. Sign response
    duration = (time.monotonic() - start_time) * 1000
    signed = gateway_agent.sign_message(result.body)

    audit_mw.log_response(
        body.agent_did, "proxy", "success", request_id,
        result.status_code, duration,
    )

    return GatewayResponse(
        request_id=request_id,
        status="ok",
        status_code=result.status_code,
        data=result.body.decode(errors="replace"),
        audit_entry_id=request_id,
        gateway_did=gateway_agent.did,
        gateway_signature=signed.signature.hex(),
    )
