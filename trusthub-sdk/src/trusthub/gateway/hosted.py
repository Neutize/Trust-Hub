"""Hosted gateway — API key sign-in and one isolated gateway per organization.

``create_gateway`` builds a gateway for a single trusted operator: its console routes
have no sign-in, which is fine on a developer's own machine. This module wraps it for
the public, multi-customer service:

* every request needs an API key, except health checks and the public price list;
* the key decides the organization, never the request body, query or headers;
* each organization gets its own gateway with its own database files, so no console
  route can reach another organization's data;
* plan limits (requests, DIDs, skills, paid modules) are enforced per key;
* changes to subscriptions need the service token shared with the console server.

If the service token is not configured, the service-only routes stay closed.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

from fastapi import FastAPI
from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from trusthub._version import __version__
from trusthub.billing.keys import APIKeyManager
from trusthub.billing.models import TIER_LIMITS, BillingTier, TierLimits
from trusthub.billing.usage import UsageMeter
from trusthub.gateway.config import GatewayConfig
from trusthub.gateway.routes import health
from trusthub.gateway.routes.console import billing as console_billing
from trusthub.gateway.server import create_gateway
from trusthub.identity.registry import DIDRegistry
from trusthub.identity.resolver import DIDResolver

BILLING_PREFIX = "/console/billing"

# Reachable without a key. Everything else is refused.
PUBLIC_ROUTES = frozenset({
    ("GET", "/health"),
    ("GET", "/ready"),
    ("GET", f"{BILLING_PREFIX}/pricing"),
})

# Console modules that a plan has to include: path pattern, limits field, name.
PAID_MODULES: tuple[tuple[re.Pattern[str], str, str], ...] = (
    (re.compile(r"^/console/adr(/|$)"), "adr_enabled", "ADR"),
    (re.compile(r"^/console/aarts(/|$)"), "aarts_enabled", "AARTS"),
    (re.compile(r"^/console/beacon(/|$)"), "beacon_enabled", "Beacon"),
    (re.compile(r"^/console/org/[^/]+/federation$"), "federation_enabled", "Federation"),
    (re.compile(r"^/console/audit/export$"), "audit_export_enabled", "Audit export"),
)


@dataclass(frozen=True)
class Principal:
    """Who is calling. ``is_service`` is the console server, not a customer."""

    org_id: str = ""
    key_id: str = ""
    tier: BillingTier = BillingTier.FREE
    is_service: bool = False


class OrganizationGateways:
    """Creates and keeps one gateway application per organization."""

    def __init__(
        self,
        data_dir: Path,
        key_manager: APIKeyManager,
        usage_meter: UsageMeter,
        max_loaded: int,
    ) -> None:
        self._data_dir = data_dir
        self._key_manager = key_manager
        self._usage_meter = usage_meter
        self._max_loaded = max_loaded
        self._apps: dict[str, FastAPI] = {}

    def get(self, org_id: str) -> FastAPI | None:
        """Return the org's gateway, or None if this server is at capacity."""
        app = self._apps.get(org_id)
        if app is not None:
            return app
        if len(self._apps) >= self._max_loaded:
            return None

        # Hashed, so no org id can ever point outside the data directory.
        folder = self._data_dir / "orgs" / hashlib.sha256(org_id.encode()).hexdigest()[:32]
        folder.mkdir(parents=True, exist_ok=True)
        config = GatewayConfig(
            audit_path=folder / "audit.db",
            registry_path=folder / "registry.db",
            ledger_path=folder / "ledger.db",
            policy_db_path=folder / "policy.db",
            adr_path=folder / "adr.db",
            skill_registry_path=folder / "skillid.db",
            beacon_path=folder / "beacon.db",
        )
        # DIDs live in the registry file; the resolver is in memory, so refill it.
        resolver = DIDResolver()
        registry = DIDRegistry(path=config.registry_path)
        for did in registry.list_dids():
            resolver.register(registry.get(did))

        app = create_gateway(config, resolver=resolver)
        app.state.key_manager = self._key_manager
        app.state.usage_meter = self._usage_meter
        self._apps[org_id] = app
        return app


