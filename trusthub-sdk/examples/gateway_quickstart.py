#!/usr/bin/env python3
"""Trust Hub Gateway -- Quickstart Example.

Demonstrates:
1. Creating a gateway with policy enforcement
2. Agents making signed requests through the gateway
3. Policy-based access control (allow/deny)
4. Audit trail inspection
"""

from trusthub import TrustAgent
from trusthub.constants import PolicyEffect
from trusthub.gateway.config import GatewayConfig
from trusthub.gateway.middleware import (
    AuditMiddleware,
    IdentityVerifier,
    PolicyEnforcer,
    RateLimiter,
)
from trusthub.identity.resolver import DIDResolver
from trusthub.audit.logger import AuditLogger
from trusthub.policy.engine import PolicyEngine
from trusthub.policy.models import PolicyRule, PolicySet, Role, RoleBinding


def main():
    # --- 1. Set up shared infrastructure ---
    resolver = DIDResolver()
    audit = AuditLogger()

    # --- 2. Create agents ---
    print("Creating agents...")
    admin = TrustAgent.create(
        org="acme", entity_type="human",
        capabilities=["admin:*"], resolver=resolver,
    )
    worker = TrustAgent.create(
        org="acme", entity_type="agent",
        capabilities=["tool:search", "tool:calculator"], resolver=resolver,
    )
    external = TrustAgent.create(
        org="external", entity_type="agent",
        capabilities=["tool:search"], resolver=resolver,
    )
    print(f"  Admin:    {admin.did[:50]}...")
    print(f"  Worker:   {worker.did[:50]}...")
    print(f"  External: {external.did[:50]}...")
    print()

    # --- 3. Define policy ---
    policy = PolicySet(
        default_effect=PolicyEffect.DENY,
        roles={
            "admin": Role(name="admin", capabilities=["*"]),
            "operator": Role(name="operator", capabilities=["tool:*"]),
        },
        bindings=[
            RoleBinding(role="admin", subjects=["did:trusthub:acme:*"]),
            RoleBinding(role="operator", subjects=["entity:agent"]),
        ],
        rules=[
            PolicyRule(name="admin-all", subject="role:admin", effect=PolicyEffect.ALLOW, priority=200),
            PolicyRule(name="ops-tools", subject="role:operator", resource="service:*", effect=PolicyEffect.ALLOW, priority=100),
            PolicyRule(name="deny-external", subject="did:trusthub:external:*", effect=PolicyEffect.DENY, priority=300),
        ],
    )

    # --- 4. Create middleware components ---
    engine = PolicyEngine(policy, resolver=resolver)
    verifier = IdentityVerifier(resolver)
    enforcer = PolicyEnforcer(engine, audit=audit)
    rate_limiter = RateLimiter(requests_per_minute=60)
    audit_mw = AuditMiddleware(audit)

    # --- 5. Simulate gateway request pipeline ---
    print("Simulating gateway request pipeline...")
    print()

    agents_to_test = [
        ("Admin", admin, "admin_panel"),
        ("Worker", worker, "search"),
        ("External", external, "search"),
    ]

    for label, agent, service in agents_to_test:
        print(f"  {label} -> service:{service}")

        # Sign the request
        payload = f"request to {service}".encode()
        signed = agent.sign_message(payload)

        # Step 1: Rate limit
        try:
            rate_limiter.check(agent.did)
            print(f"    Rate limit: OK")
        except Exception as e:
            print(f"    Rate limit: BLOCKED - {e}")
            continue

        # Step 2: Verify identity
        try:
            verifier.verify(agent.did, signed.signature.hex(), signed.algorithm, payload)
            print(f"    Identity:   VERIFIED")
        except Exception as e:
            print(f"    Identity:   FAILED - {e}")
            continue

        # Step 3: Enforce policy
        try:
            result = enforcer.enforce(agent.did, "tool_call", f"service:{service}")
            print(f"    Policy:     ALLOWED ({result.value})")
        except Exception as e:
            print(f"    Policy:     DENIED")
            continue

        # Step 4: Audit log
        req_id = audit_mw.log_request(agent.did, "tool_call", f"service:{service}")
        audit_mw.log_response(agent.did, "tool_call", "success", req_id, 200, 42.0)
        print(f"    Audit:      LOGGED (request_id={req_id[:8]}...)")
        print()

    # --- 6. Show audit trail ---
    print("Gateway audit trail:")
    entries = audit.query(limit=20)
    for entry in entries:
        print(f"  [{entry.timestamp.strftime('%H:%M:%S')}] {entry.action} -> {entry.result}")

    print(f"\nTotal audit entries: {audit.count()}")


if __name__ == "__main__":
    main()
