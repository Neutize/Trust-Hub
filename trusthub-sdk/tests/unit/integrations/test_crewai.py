"""Tests for CrewAI integration."""

from trusthub.agent.trust_agent import TrustAgent
from trusthub.integrations.crewai import TrustHubCrewAIHandler


class TestCrewAIHandler:
    def _make(self):
        agent = TrustAgent.create(org="test", entity_type="agent", framework="crewai")
        return agent, TrustHubCrewAIHandler(agent)

    def test_creation(self):
        agent, handler = self._make()
        assert handler.agent_did == agent.did

    def test_crew_start(self):
        agent, handler = self._make()
        handler.on_crew_start("research-crew")
        entries = agent._audit.query(agent_did=agent.did, limit=20)
        assert any("crewai:crew_start" in e.action for e in entries)

    def test_crew_end(self):
        agent, handler = self._make()
        handler.on_crew_end("research-crew")
        entries = agent._audit.query(agent_did=agent.did, limit=20)
        assert any("crewai:crew_end" in e.action for e in entries)

    def test_task_start(self):
        agent, handler = self._make()
        handler.on_task_start("analyze-data", agent_name="researcher")
        entries = agent._audit.query(agent_did=agent.did, limit=20)
        assert any("crewai:task_start" in e.action for e in entries)

    def test_task_end(self):
        agent, handler = self._make()
        handler.on_task_end("analyze-data")
        entries = agent._audit.query(agent_did=agent.did, limit=20)
        assert any("crewai:task_end" in e.action for e in entries)

    def test_tool_use(self):
        agent, handler = self._make()
        handler.on_tool_use("search", "quantum computing")
        entries = agent._audit.query(agent_did=agent.did, limit=20)
        assert any("crewai:tool_use:search" in e.action for e in entries)

    def test_agent_step(self):
        agent, handler = self._make()
        handler.on_agent_step("researcher", thought="I need to search for data")
        entries = agent._audit.query(agent_did=agent.did, limit=20)
        assert any("crewai:agent_step" in e.action for e in entries)

    def test_full_crew_lifecycle(self):
        agent, handler = self._make()
        handler.on_crew_start("qa-crew")
        handler.on_task_start("research", agent_name="researcher")
        handler.on_agent_step("researcher")
        handler.on_tool_use("search", "PQC standards")
        handler.on_task_end("research")
        handler.on_task_start("write-report", agent_name="writer")
        handler.on_task_end("write-report")
        handler.on_crew_end("qa-crew")

        entries = agent._audit.query(agent_did=agent.did, limit=30)
        # identity:create + sign + 8 crewai events
        assert len(entries) >= 9
