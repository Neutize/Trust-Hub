# Adding Cryptographic Trust to Claude Agent SDK Tools

Your Claude-powered agent can call tools, search databases, execute code, and trigger APIs. But here is the uncomfortable question: **how do you prove which agent called what tool, and that the result was not tampered with?**

Today, tool calls are fire-and-forget. There is no cryptographic identity tied to the agent, no signed record of what happened, and no way to audit the chain of actions after the fact. If you are building agents that touch production data, financial systems, or compliance-sensitive workflows, that is a problem.

Trust Hub SDK fixes this. In this tutorial, you will wrap Claude Agent SDK tool functions with post-quantum cryptographic signatures and an automatic audit trail -- in under 50 lines of code.

## Prerequisites

- Python 3.10+
- An [Anthropic API key](https://console.anthropic.com/)
- Basic familiarity with the Claude Agent SDK

## 1. Install

```bash
pip install trusthub-sdk[claude] anthropic
```

The `[claude]` extra pulls in the Claude Agent SDK integration layer.

## 2. Define your tool function

Start with a normal tool function -- the kind you would pass to Claude's tool-use API:

```python
def lookup_customer(customer_id: str) -> dict:
    """Look up a customer record by ID."""
    # Your real database/API call here
    return {
        "id": customer_id,
        "name": "Acme Corp",
        "tier": "enterprise",
        "balance": 142_500.00
    }
```

Nothing special yet. Now let's add trust.

## 3. Create a TrustAgent identity

Every agent gets a cryptographic identity backed by ML-DSA (the NIST post-quantum digital signature standard). This identity is what signs every tool call.

```python
from trusthub import TrustAgent

agent = TrustAgent.create(
    name="customer-support-agent",
    algorithm="ML-DSA-65",          # NIST PQC Level 3
    metadata={
        "team": "support",
        "environment": "production",
        "model": "claude-sonnet-4-20250514"
    }
)

print(f"Agent DID:         {agent.did}")
print(f"Key fingerprint:   {agent.fingerprint}")
```

The agent now has a DID (Decentralized Identifier) and a PQC key pair. The private key signs; the public key lets anyone verify.

## 4. Wrap tools with TrustHubToolWrapper

This is the core integration. `TrustHubToolWrapper` intercepts every tool call, signs the input and output, and logs the event to an auditable hash chain.

```python
from trusthub.integrations.claude import TrustHubToolWrapper
from trusthub.audit import AuditLogger

# Initialize audit logging (local file or remote endpoint)
logger = AuditLogger(
    destination="./audit_logs/support_agent.jsonl",
    hash_chain=True   # Each entry includes hash of previous entry
)

# Wrap your tool functions
wrapper = TrustHubToolWrapper(agent=agent, audit_logger=logger)

trusted_lookup = wrapper.wrap(
    lookup_customer,
    tool_name="lookup_customer",
    description="Look up a customer record by ID"
)
```

`trusted_lookup` is now a drop-in replacement for `lookup_customer`. Same signature, same return value -- but every call is signed and logged.

## 5. Use it with the Claude API

Pass the wrapped tool to Claude exactly as you would the original:

```python
import anthropic

client = anthropic.Anthropic()

response = client.messages.create(
    model="claude-sonnet-4-20250514",
    max_tokens=1024,
    tools=[trusted_lookup.to_claude_tool()],
    messages=[
        {"role": "user", "content": "What's the balance for customer C-1042?"}
    ]
)

# When Claude calls the tool, TrustHubToolWrapper automatically:
# 1. Signs the input (customer_id="C-1042") with the agent's ML-DSA key
# 2. Executes lookup_customer("C-1042")
# 3. Signs the output
# 4. Appends a hash-chained audit log entry
```

## 6. Inspect the audit trail

Every tool execution produces a signed, hash-chained audit record:

```python
for entry in logger.read_entries():
    print(f"Timestamp:    {entry.timestamp}")
    print(f"Tool:         {entry.tool_name}")
    print(f"Agent DID:    {entry.agent_did}")
    print(f"Input hash:   {entry.input_hash}")
    print(f"Output hash:  {entry.output_hash}")
    print(f"Signature:    {entry.signature[:32]}...")
    print(f"Chain hash:   {entry.chain_hash}")
    print()
```

The `chain_hash` links each entry to the previous one. If anyone modifies or deletes a record in the middle, the chain breaks -- and verification fails.

## 7. Verify integrity

After the fact (or in real-time), verify that the entire audit trail is intact and every signature is valid:

```python
from trusthub.audit import AuditLogger

results = logger.verify_chain()

print(f"Total entries:  {results.total}")
print(f"Valid:          {results.valid}")
print(f"Chain intact:   {results.chain_intact}")

if not results.chain_intact:
    print(f"Broken at entry {results.first_broken_index}")
```

This gives you a tamper-evident log that answers: **which agent called which tool, with what inputs, producing what outputs, and can we cryptographically prove none of it was altered?**

## What you get

| Without Trust Hub | With Trust Hub |
|---|---|
| No agent identity | PQC-backed DID per agent |
| Unsigned tool calls | ML-DSA signed inputs and outputs |
| Plain-text logs (if any) | Hash-chained, tamper-evident audit trail |
| "Trust me" | Cryptographically verifiable |

## Next steps

- **[Trust Hub SDK docs](https://docs.universaltrusthub.com/sdk)** -- full API reference and advanced configuration
- **[Agent identity guide](https://docs.universaltrusthub.com/identity/agents)** -- DID lifecycle, key rotation, multi-agent delegation
- **[Ledger integration](https://docs.universaltrusthub.com/ledger)** -- anchor audit proofs to the Trust Hub Ledger for independent verification
- **[Gateway policies](https://docs.universaltrusthub.com/gateway)** -- enforce runtime policies on which agents can call which tools

The SDK is open-source. Star the repo, file issues, and build trust into your agents from day one.

```bash
pip install trusthub-sdk[claude]
```
