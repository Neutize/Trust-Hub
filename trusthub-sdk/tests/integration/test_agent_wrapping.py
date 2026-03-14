"""Integration tests for framework integrations (LangChain + Claude SDK)."""

from __future__ import annotations

import pytest

from trusthub.agent.trust_agent import TrustAgent
from trusthub.integrations.claude_sdk import TrustHubAgentMiddleware, TrustHubToolWrapper
from trusthub.integrations.langchain import TrustHubCallbackHandler


class TestLangChainIntegration:
    def _make_agent(self) -> TrustAgent:
        return TrustAgent.create(org="test", entity_type="agent", framework="langchain")

    def test_callback_handler_creation(self):
        agent = self._make_agent()
        handler = TrustHubCallbackHandler(agent)
        assert handler.agent_did == agent.did

    def test_on_chain_start_logs_audit(self):
        agent = self._make_agent()
        handler = TrustHubCallbackHandler(agent)
        handler.on_chain_start({"name": "test_chain"}, {"input": "hello"})

        entries = agent._audit.query(agent_did=agent.did, limit=10)
        actions = [e.action for e in entries]
        assert "langchain:chain_start" in actions

    def test_on_chain_end_logs_audit(self):
        agent = self._make_agent()
        handler = TrustHubCallbackHandler(agent)
        handler.on_chain_end({"output": "result"})

        entries = agent._audit.query(agent_did=agent.did, limit=10)
        actions = [e.action for e in entries]
        assert "langchain:chain_end" in actions

    def test_on_tool_start_signs_input(self):
        agent = self._make_agent()
        handler = TrustHubCallbackHandler(agent)
        handler.on_tool_start({"name": "calculator"}, "2+2")

        entries = agent._audit.query(agent_did=agent.did, limit=10)
        tool_entries = [e for e in entries if "tool_start" in e.action]
        assert len(tool_entries) >= 1

    def test_on_chain_error_logs_failure(self):
        agent = self._make_agent()
        handler = TrustHubCallbackHandler(agent)
        handler.on_chain_error(ValueError("test error"))

        entries = agent._audit.query(agent_did=agent.did, limit=10)
        error_entries = [e for e in entries if e.result == "failure"]
        assert len(error_entries) >= 1

    def test_full_chain_lifecycle(self):
        agent = self._make_agent()
        handler = TrustHubCallbackHandler(agent)

        handler.on_chain_start({"name": "qa_chain"}, {"input": "question"})
        handler.on_llm_start({}, ["prompt"])
        handler.on_llm_end(None)
        handler.on_tool_start({"name": "search"}, "query")
        handler.on_tool_end("result")
        handler.on_chain_end({"output": "answer"})

        entries = agent._audit.query(agent_did=agent.did, limit=50)
        # identity:create + 6 lifecycle events + sign events from tool_start
        assert len(entries) >= 7


class TestClaudeSDKIntegration:
    def _make_agent(self) -> TrustAgent:
        return TrustAgent.create(org="test", entity_type="agent", framework="claude_sdk")

    def test_tool_wrapper_creation(self):
        agent = self._make_agent()
        wrapper = TrustHubToolWrapper(agent)
        assert wrapper.agent_did == agent.did

    def test_execute_tool_success(self):
        agent = self._make_agent()
        wrapper = TrustHubToolWrapper(agent)

        def my_tool(x: int) -> int:
            return x * 2

        result = wrapper.execute_tool("multiply", my_tool, 5)
        assert result == 10

        entries = agent._audit.query(agent_did=agent.did, limit=20)
        actions = [e.action for e in entries]
        assert "claude_sdk:tool_start:multiply" in actions
        assert "claude_sdk:tool_end:multiply" in actions

    def test_execute_tool_failure_logged(self):
        agent = self._make_agent()
        wrapper = TrustHubToolWrapper(agent)

        def failing_tool() -> None:
            raise RuntimeError("tool broke")

        with pytest.raises(RuntimeError, match="tool broke"):
            wrapper.execute_tool("bad_tool", failing_tool)

        entries = agent._audit.query(agent_did=agent.did, limit=20)
        actions = [e.action for e in entries]
        assert "claude_sdk:tool_error:bad_tool" in actions

    def test_wrap_tool_decorator(self):
        agent = self._make_agent()
        wrapper = TrustHubToolWrapper(agent)

        @wrapper.wrap_tool("adder")
        def add(a: int, b: int) -> int:
            return a + b

        assert add(3, 4) == 7

        entries = agent._audit.query(agent_did=agent.did, limit=20)
        actions = [e.action for e in entries]
        assert "claude_sdk:tool_end:adder" in actions

    def test_middleware_sign_request(self):
        agent = self._make_agent()
        middleware = TrustHubAgentMiddleware(agent)

        headers = middleware.sign_request(b"test payload")
        assert headers["x-trusthub-did"] == agent.did
        assert "x-trusthub-signature" in headers
        assert "x-trusthub-algorithm" in headers
        assert "x-trusthub-fingerprint" in headers

    def test_middleware_did_document(self):
        agent = self._make_agent()
        middleware = TrustHubAgentMiddleware(agent)

        doc = middleware.did_document
        assert doc["id"] == agent.did

    def test_middleware_wrap_tool(self):
        agent = self._make_agent()
        middleware = TrustHubAgentMiddleware(agent)

        @middleware.wrap_tool("greet")
        def greet(name: str) -> str:
            return f"hello {name}"

        assert greet("bob") == "hello bob"
