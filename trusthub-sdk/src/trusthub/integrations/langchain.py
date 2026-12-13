"""LangChain integration — callback handler for Trust Hub identity and audit.

Wraps any LangChain agent/chain with PQC identity verification and
tamper-evident audit logging via TrustAgent.

Usage:
    from trusthub.integrations.langchain import TrustHubCallbackHandler

    agent = TrustAgent.create(org="acme", entity_type="agent", framework="langchain")
    handler = TrustHubCallbackHandler(agent)

    # Attach to any LangChain chain or agent
    chain.invoke({"input": "hello"}, config={"callbacks": [handler]})
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from trusthub.agent.trust_agent import TrustAgent


class TrustHubCallbackHandler:
    """LangChain callback handler that logs agent actions to Trust Hub audit.

    Implements the LangChain BaseCallbackHandler interface without importing
    LangChain directly, so it works as a duck-typed handler. This avoids
    requiring langchain as a hard dependency.
    """

    def __init__(self, trust_agent: TrustAgent) -> None:
        self.trust_agent = trust_agent
        self.raise_error = False
        self.ignore_llm = False

    @property
    def agent_did(self) -> str:
        return self.trust_agent.did

    def on_chain_start(
        self,
        serialized: dict[str, Any],
        inputs: dict[str, Any],
        *,
        run_id: UUID | None = None,
        **kwargs: Any,
    ) -> None:
        """Log chain invocation to audit trail."""
        chain_name = serialized.get("name", serialized.get("id", ["unknown"])[-1])
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action="langchain:chain_start",
            result="started",
            metadata={"chain": chain_name, "run_id": str(run_id) if run_id else None},
        )

    def on_chain_end(
        self,
        outputs: dict[str, Any],
        *,
        run_id: UUID | None = None,
        **kwargs: Any,
    ) -> None:
        """Log chain completion."""
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action="langchain:chain_end",
            result="success",
            metadata={"run_id": str(run_id) if run_id else None},
        )

    def on_chain_error(
        self,
        error: BaseException,
        *,
        run_id: UUID | None = None,
        **kwargs: Any,
    ) -> None:
        """Log chain failure."""
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action="langchain:chain_error",
            result="failure",
            metadata={"error": str(error), "run_id": str(run_id) if run_id else None},
        )

    def on_tool_start(
        self,
        serialized: dict[str, Any],
        input_str: str,
        *,
        run_id: UUID | None = None,
        **kwargs: Any,
    ) -> None:
        """Log tool invocation — critical for AI governance audit."""
        tool_name = serialized.get("name", "unknown")
        signed = self.trust_agent.sign_message(input_str.encode())
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action=f"langchain:tool_start:{tool_name}",
            result="started",
            metadata={
                "tool": tool_name,
                "input_signature": signed.signer_fingerprint,
                "run_id": str(run_id) if run_id else None,
            },
        )

    def on_tool_end(
        self,
        output: str,
        *,
        run_id: UUID | None = None,
        **kwargs: Any,
    ) -> None:
        """Log tool completion."""
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action="langchain:tool_end",
            result="success",
            metadata={"run_id": str(run_id) if run_id else None},
        )

    def on_tool_error(
        self,
        error: BaseException,
        *,
        run_id: UUID | None = None,
        **kwargs: Any,
    ) -> None:
        """Log tool failure."""
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action="langchain:tool_error",
            result="failure",
            metadata={"error": str(error), "run_id": str(run_id) if run_id else None},
        )

    def on_llm_start(
        self,
        serialized: dict[str, Any],
        prompts: list[str],
        *,
        run_id: UUID | None = None,
        **kwargs: Any,
    ) -> None:
        """Log LLM invocation."""
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action="langchain:llm_start",
            result="started",
            metadata={"run_id": str(run_id) if run_id else None},
        )

    def on_llm_end(
        self,
        response: Any,
        *,
        run_id: UUID | None = None,
        **kwargs: Any,
    ) -> None:
        """Log LLM response."""
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action="langchain:llm_end",
            result="success",
            metadata={"run_id": str(run_id) if run_id else None},
        )

    def on_agent_action(
        self,
        action: Any,
        *,
        run_id: UUID | None = None,
        **kwargs: Any,
    ) -> None:
        """Log agent action decision — signs the action for non-repudiation."""
        tool = getattr(action, "tool", str(action))
        tool_input = getattr(action, "tool_input", "")
        signed = self.trust_agent.sign_message(str(tool_input).encode())
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action=f"langchain:agent_action:{tool}",
            result="decided",
            metadata={
                "tool": tool,
                "signature": signed.signer_fingerprint,
                "run_id": str(run_id) if run_id else None,
            },
        )

    def on_agent_finish(
        self,
        finish: Any,
        *,
        run_id: UUID | None = None,
        **kwargs: Any,
    ) -> None:
        """Log agent completion."""
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action="langchain:agent_finish",
            result="success",
            metadata={"run_id": str(run_id) if run_id else None},
        )
