"""Proxy client — forwards verified requests to upstream services."""

from __future__ import annotations

from trusthub.exceptions import UpstreamServiceError
from trusthub.gateway.config import ServiceRegistration


class ProxyResult:
    """Result of a proxied request."""

    def __init__(
        self,
        status_code: int,
        body: bytes,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.status_code = status_code
        self.body = body
        self.headers = headers or {}


class ProxyClient:
    """Async HTTP client for forwarding requests to upstream services.

    Uses httpx for connection pooling and async support.
    """

    def __init__(self, services: dict[str, ServiceRegistration] | None = None) -> None:
        self._services = services or {}
        self._client = None

    def register_service(self, service: ServiceRegistration) -> None:
        """Register an upstream service."""
        self._services[service.name] = service

    def get_service(self, name: str) -> ServiceRegistration | None:
        """Look up a registered service."""
        return self._services.get(name)

    def list_services(self) -> list[str]:
        """List registered service names."""
        return list(self._services.keys())

    async def forward(
        self,
        service_name: str,
        path: str = "",
        method: str = "POST",
        headers: dict[str, str] | None = None,
        body: bytes | None = None,
        timeout: float = 30.0,
    ) -> ProxyResult:
        """Forward a request to the named upstream service.

        Args:
            service_name: Name of the registered upstream service.
            path: Additional path to append to service URL.
            method: HTTP method.
            headers: Request headers.
            body: Request body.
            timeout: Request timeout in seconds.

        Returns:
            ProxyResult with status code, body, and headers.

        Raises:
            UpstreamServiceError: If the service is unknown or unreachable.
        """
        service = self._services.get(service_name)
        if service is None:
            raise UpstreamServiceError(f"Unknown service: {service_name}")

        url = service.url.rstrip("/")
        if path:
            url = f"{url}/{path.lstrip('/')}"

        try:
            import httpx

            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    content=body,
                )
                return ProxyResult(
                    status_code=response.status_code,
                    body=response.content,
                    headers=dict(response.headers),
                )
        except ImportError:
            raise UpstreamServiceError(
                "httpx is required for proxy forwarding. "
                "Install with: pip install trusthub-sdk[gateway]"
            )
        except Exception as e:
            raise UpstreamServiceError(f"Upstream request failed: {e}") from e
