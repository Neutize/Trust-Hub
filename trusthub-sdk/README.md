# Trust Hub SDK

Trust infrastructure for AI agents and humans. Provides decentralized identity based on NIST post-quantum algorithms (DIDs), secure agent-to-agent communication, tamper-evident audit logging, a trust ledger with Merkle proofs, W3C Verifiable Credentials, cross-organization federation, behavioral threat detection, runtime safety enforcement, threat intelligence sharing, content-addressable tool fingerprinting, and cross-border RWA tokenization governance.

[![License](https://img.shields.io/badge/license-Apache%202.0-blue)]()

> **Security status.** ML-DSA and ML-KEM run in OpenSSL, through the `cryptography` package.
> The build is not a FIPS 140-3 validated module, and this project has not had an outside
> security audit. [Help us find what is wrong](../CHALLENGE.md).

## Products

| Product | Description |
|---------|-------------|
| **Identity** | ML-DSA (Dilithium) based DIDs with W3C DID Core compliance |
| **Gateway** | FastAPI sidecar with policy engine, middleware pipeline, rate limiting |
| **Ledger** | Hash-chained append-only trust ledger with Merkle tree proofs |
| **Console** | Management API for all subsystems |
| **Credentials** | W3C Verifiable Credential issuance, verification, and presentation |
| **ADR** | Agent Detection & Response — behavioral monitoring, anomaly detection, incident response |
| **Trust Vault** | Replaces sensitive values with random codes before a prompt reaches a model, and restores them only inside your systems, for the people and uses your policy allows |
| **Skill ID** | Content-addressable tool fingerprinting — anti-slopsquatting via SHA3-256 tree hashing |
| **AARTS** | AI Agent Runtime Safety — deny-by-default policy enforcement |
| **Beacon** | PQC-signed cross-organization threat intelligence sharing |
| **RWA Governance** | Cross-border tokenized asset governance with multi-jurisdictional compliance (paid, 14-day trial) |
| **Billing** | API key management, tier-based access control, usage metering |
| **Federation** | Cross-organization trust resolution and scoring |

## Features

- **PQC Identity** — ML-DSA-44/65/87 based DIDs with W3C DID Core compliance
- **Hybrid Cryptography** — ECC + PQC combined signatures for transition-period security
- **Secure MCP Transport** — PQuAKE 4-step handshake with ML-KEM key exchange and AES-256-GCM channels
- **Tamper-Proof Audit** — SHA3-256 hash-chained append-only audit log
- **Trust Ledger** — Append-only hash-chained ledger with Merkle tree inclusion proofs
- **Trust Scoring** — Weighted scoring with configurable weights and time decay
- **W3C Verifiable Credentials** — Issue, hold, present, and verify credentials with PQC signatures
- **Federation** — Cross-organization DID resolution, trust scoring, and trust records
- **Policy Engine** — Rule-based access control with RBAC, dry-run testing, and hot-reload
- **Console API** — Full management API under `/console/` for all subsystems
- **ADR (Agent Detection & Response)** — Behavioral profiling, anomaly detection, threat alerts, quarantine, and incident response
- **Skill ID** — Content-addressable tool fingerprinting with SHA3-256 tree hashing to prevent slopsquatting attacks
- **AARTS** — AI Agent Runtime Safety standard with deny-by-default policy enforcement, host/adapter/engine architecture
- **Beacon** — PQC-signed threat intelligence sharing across organizations with subscription filtering
- **RWA Governance** — Cross-border tokenized real-world asset governance with jurisdiction registry, compliance proofs, and governance chain
- **Billing** — API key provisioning, tier-based access control (free/pro/enterprise), usage metering, and quota enforcement
- **Framework Integrations** — LangChain callback handler, Claude Agent SDK wrapper, AutoGen, CrewAI
- **CLI** — `trusthub` command for identity, signing, audit, ledger, credentials, federation, ADR, and more

## Installation

The package is not on PyPI yet, so do not install that name from there. From a copy of this
repository:

```bash
pip install ./trusthub-sdk
```

With framework integrations:

```bash
pip install "./trusthub-sdk[langchain]"
pip install "./trusthub-sdk[claude]"
pip install "./trusthub-sdk[dev]"       # for development
```

## Quick Start

```python
from trusthub import TrustAgent

# Create two agents with post-quantum identity
alice = TrustAgent.create(org="acme", entity_type="agent")
bob = TrustAgent.create(org="acme", entity_type="human")

# Sign a message
signed = alice.sign_message(b"Transfer $500 to account XYZ")
print(f"DID: {alice.did}")
print(f"Algorithm: {signed.algorithm}")  # ML-DSA-65

# Verify (Bob needs Alice's DID document)
bob._resolver.register(alice.did_document)
assert bob.verify_message(signed, alice.did)
```

### RWA Tokenization Governance

```python
from trusthub.rwa import TokenizationGovernor
from trusthub.crypto.signing import PQCSigner
from trusthub.constants import MLDSALevel

signer = PQCSigner(MLDSALevel.LEVEL_3)
keypair = signer.generate_keypair()

# Initialize governor with PQC signer and trust ledger
governor = TokenizationGovernor(signer=signer, ledger=ledger)

# Register jurisdictions
governor.registry.register({
    "jurisdiction_id": "KE",
    "name": "Kenya",
    "regulatory_body": "Capital Markets Authority",
    "frameworks": ["Capital Markets Act"],
})
governor.registry.register({
    "jurisdiction_id": "AE-AZ",
    "name": "Abu Dhabi (ADGM)",
    "regulatory_body": "FSRA",
    "frameworks": ["FSMR 2015"],
})

# Establish cross-border trust
governor.registry.establish_trust(source="KE", target="AE-AZ")

# Issue property credential and tokenize
credential = governor.issue_property_credential(
    jurisdiction="KE",
    owner_did=alice.did,
    property_data={"address": "Nairobi, Kenya", "value_usd": 250_000},
)

result = governor.tokenize(
    credential_id=credential.id,
    token_standard="ERC-3643",
    partitions=4,
)

# Request cross-border transfer
transfer = governor.request_transfer(
    token_id=result.token_id,
    from_jurisdiction="KE",
    to_jurisdiction="AE-AZ",
    recipient_did=bob.did,
)
print(f"Transfer status: {transfer.status}")
print(f"Compliance proof: {transfer.proof_id}")
```

## Trust Ledger

```python
from trusthub import TrustAgent, LedgerStore, CredentialManager, TrustScorer
from trusthub.constants import LedgerEntryType, MLDSALevel
from trusthub.crypto.signing import PQCSigner

resolver = DIDResolver()
admin = TrustAgent.create(org="acme", entity_type="human", resolver=resolver)
worker = TrustAgent.create(org="acme", entity_type="agent", resolver=resolver)

store = LedgerStore("ledger.db")
signer = PQCSigner(MLDSALevel.LEVEL_3)
keypair = signer.generate_keypair()

# Issue credential
cred_mgr = CredentialManager(store, signer, keypair)
cred = cred_mgr.issue(admin.did, worker.did, "AgentCapability", {"cap": "tool:search"})

# Compute trust score (with optional time decay)
from trusthub import TrustScoringConfig
config = TrustScoringConfig(time_decay_enabled=True, decay_half_life_days=30)
scorer = TrustScorer(store, config=config)
score = scorer.compute_score(worker.did)
print(f"Trust score: {score.score}")
```

## W3C Verifiable Credentials

```python
from trusthub import CredentialIssuer, CredentialVerifier, CredentialHolder

# Issue
issuer = CredentialIssuer(signer=signer, keypair=keypair)
credential = issuer.issue(
    issuer_did=admin.did, subject_did=worker.did,
    credential_types=["VerifiableCredential", "AgentCapability"],
    claims={"capability": "tool:search"},
)

# Hold and present
holder = CredentialHolder(holder_did=worker.did)
holder.store(credential)
presentation = holder.create_presentation([credential.id], signer=signer, keypair=keypair)

# Verify
verifier = CredentialVerifier(resolver=resolver, signer=signer)
assert verifier.verify(credential)
```

## Federation

```python
from trusthub import FederatedResolver, FederationConfig

# Set up cross-org resolution
federated = FederatedResolver(local_resolver=resolver_a, local_org="acme")
federated.add_remote_resolver("globex", resolver_b, FederationConfig(
    org_id="acme", remote_org_id="globex", trust_level=0.8,
))

# Resolve cross-org DID
doc = federated.resolve("did:trusthub:globex:abc123...")

# Compute cross-org trust
trust = federated.compute_cross_org_trust("globex")
```

## Secure Agent-to-Agent Communication

```python
from trusthub.transport.secure_mcp import perform_local_handshake

# PQuAKE handshake — ML-KEM key exchange + HKDF session keys
alice_session, bob_session = perform_local_handshake(
    alice.did, bob.did, security_level=3
)

# Encrypted communication over AES-256-GCM channel
encrypted = alice_session.encrypt(b'{"tool": "payment_api", "amount": 1000}')
plaintext = bob_session.decrypt(encrypted)
```

## Gateway & Console API

```python
from trusthub.gateway.server import create_gateway, run_gateway

# Start the gateway (FastAPI sidecar)
run_gateway()

# Console API endpoints:
# POST /console/identity/dids        — Create DID
# GET  /console/identity/dids        — List DIDs
# POST /console/policy/rules         — Add policy rule
# POST /console/policy/test          — Dry-run policy evaluation
# GET  /console/audit/entries        — View audit log
# GET  /console/audit/verify         — Verify audit chain
# GET  /console/ledger/entries       — View ledger entries
# GET  /console/ledger/scores/{did}  — Get trust score
# GET  /console/org                  — List organizations
# PUT  /console/org/{id}/federation  — Configure federation
# POST /console/adr/quarantine       — Quarantine identity
# GET  /console/adr/alerts           — View threat alerts
# POST /console/aarts/check          — AARTS policy check
# GET  /console/beacon/alerts        — View threat beacons
# POST /console/rwa/jurisdictions    — Register jurisdiction
# POST /console/rwa/tokenize         — Tokenize asset
# POST /console/rwa/transfers        — Request transfer
```

## LangChain Integration

```python
from trusthub.integrations.langchain import TrustHubCallbackHandler

agent = TrustAgent.create(org="acme", entity_type="agent", framework="langchain")
handler = TrustHubCallbackHandler(agent)

# Attach to any LangChain chain
chain.invoke({"input": "query"}, config={"callbacks": [handler]})
# All tool calls are signed and audit-logged automatically
```

## Claude Agent SDK Integration

```python
from trusthub.integrations.claude_sdk import TrustHubToolWrapper

agent = TrustAgent.create(org="acme", entity_type="agent", framework="claude_sdk")
wrapper = TrustHubToolWrapper(agent)

@wrapper.wrap_tool("payment_api")
def process_payment(amount: float) -> dict:
    return {"status": "ok", "amount": amount}

# Tool call is signed with PQC key and logged to audit chain
process_payment(1000.0)
```

## CLI

```bash
trusthub version
trusthub did generate --org acme --type agent --level 3
trusthub did list
trusthub sign message --text "hello world"
trusthub mcp test --level 3
trusthub audit show
trusthub audit verify
trusthub ledger list
trusthub ledger verify
trusthub ledger score <did>
trusthub console identity list
trusthub console policy list
trusthub credential issue --issuer-org acme --subject-org acme
trusthub federation trust <org>
```

## Security Levels

| Level | Signing | Key Exchange | Equivalent |
|-------|---------|-------------|------------|
| 2 | ML-DSA-44 | ML-KEM-512 | AES-128 |
| 3 | ML-DSA-65 | ML-KEM-768 | AES-192 |
| 5 | ML-DSA-87 | ML-KEM-1024 | AES-256 |

## Architecture

```
trusthub/
├── crypto/       ML-DSA signing, ML-KEM key exchange, AES-256-GCM
├── identity/     DID generation, documents, registry, resolver
├── keystore/     Encrypted-at-rest key storage
├── transport/    PQuAKE handshake, secure sessions
├── audit/        Hash-chained, tamper-evident logging
├── policy/       Rule-based RBAC policy engine
├── ledger/       Hash-chained trust ledger with Merkle proofs
├── credentials/  W3C Verifiable Credential exchange
├── federation/   Cross-organization trust resolution
├── adr/          Behavioral monitoring, anomaly detection, incident response
├── skillid/      Content-addressable tool fingerprinting
├── aarts/        AI Agent Runtime Safety (refuses when a check cannot run)
├── beacon/       PQC-signed threat intelligence sharing
├── rwa/          Cross-border RWA tokenization governance
├── billing/      API keys, usage metering, tier management
├── gateway/      FastAPI sidecar with console API
├── integrations/ LangChain, Claude SDK, AutoGen, CrewAI
└── cli/          Command-line interface
```

## Tests

```bash
pytest --ignore=tests/e2e        # unit and integration tests
pytest tests/unit/rwa -v         # RWA module tests
```

The end-to-end tests need a gateway without sign-in, on your own machine (from the repository
root):

```bash
TRUSTHUB_GATEWAY_MODE=local uvicorn start-gateway:app --port 8700
GATEWAY_URL=http://localhost:8700 pytest tests/e2e
```

## Links

- **Docs**: https://docs.universaltrusthub.com
- **Console**: https://console.universaltrusthub.com
- **Website**: https://www.universaltrusthub.com

## License

Apache 2.0