class HostedGateway:
    """ASGI entry point: signs the caller in, then routes to their own gateway."""

    def __init__(
        self,
        billing_app: FastAPI,
        organizations: OrganizationGateways,
        key_manager: APIKeyManager,
        usage_meter: UsageMeter,
        service_token: str,
    ) -> None:
        self._billing_app = billing_app
        self._organizations = organizations
        self._key_manager = key_manager
        self._usage_meter = usage_meter
        self._service_token = service_token

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "lifespan":
            await self._billing_app(scope, receive, send)
            return
        if scope["type"] != "http":
            # No websocket routes exist; refuse rather than skip the checks below.
            await send({"type": "websocket.close", "code": 1008})
            return

        method, path = scope["method"], scope["path"]
        if (method, path) in PUBLIC_ROUTES:
            await self._billing_app(scope, receive, send)
            return

        principal = self._authenticate(Headers(scope=scope))
        if principal is None:
            response = JSONResponse(
                {"detail": "Sign in with a valid API key."},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )
            await response(scope, receive, send)
            return

        scope.setdefault("state", {})["principal"] = principal

        if path == BILLING_PREFIX or path.startswith(f"{BILLING_PREFIX}/"):
            # Billing stays reachable over the daily limit so a customer can upgrade.
            await self._billing_app(scope, receive, send)
            return
        if principal.is_service:
            await _refuse(403, "The service token is only for billing.")(scope, receive, send)
            return

        app = self._organizations.get(principal.org_id)
        if app is None:
            await _refuse(503, "The service is at capacity. Try again later.")(scope, receive, send)
            return

        limits = TIER_LIMITS[principal.tier]
        refusal = self._check_plan(principal, limits, app, method, path)
        if refusal is not None:
            await refusal(scope, receive, send)
            return

        # Some routes read the org from this header; the key is what decides it.
        MutableHeaders(scope=scope)["x-org-id"] = principal.org_id
        self._usage_meter.record_request(principal.key_id, principal.org_id)

        async def send_and_meter(message: Message) -> None:
            if message["type"] == "http.response.start" and message["status"] < 300:
                if (method, path) == ("POST", "/console/identity/dids"):
                    self._usage_meter.record_did_creation(principal.key_id, principal.org_id)
                elif (method, path) == ("POST", "/console/skillid/skills"):
                    self._usage_meter.record_skill_registration(principal.key_id, principal.org_id)
            await send(message)

        await app(scope, receive, send_and_meter)

    def _authenticate(self, headers: Headers) -> Principal | None:
        scheme, _, bearer = headers.get("authorization", "").partition(" ")
        token = bearer.strip() if scheme.lower() == "bearer" else headers.get("x-api-key", "")
        if not token:
            return None
        if self._service_token and hmac.compare_digest(
            token.encode(), self._service_token.encode()
        ):
            return Principal(is_service=True)
        key = self._key_manager.validate_key(token)
        if key is None:
            return None
        return Principal(org_id=key.org_id, key_id=key.key_id, tier=key.tier)

    def _check_plan(
        self, principal: Principal, limits: TierLimits, app: FastAPI, method: str, path: str
    ) -> ASGIApp | None:
        if not self._usage_meter.check_rate_limit(principal.key_id, principal.tier):
            return _refuse(
                429, f"Limit reached: {limits.requests_per_minute} requests per minute."
            )
        if not self._usage_meter.check_daily_limit(principal.key_id, principal.tier):
            return _refuse(429, f"Limit reached: {limits.requests_per_day} requests per day.")
        for pattern, field, name in PAID_MODULES:
            if pattern.match(path) and not getattr(limits, field):
                return _refuse(402, f"{name} is part of the Pro plan.")
        route = (method, path)
        if (
            route == ("POST", "/console/identity/dids")
            and app.state.did_registry.count() >= limits.max_dids
        ):
            return _refuse(402, f"Your plan includes {limits.max_dids} DIDs.")
        if (
            route == ("POST", "/console/skillid/skills")
            and len(app.state.skill_registry.list_all()) >= limits.max_skills
        ):
            return _refuse(402, f"Your plan includes {limits.max_skills} skills.")
        return None


def _refuse(status: int, detail: str) -> ASGIApp:
    return JSONResponse({"detail": detail}, status_code=status)


def create_hosted_gateway(
    service_token: str = "",
    data_dir: Path | None = None,
    max_loaded_orgs: int = 500,
) -> HostedGateway:
    """Create the multi-customer gateway.

    Args:
        service_token: Secret shared with the console server. Empty keeps the
            service-only routes (sign-up, subscription changes, stats) closed.
        data_dir: Folder on storage that survives restarts. Without it, data goes to a
            temporary folder and the session endpoint reports
            ``persistent_storage: false`` so the console does not sell plans.
        max_loaded_orgs: How many organizations one server keeps in memory.
    """
    persistent = data_dir is not None
    root = data_dir if data_dir is not None else Path(tempfile.mkdtemp(prefix="trusthub-"))
    root.mkdir(parents=True, exist_ok=True)

    key_manager = APIKeyManager(path=root / "billing.db")
    usage_meter = UsageMeter(path=root / "usage.db")

    billing_app = FastAPI(
        title="Trust Hub Gateway", version=__version__, docs_url=None, redoc_url=None,
        openapi_url=None,
    )
    billing_app.state.key_manager = key_manager
    billing_app.state.usage_meter = usage_meter
    billing_app.state.persistent_storage = persistent
    billing_app.include_router(health.router)
    billing_app.include_router(console_billing.router)

    organizations = OrganizationGateways(root, key_manager, usage_meter, max_loaded_orgs)
    return HostedGateway(billing_app, organizations, key_manager, usage_meter, service_token)
