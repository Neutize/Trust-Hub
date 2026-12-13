"""CrewAI integration — callback handler for Trust Hub identity and audit.

Wraps CrewAI agents and crews with PQC identity verification and
tamper-evident audit logging. Uses duck-typing to avoid hard dependency on crewai.

Usage:
    from trusthub.integrations.crewai import TrustHubCrewAIHandler

    agent = TrustAgent.create(org="acme", entity_type="agent", framework="crewai")
    handler = TrustHubCrewAIHandler(agent)
"""

from __future__ import annotations

from typing import Any

from trusthub.agent.trust_agent import TrustAgent


class TrustHubCrewAIHandler:
    """CrewAI callback handler that logs crew and agent actions to Trust Hub audit.

    Implements callbacks that mirror CrewAI's event model without importing
    crewai directly.
    """

    def __init__(self, trust_agent: TrustAgent) -> None:
        self.trust_agent = trust_agent

    @property
    def agent_did(self) -> str:
        return self.trust_agent.did

    def on_crew_start(self, crew_name: str, **kwargs: Any) -> None:
        """Log crew execution start."""
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action=f"crewai:crew_start:{crew_name}",
            result="started",
            metadata={"crew": crew_name},
        )

    def on_crew_end(self, crew_name: str, success: bool = True, **kwargs: Any) -> None:
        """Log crew execution end."""
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action=f"crewai:crew_end:{crew_name}",
            result="success" if success else "failure",
            metadata={"crew": crew_name},
        )

    def on_task_start(
        self,
        task_name: str,
        agent_name: str = "",
        **kwargs: Any,
    ) -> None:
        """Log task start."""
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action=f"crewai:task_start:{task_name}",
            result="started",
            metadata={"task": task_name, "agent": agent_name},
        )

    def on_task_end(
        self,
        task_name: str,
        success: bool = True,
        **kwargs: Any,
    ) -> None:
        """Log task completion."""
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action=f"crewai:task_end:{task_name}",
            result="success" if success else "failure",
            metadata={"task": task_name},
        )

    def on_tool_use(
        self,
        tool_name: str,
        tool_input: str | dict,
        **kwargs: Any,
    ) -> None:
        """Log tool usage with signed input."""
        input_str = str(tool_input)
        signed = self.trust_agent.sign_message(input_str.encode())
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action=f"crewai:tool_use:{tool_name}",
            result="started",
            metadata={
                "tool": tool_name,
                "signature": signed.signer_fingerprint,
            },
        )

    def on_agent_step(
        self,
        agent_name: str,
        thought: str = "",
        **kwargs: Any,
    ) -> None:
        """Log an agent reasoning step."""
        self.trust_agent._audit.log(
            agent_did=self.agent_did,
            action=f"crewai:agent_step:{agent_name}",
            result="success",
            metadata={"agent": agent_name},
        )
