"""Tests for AutoGen integration."""

from trusthub.agent.trust_agent import TrustAgent
from trusthub.integrations.autogen import TrustHubAutoGenHandler


class TestAutoGenHandler:
    def _make(self):
        agent = TrustAgent.create(org="test", entity_type="agent", framework="autogen")
        return agent, TrustHubAutoGenHandler(agent)

    def test_creation(self):
        agent, handler = self._make()
        assert handler.agent_did == agent.did

    def test_message_send(self):
        agent, handler = self._make()
        handler.on_message_send("alice", "bob", "hello")
        entries = agent._audit.query(agent_did=agent.did, limit=20)
        assert any("autogen:message_send" in e.action for e in entries)

    def test_message_receive(self):
        agent, handler = self._make()
        handler.on_message_receive("bob", "alice", "hi")
        entries = agent._audit.query(agent_did=agent.did, limit=20)
        assert any("autogen:message_receive" in e.action for e in entries)

    def test_tool_call(self):
        agent, handler = self._make()
        handler.on_tool_call("calculator", "2+2")
        entries = agent._audit.query(agent_did=agent.did, limit=20)
        assert any("autogen:tool_call:calculator" in e.action for e in entries)

    def test_tool_result(self):
        agent, handler = self._make()
        handler.on_tool_result("calculator", "4", success=True)
        entries = agent._audit.query(agent_did=agent.did, limit=20)
        assert any("autogen:tool_result:calculator" in e.action for e in entries)

    def test_group_chat(self):
        agent, handler = self._make()
        handler.on_group_chat_message("alice", "dev-team", "status update")
        entries = agent._audit.query(agent_did=agent.did, limit=20)
        assert any("autogen:group_chat" in e.action for e in entries)

    def test_full_conversation_lifecycle(self):
        agent, handler = self._make()
        handler.on_message_send("alice", "bob", "Can you calculate 2+2?")
        handler.on_message_receive("bob", "alice", "Sure, let me use the calculator")
        handler.on_tool_call("calculator", "2+2")
        handler.on_tool_result("calculator", "4")
        handler.on_message_send("bob", "alice", "The answer is 4")

        entries = agent._audit.query(agent_did=agent.did, limit=30)
        # identity:create + sign events + 5 autogen events
        assert len(entries) >= 6
