"""AutoGen integration — callback handler for Trust Hub identity and audit.

Wraps AutoGen agents with PQC identity verification and tamper-evident
audit logging. Uses duck-typing to avoid hard dependency on pyautogen.

Usage:
    from trusthub.integrations.autogen import TrustHubAutoGenHandler

    agent = TrustAgent.create(org="acme", entity_type="agent", framework="autogen")
    handler = TrustHubAutoGenHandler(agent)

    # Use handler callbacks in your AutoGen ConversableAgent
"""

from __future__ import annotations

from typing import Any

from trusthub.agent.trust_agent import TrustAgent


class TrustHubAutoGenHandler:
    """AutoGen callback handler that logs agent actions to Trust Hub audit.

    Implements callbacks that mirror AutoGen's ConversableAgent event model
    without importing pyautogen directly.
    """

    def __init__(self, trust_agent: TrustAgent) -> None:
        self.trust_agent = trust_agent

    @property
    def agent_did(self) -> str:
        return self.trust_agent.did

    def on_message_send(
        self,
        sender: str,
        recipient: str,
        message: str | dict,
        **kwargs: Any,
    ) -> None:
        """Log outgoing message and sign content."""
        content = str(message) if isinstance(message, dict) else message
        signed = self.trust_agent.sign_message(content.encode())
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            peer_did=recipient,
            action="autogen:message_send",
            result="success",
            metadata={
                "sender": sender,
                "recipient": recipient,
                "signature": signed.signer_fingerprint,
            },
        )

    def on_message_receive(
        self,
        sender: str,
        recipient: str,
        message: str | dict,
        **kwargs: Any,
    ) -> None:
        """Log incoming message."""
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            peer_did=sender,
            action="autogen:message_receive",
            result="success",
            metadata={"sender": sender, "recipient": recipient},
        )

    def on_tool_call(
        self,
        tool_name: str,
        tool_input: str | dict,
        **kwargs: Any,
    ) -> None:
        """Log tool invocation with signed input."""
        input_str = str(tool_input)
        signed = self.trust_agent.sign_message(input_str.encode())
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action=f"autogen:tool_call:{tool_name}",
            result="started",
            metadata={
                "tool": tool_name,
                "signature": signed.signer_fingerprint,
            },
        )

    def on_tool_result(
        self,
        tool_name: str,
        result: str | dict,
        success: bool = True,
        **kwargs: Any,
    ) -> None:
        """Log tool result."""
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action=f"autogen:tool_result:{tool_name}",
            result="success" if success else "failure",
            metadata={"tool": tool_name},
        )

    def on_group_chat_message(
        self,
        sender: str,
        group_name: str,
        message: str | dict,
        **kwargs: Any,
    ) -> None:
        """Log group chat message."""
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action="autogen:group_chat",
            result="success",
            metadata={"sender": sender, "group": group_name},
        )
