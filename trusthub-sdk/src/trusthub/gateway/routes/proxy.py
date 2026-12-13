"""Proxy route — the main forwarding endpoint."""

from __future__ import annotations

import time
import uuid

from fastapi import APIRouter, HTTPException, Request

from trusthub.adr.models import BehaviorEvent
from trusthub.constants import BehaviorEventType, ResponseAction
from trusthub.exceptions import (
    AgentQuarantinedError,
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

    # 3. Policy enforcement. The outcome is recorded as behavior, and a quarantined
    # identity is refused whatever the policy says. This comes after the signature check, so
    # knowing another identity's DID is not enough to get it quarantined.
    denied = None
    try:
        policy_enforcer.enforce(body.agent_did, "tool_call", f"service:{service_name}")
    except PolicyDeniedError as e:
        denied = e
    if _blocked_by_threat_detection(app, body.agent_did, service_name, denied is not None):
        audit_mw.log_response(body.agent_did, "proxy", "failure", request_id, 403)
        raise HTTPException(status_code=403, detail="Blocked by threat detection")
    if denied:
        e = denied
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


def _blocked_by_threat_detection(app, did: str, service_name: str, denied: bool) -> bool:
    responder = app.state.incident_responder
    if responder is None:
        return False
    if responder.monitor.is_quarantined(did):
        return True
    details = {"source": "proxy", "action": "tool_call", "decision": "deny" if denied else "allow"}
    if denied:
        details["refused_by"] = "policy"
    try:
        incident = responder.observe(
            BehaviorEvent(
                identity_did=did,
                entity_type=app.state.resolver.resolve(did).trust_hub.entity_type,
                event_type=BehaviorEventType.API_CALL,
                resource=f"service:{service_name}",
                details=details,
            ),
            can_block=True,
        )
    except AgentQuarantinedError:
        return True
    return incident is not None and incident.action_taken in (
        ResponseAction.BLOCK_REQUEST, ResponseAction.QUARANTINE, ResponseAction.DISABLE_IDENTITY,
    )
