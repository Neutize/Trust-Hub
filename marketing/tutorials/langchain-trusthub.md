# How to Add Post-Quantum Identity to Your LangChain Agent in 5 Minutes

Your LangChain agent can browse the web, query databases, and execute code. But ask yourself: **who is your agent?**

Right now, most AI agents operate as anonymous processes. That creates three urgent problems:

- **Agent impersonation** -- nothing stops a malicious actor from spinning up a process that *claims* to be your agent and calling your tools on your behalf.
- **Tool poisoning** -- without signed execution, you cannot verify that a tool call actually originated from the agent you trust.
- **No audit trail** -- when something goes wrong (and it will), there is no cryptographic proof of what happened, who did it, or when.

Trust Hub SDK fixes all three. In this tutorial you will give your LangChain agent a post-quantum cryptographic identity, sign every tool execution, and get an immutable audit trail -- in under 30 lines of code.

## Prerequisites

- Python 3.10+
- A LangChain project with at least one tool
- An OpenAI API key (or any LLM provider LangChain supports)

## Step 1: Install the SDK

```bash
pip install trusthub-sdk[langchain]
```

This pulls in the core Trust Hub SDK plus the LangChain integration module.

## Step 2: Create a TrustAgent with PQC Identity

Every agent gets a decentralized identity backed by **ML-DSA-65** (the NIST-standardized post-quantum digital signature algorithm).

```python
from trusthub import TrustAgent, LedgerStore, TrustScorer
from trusthub.integrations.langchain import TrustHubToolWrapper
from trusthub.constants import LedgerEntryType

# Create an agent with a post-quantum cryptographic identity
agent_identity = TrustAgent.create(
    name="research-assistant",
    algorithm="ML-DSA-65",
    metadata={
        "owner": "acme-corp",
        "environment": "production",
        "version": "1.0.0",
    },
)

print(f"Agent DID: {agent_identity.did}")
# Agent DID: did:trusthub:agent:8f3a...c7e1
print(f"Algorithm: {agent_identity.algorithm}")
# Algorithm: ML-DSA-65
```

Your agent now has a globally unique decentralized identifier (DID) and a PQC key pair. The private key never leaves the local environment.

## Step 3: Wrap Your LangChain Tools

Take your existing LangChain tools and wrap them with `TrustHubToolWrapper`. Every invocation will be cryptographically signed by the agent's identity and logged to the ledger.

```python
from langchain_community.tools import DuckDuckGoSearchRun, WikipediaQueryRun
from langchain_community.utilities import WikipediaAPIWrapper

# Your standard LangChain tools
search = DuckDuckGoSearchRun()
wiki = WikipediaQueryRun(api_wrapper=WikipediaAPIWrapper())

# Initialize the ledger for audit storage
ledger = LedgerStore()

# Wrap each tool -- one line per tool
trusted_search = TrustHubToolWrapper(
    tool=search,
    agent=agent_identity,
    ledger=ledger,
)

trusted_wiki = TrustHubToolWrapper(
    tool=wiki,
    agent=agent_identity,
    ledger=ledger,
)

# Use them exactly like normal LangChain tools
result = trusted_search.invoke("latest NIST post-quantum standards")
print(result)
```

The wrapped tools have the same interface as the originals. Your existing chains and agents work without modification.

## Step 4: Check the Audit Trail

Every tool call is automatically recorded as a signed ledger entry. No extra code required.

```python
# Query the ledger for this agent's activity
entries = ledger.query(
    agent_did=agent_identity.did,
    entry_type=LedgerEntryType.TOOL_EXECUTION,
)

for entry in entries:
    print(f"Tool:      {entry.tool_name}")
    print(f"Input:     {entry.input_hash}")
    print(f"Output:    {entry.output_hash}")
    print(f"Timestamp: {entry.timestamp}")
    print(f"Signature: {entry.signature[:32]}...")
    print(f"Verified:  {entry.verify()}")
    print("---")
```

```
Tool:      duckduckgo_search
Input:     a3f2...81d4
Output:    c9e7...3b2a
Timestamp: 2026-03-15T14:32:01Z
Signature: 7f2b3c8a9d1e4f5a6b7c8d9e...
Verified:  True
---
```

The ledger stores **hashes** of inputs and outputs -- never raw data. Your actual payloads stay private.

## Step 5: Verify a Message Signature

Need to prove an agent produced a specific output? Verify it directly.

```python
# Sign an arbitrary message
message = "Quarterly risk report: 3 critical findings resolved."
signature = agent_identity.sign(message.encode())

# Anyone with the agent's public DID can verify
is_valid = TrustAgent.verify(
    did=agent_identity.did,
    message=message.encode(),
    signature=signature,
)

print(f"Signature valid: {is_valid}")
# Signature valid: True
```

This works across services. Any party that resolves the agent's DID can verify the signature without sharing secrets.

## Step 6: Check the Agent's Trust Score

Trust Hub tracks agent behavior over time and computes a trust score based on verification history, policy compliance, and ledger activity.

```python
scorer = TrustScorer(ledger=ledger)

score = scorer.evaluate(agent_identity.did)

print(f"Trust score: {score.value}/100")
print(f"Factors:     {score.factors}")
# Trust score: 92/100
# Factors: {'verified_executions': 47, 'policy_violations': 0, 'uptime_days': 12}
```

Trust scores give you a runtime signal for access control decisions -- gate sensitive tools behind a minimum score threshold.

## What You Built

In about 25 lines of integration code, your LangChain agent now has:

| Capability | What it solves |
|---|---|
| PQC identity (ML-DSA-65) | Agent impersonation |
| Signed tool execution | Tool poisoning |
| Immutable audit trail | Accountability gaps |
| Trust scoring | Runtime access control |

All of this is **quantum-resistant from day one** -- no migration needed when cryptographically relevant quantum computers arrive.

## Next Steps

- **[Trust Hub SDK Docs](https://docs.universaltrusthub.com)** -- full API reference, configuration options, and advanced patterns.
- **[Gateway Integration Guide](https://docs.universaltrusthub.com/gateway)** -- add encrypted agent-to-agent communication with ML-KEM.
- **[Console Quickstart](https://docs.universaltrusthub.com/console)** -- manage identities, policies, and audit logs from a dashboard.
- **[LedgerStore Deep Dive](https://docs.universaltrusthub.com/ledger)** -- learn how proofs are anchored to the Trust Hub consortium ledger.

Questions? Open an issue on [GitHub](https://github.com/universal-trust-hub/trusthub-sdk) or join the community on Discord.
