#!/usr/bin/env python3
"""Trust Hub SDK — LangChain Integration Example.

Shows how to wrap a LangChain agent with Trust Hub identity and audit.
This example uses the callback handler without requiring LangChain installed.

In a real project with LangChain:
    chain.invoke({"input": "query"}, config={"callbacks": [handler]})
"""

from trusthub import TrustAgent
from trusthub.integrations.langchain import TrustHubCallbackHandler


def main():
    # --- 1. Create a TrustAgent for the LangChain agent ---
    print("Creating TrustAgent with LangChain framework tag...")
    agent = TrustAgent.create(
        org="acme",
        entity_type="agent",
        framework="langchain",
        capabilities=["tool:search", "tool:calculator"],
    )
    print(f"  DID: {agent.did}")
    print()

    # --- 2. Create callback handler ---
    handler = TrustHubCallbackHandler(agent)

    # --- 3. Simulate a LangChain agent run ---
    # In production, these would be called automatically by LangChain
    print("Simulating LangChain agent execution...")

    # Chain starts
    handler.on_chain_start(
        {"name": "RetrievalQA"},
        {"input": "What is the quarterly revenue?"},
    )
    print("  [chain] RetrievalQA started")

    # LLM call
    handler.on_llm_start({}, ["What is the quarterly revenue?"])
    handler.on_llm_end(None)
    print("  [llm] Query processed")

    # Agent decides to use search tool
    handler.on_tool_start({"name": "search"}, "quarterly revenue report 2025")
    handler.on_tool_end("Revenue: $2.4M in Q1 2025")
    print("  [tool] search -> Revenue: $2.4M in Q1 2025")

    # Agent decides to use calculator
    handler.on_tool_start({"name": "calculator"}, "2400000 * 4")
    handler.on_tool_end("9600000")
    print("  [tool] calculator -> 9600000")

    # Chain completes
    handler.on_chain_end({"output": "The projected annual revenue is $9.6M"})
    print("  [chain] RetrievalQA completed")
    print()

    # --- 4. Inspect the audit trail ---
    print("Audit trail (tamper-evident, hash-chained):")
    entries = agent._audit.query(agent_did=agent.did, limit=20)
    for entry in entries:
        print(f"  [{entry.timestamp.strftime('%H:%M:%S')}] {entry.action}")
        print(f"    Result: {entry.result} | Hash: {entry.entry_hash[:16]}...")

    # --- 5. Verify audit chain integrity ---
    print()
    from trusthub.audit.integrity import verify_audit_chain

    valid, count = verify_audit_chain()
    print(f"Audit chain integrity: {'VALID' if valid else 'TAMPERED'} ({count} entries)")


if __name__ == "__main__":
    main()
