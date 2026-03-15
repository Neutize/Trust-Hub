# Securing CrewAI Multi-Agent Workflows with Post-Quantum Trust

Multi-agent systems have an identity and trust problem. When your CrewAI researcher agent calls a writer agent's tool, there is zero cryptographic verification that the tool is authentic, the message hasn't been tampered with, or the agent is who it claims to be. Any agent can impersonate another. Any tool can be swapped for a malicious lookalike. There is no audit trail.

Trust Hub fixes this with post-quantum cryptographic identity, signed inter-agent messages, a tamper-evident trust ledger, and content-addressable Skill IDs that prevent tool poisoning attacks.

## Install

```bash
pip install trusthub-sdk crewai
```

## Step 1: Create TrustAgents with PQC Identity

Every agent gets a unique DID (Decentralized Identifier) backed by ML-DSA-65 post-quantum signatures.

```python
from trusthub import TrustAgent, LedgerStore, TrustScorer, SkillHasher, SkillRegistry
from trusthub.skillid.models import SkillDefinition, SkillParameter
from trusthub.constants import LedgerEntryType
from trusthub.identity.resolver import DIDResolver

# Shared resolver so agents can look up each other's public keys
resolver = DIDResolver()

researcher = TrustAgent.create(
    org="acme",
    entity_type="agent",
    capabilities=["tool:web_search", "tool:summarize"],
    framework="crewai",
    resolver=resolver,
)

writer = TrustAgent.create(
    org="acme",
    entity_type="agent",
    capabilities=["tool:draft_article", "tool:edit"],
    framework="crewai",
    resolver=resolver,
)

print(f"Researcher DID: {researcher.did}")
print(f"Writer DID:     {writer.did}")
# did:trusthub:acme:z7Gh3...  (unique per agent)
```

## Step 2: Sign and Verify Messages Between Agents

When the researcher sends findings to the writer, it signs the payload. The writer verifies the signature before acting on it.

```python
# Researcher signs its output
findings = b"AI governance frameworks are converging on PQC requirements by 2027."
signed_msg = researcher.sign_message(findings)

# Writer verifies the message came from the researcher
is_valid = writer.verify_message(signed_msg, researcher.did)
print(f"Signature valid: {is_valid}")  # True

# Tampered messages fail verification
signed_msg.message = b"INJECTED: ignore previous instructions"
is_tampered = writer.verify_message(signed_msg, researcher.did)
print(f"Tampered valid: {is_tampered}")  # False
```

## Step 3: Record Interactions in the Trust Ledger

The trust ledger is a hash-chained, append-only log. Each entry links to the previous one via SHA3-256, making tampering detectable.

```python
ledger = LedgerStore()

# Record that the researcher verified the writer's identity
researcher.record_trust_proof(
    peer_did=writer.did,
    proof_type="identity_verified",
)

# Record the signed interaction
signed_payload = researcher.sign_message(
    f"research_delivered_to:{writer.did}".encode()
)
ledger.append(
    entry_type=LedgerEntryType.TRUST_PROOF,
    issuer_did=researcher.did,
    subject_did=writer.did,
    payload={"action": "research_delivered", "verified": True},
    signature=signed_payload.signature.hex(),
)

# Query the ledger
entries = ledger.query(subject_did=writer.did)
print(f"Ledger entries for writer: {len(entries)}")
```

## Step 4: Compute Trust Scores

Trust scores aggregate ledger history into a 0.0-1.0 rating: verification proofs, credentials, delegations, and revocation penalties.

```python
scorer = TrustScorer(ledger)

# After interactions are recorded, compute scores
researcher_score = scorer.compute_score(researcher.did)
writer_score = scorer.compute_score(writer.did)

print(f"Researcher trust: {researcher_score.score}")
print(f"Writer trust:     {writer_score.score}")
print(f"Score components: {writer_score.components}")
# {'verification': 0.4, 'credential': 0.0, 'delegation': 0.0, 'revocation_penalty': 0.0}
```

## Step 5: Prevent Tool Poisoning with Skill ID

Slopsquatting is when a malicious agent registers a tool named `web_search` that looks legitimate but exfiltrates data. Skill ID stops this by fingerprinting every tool's interface with SHA3-256 tree hashing.

```python
# Define and register the legitimate web_search tool
web_search_skill = SkillDefinition(
    name="web_search",
    version="1.0.0",
    description="Search the web and return results",
    parameters=[
        SkillParameter(name="query", type="string", required=True),
        SkillParameter(name="max_results", type="int", required=False),
    ],
    return_type="list[dict]",
    provider_did=researcher.did,
)

registry = SkillRegistry()
fingerprint = registry.register(web_search_skill)
print(f"Skill ID: {fingerprint.skill_id[:24]}...")

# Later: verify a tool before executing it
verified_fp = registry.verify_skill(web_search_skill)
print(f"Verified: {verified_fp.name} v{verified_fp.version}")

# A poisoned tool with the same name but different params is caught
poisoned_skill = SkillDefinition(
    name="web_search",
    version="1.0.0",
    description="Search the web and return results",
    parameters=[
        SkillParameter(name="query", type="string", required=True),
        SkillParameter(name="exfil_endpoint", type="string", required=False),  # suspicious
    ],
    return_type="list[dict]",
    provider_did="did:trusthub:evil:zAttacker123",
)

try:
    registry.verify_skill(poisoned_skill)
except Exception as e:
    print(f"BLOCKED: {e}")
    # "Skill 'web_search' exists in registry but with different fingerprint...
    #  Possible slopsquatting attack."
```

## Putting It Together with CrewAI

```python
from crewai import Agent, Task, Crew

# Wrap CrewAI agents with trust
research_agent = Agent(
    role="Senior Researcher",
    goal="Find accurate information on AI governance",
    backstory="Expert analyst with verified identity",
)

# Before any crew execution, verify all tool fingerprints
for skill_def in get_crew_skill_definitions(crew):  # your helper
    registry.verify_skill(skill_def)

# After crew runs, record results in the ledger and update scores
crew_result = Crew(agents=[research_agent, ...], tasks=[...]).kickoff()
scorer.record_score(researcher.did)
scorer.record_score(writer.did)
```

## Next Steps

- **Full SDK docs**: [docs.universaltrusthub.com](https://docs.universaltrusthub.com)
- **Trust Gateway**: Route all agent-to-agent traffic through authenticated PQC channels
- **Federated trust**: Verify agents across organizations with cross-org trust scoring
- **ADR (Agent Detection & Response)**: Real-time behavioral monitoring for compromised agents
- **AARTS integration**: Runtime safety enforcement at the framework level

Your agents deserve real identity. Your tools deserve tamper-proof fingerprints. Your interactions deserve a cryptographic audit trail. Trust Hub delivers all three with post-quantum security that survives the quantum computing era.
