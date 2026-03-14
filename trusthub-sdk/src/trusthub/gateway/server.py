"""Gateway server — FastAPI app factory and lifecycle management."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from trusthub._version import __version__
from trusthub.agent.trust_agent import TrustAgent
from trusthub.audit.logger import AuditLogger
from trusthub.constants import PolicyEffect
from trusthub.gateway.config import GatewayConfig
from trusthub.gateway.middleware import (
    AuditMiddleware,
    IdentityVerifier,
    PolicyEnforcer,
    RateLimiter,
)
from trusthub.gateway.proxy import ProxyClient
from trusthub.gateway.routes import admin, handshake, health, proxy
from trusthub.gateway.routes.console import (
    audit as console_audit,
    identity as console_identity,
    ledger as console_ledger,
    organization as console_org,
    policy as console_policy,
)
from trusthub.gateway.session_manager import SessionManager
from trusthub.identity.resolver import DIDResolver
from trusthub.identity.registry import DIDRegistry
from trusthub.ledger.store import LedgerStore
from trusthub.policy.engine import PolicyEngine
from trusthub.policy.loader import load_policy_file
from trusthub.policy.models import PolicyRule, PolicySet
from trusthub.policy.store import PolicyStore


def create_gateway(
    config: GatewayConfig | None = None,
    resolver: DIDResolver | None = None,
    policy_set: PolicySet | None = None,
) -> FastAPI:
    """Create a Trust Hub Gateway FastAPI application.

    Args:
        config: Gateway configuration. Uses defaults if None.
        resolver: Shared DID resolver. Creates new one if None.
        policy_set: Policy set to use. Loads from config.policy_path if None.

    Returns:
        A configured FastAPI application ready to run.
    """
    config = config or GatewayConfig()
    resolver = resolver or DIDResolver()

    # Load policy
    if policy_set is None and config.policy_path:
        policy_set = load_policy_file(config.policy_path)
    if policy_set is None:
        # Default: allow everything (dev mode)
        policy_set = PolicySet(
            default_effect=PolicyEffect.ALLOW,
            rules=[PolicyRule(name="default-allow", subject="*", effect=PolicyEffect.ALLOW)],
        )

    # Create gateway's own identity
    gateway_agent = TrustAgent.create(
        org=config.gateway_org,
        entity_type="organization",
        security_level=config.security_level,
        resolver=resolver,
        audit_path=config.audit_path,
    )

    # Initialize subsystems
    audit_logger = AuditLogger(path=config.audit_path)
    policy_engine = PolicyEngine(policy_set, resolver=resolver)
    session_manager = SessionManager(ttl_seconds=config.session_ttl_seconds)
    proxy_client = ProxyClient(config.upstream_services)

    identity_verifier = IdentityVerifier(resolver)
    policy_enforcer = PolicyEnforcer(policy_engine, audit=audit_logger)
    rate_limiter = RateLimiter(config.rate_limit_rpm)
    audit_middleware = AuditMiddleware(audit_logger)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        # Shutdown
        session_manager.cleanup_expired()

    app = FastAPI(
        title="Trust Hub Gateway",
        version=__version__,
        description="Post-quantum trust gateway for AI agent interactions",
        lifespan=lifespan,
    )

    # Set state immediately so it's available even without lifespan (e.g., tests)
    app.state.config = config
    app.state.gateway_agent = gateway_agent
    app.state.resolver = resolver
    app.state.audit_logger = audit_logger
    app.state.policy_engine = policy_engine
    app.state.session_manager = session_manager
    app.state.proxy_client = proxy_client
    app.state.identity_verifier = identity_verifier
    app.state.policy_enforcer = policy_enforcer
    app.state.rate_limiter = rate_limiter
    app.state.audit_middleware = audit_middleware

    # Console subsystems
    app.state.did_registry = DIDRegistry(path=config.registry_path)
    app.state.ledger_store = LedgerStore(path=config.ledger_path)
    app.state.policy_store = PolicyStore(path=config.policy_db_path)

    # Register routes
    app.include_router(health.router)
    app.include_router(handshake.router)
    app.include_router(proxy.router)
    app.include_router(admin.router)

    # Console routes
    app.include_router(console_identity.router)
    app.include_router(console_policy.router)
    app.include_router(console_audit.router)
    app.include_router(console_ledger.router)
    app.include_router(console_org.router)

    return app


def run_gateway(config: GatewayConfig | None = None) -> None:
    """Run the gateway server with uvicorn."""
    import uvicorn

    config = config or GatewayConfig()
    app = create_gateway(config)
    uvicorn.run(app, host=config.host, port=config.port)


def run_gateway_cli() -> None:
    """CLI entry point for trusthub-gateway command."""
    run_gateway()
