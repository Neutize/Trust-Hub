"""Claude Agent SDK integration — tool wrapper for Trust Hub identity and audit.

Wraps Claude Agent SDK tool calls with PQC identity verification,
signed actions, and tamper-evident audit logging.

Usage:
    from trusthub.integrations.claude_sdk import TrustHubToolWrapper

    agent = TrustAgent.create(org="acme", entity_type="agent", framework="claude_sdk")
    wrapper = TrustHubToolWrapper(agent)

    # Wrap a tool function
    @wrapper.wrap_tool("payment_api")
    def process_payment(amount: float, recipient: str) -> dict:
        return {"status": "ok", "amount": amount}

    # Or wrap inline
    result = wrapper.execute_tool("payment_api", process_payment, amount=100)
"""

from __future__ import annotations

import functools
from typing import Any, Callable, TypeVar

from trusthub.agent.trust_agent import TrustAgent

F = TypeVar("F", bound=Callable[..., Any])


class TrustHubToolWrapper:
    """Wraps Claude Agent SDK tool calls with Trust Hub identity and audit.

    Every tool invocation is:
    1. Signed with the agent's PQC private key (non-repudiation)
    2. Logged to the tamper-evident audit chain
    3. Result is recorded for compliance
    """

    def __init__(self, trust_agent: TrustAgent) -> None:
        self.trust_agent = trust_agent

    @property
    def agent_did(self) -> str:
        return self.trust_agent.did

    def wrap_tool(self, tool_name: str) -> Callable[[F], F]:
        """Decorator that wraps a tool function with Trust Hub audit + signing.

        Args:
            tool_name: Name of the tool for audit logging.

        Returns:
            A decorator that wraps the tool function.
        """

        def decorator(func: F) -> F:
            @functools.wraps(func)
            def wrapper(*args: Any, **kwargs: Any) -> Any:
                return self.execute_tool(tool_name, func, *args, **kwargs)

            return wrapper  # type: ignore[return-value]

        return decorator

    def execute_tool(
        self,
        tool_name: str,
        func: Callable[..., Any],
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        """Execute a tool with Trust Hub signing and audit logging.

        Args:
            tool_name: Name of the tool.
            func: The tool function to execute.
            *args: Positional arguments for the tool.
            **kwargs: Keyword arguments for the tool.

        Returns:
            The tool's return value.
        """
        # Sign the tool invocation
        invocation_data = f"{tool_name}:{args}:{kwargs}".encode()
        signed = self.trust_agent.sign_message(invocation_data)

        # Log tool start
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action=f"claude_sdk:tool_start:{tool_name}",
            result="started",
            metadata={
                "tool": tool_name,
                "signature": signed.signer_fingerprint,
            },
        )

        try:
            result = func(*args, **kwargs)

            # Log success
            self.trust_agent._audit.log(
                agent_did=self.agent_did,
                action=f"claude_sdk:tool_end:{tool_name}",
                result="success",
                metadata={"tool": tool_name},
            )

            return result

        except Exception as e:
            # Log failure
            self.trust_agent._audit.log(
                agent_did=self.agent_did,
                action=f"claude_sdk:tool_error:{tool_name}",
                result="failure",
                metadata={"tool": tool_name, "error": str(e)},
            )
            raise


class TrustHubAgentMiddleware:
    """Middleware for Claude Agent SDK that adds Trust Hub identity to all requests.

    Intercepts agent messages and attaches DID-based identity, allowing
    receiving agents or services to verify the sender's identity.
    """

    def __init__(self, trust_agent: TrustAgent) -> None:
        self.trust_agent = trust_agent
        self._tool_wrapper = TrustHubToolWrapper(trust_agent)

    @property
    def agent_did(self) -> str:
        return self.trust_agent.did

    @property
    def did_document(self) -> dict:
        return self.trust_agent.export_did_document()

    def sign_request(self, payload: bytes) -> dict:
        """Sign an outgoing request payload.

        Returns a dict with signature metadata that can be attached
        to the request headers or body.
        """
        signed = self.trust_agent.sign_message(payload)
        return {
            "x-trusthub-did": self.agent_did,
            "x-trusthub-algorithm": signed.algorithm,
            "x-trusthub-signature": signed.signature.hex(),
            "x-trusthub-fingerprint": signed.signer_fingerprint,
        }

    def verify_response(self, payload: bytes, headers: dict, peer_did: str) -> bool:
        """Verify an incoming signed response from another agent.

        Args:
            payload: The response payload bytes.
            headers: Response headers containing Trust Hub signature fields.
            peer_did: The expected signer's DID.

        Returns:
            True if the signature is valid.
        """
        from trusthub.crypto.keys import SignedMessage

        sig_hex = headers.get("x-trusthub-signature", "")
        algorithm = headers.get("x-trusthub-algorithm", "")
        fingerprint = headers.get("x-trusthub-fingerprint", "")

        signed_msg = SignedMessage(
            message=payload,
            signature=bytes.fromhex(sig_hex),
            algorithm=algorithm,
            signer_fingerprint=fingerprint,
        )

        return self.trust_agent.verify_message(signed_msg, peer_did)

    def wrap_tool(self, tool_name: str) -> Callable[[F], F]:
        """Convenience method — delegates to TrustHubToolWrapper."""
        return self._tool_wrapper.wrap_tool(tool_name)
