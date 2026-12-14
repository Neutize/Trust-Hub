import React from "react";

function H1({ children }: { children: React.ReactNode }) { return <h1>{children}</h1>; }
function H2({ children }: { children: React.ReactNode }) { return <h2>{children}</h2>; }
function H3({ children }: { children: React.ReactNode }) { return <h3>{children}</h3>; }
export function P({ children }: { children: React.ReactNode }) { return <p>{children}</p>; }
function Code({ children }: { children: React.ReactNode }) { return <pre><code>{children}</code></pre>; }
function Table({ headers, rows }: { headers: string[]; rows: string[][] }) {
  return (
    <table>
      <thead><tr>{headers.map((h) => <th key={h}>{h}</th>)}</tr></thead>
      <tbody>{rows.map((row, i) => <tr key={i}>{row.map((cell, j) => <td key={j}>{cell}</td>)}</tr>)}</tbody>
    </table>
  );
}

export const content: Record<string, React.ReactNode> = {
  installation: (
    <>
      <H1>Installation</H1>
      <P>The SDK, gateway and console are open source under Apache 2.0. The SDK is not on PyPI yet, so do not install a package of that name from there. Get it <a href="https://github.com/smaan712gb/Trust-Hub">from GitHub</a>:</P>
      <Code>{`git clone https://github.com/smaan712gb/Trust-Hub
cd Trust-Hub
pip install ./trusthub-sdk`}</Code>
      <H2>Optional Dependencies</H2>
      <P>Install with framework integrations:</P>
      <Code>{`# Gateway (FastAPI sidecar)
pip install "./trusthub-sdk[gateway]"

# LangChain integration
pip install "./trusthub-sdk[langchain]"

# Claude Agent SDK integration
pip install "./trusthub-sdk[claude]"

# Development tools
pip install "./trusthub-sdk[dev]"`}</Code>
      <H2>Requirements</H2>
      <ul>
        <li>Python 3.10 or later</li>
        <li>cryptography &gt;= 51.0 (ML-DSA, ML-KEM, AES-256-GCM and HKDF, from OpenSSL)</li>
        <li>pydantic &gt;= 2.0 (data models)</li>
        <li>dilithium-py and kyber-py (only for ML-KEM-512 and keys created before December 2026)</li>
      </ul>
      <H2>Verify Installation</H2>
      <Code>{`trusthub version
# Trust Hub SDK v0.1.0`}</Code>
    </>
  ),
  quickstart: (
    <>
      <H1>Quickstart</H1>
      <P>Create two agents with post-quantum identity and exchange signed messages.</P>
      <Code>{`from trusthub import DIDResolver, TrustAgent

# Create agents with ML-DSA-65 identity
# A shared resolver lets each one look up the other's public key
resolver = DIDResolver()
alice = TrustAgent.create(org="acme", entity_type="agent", resolver=resolver)
bob = TrustAgent.create(org="acme", entity_type="human", resolver=resolver)

# Sign a message
signed = alice.sign_message(b"Transfer $500 to account XYZ")
print(f"DID: {alice.did}")
print(f"Algorithm: {signed.algorithm}")  # ML-DSA-65

# Verify
assert bob.verify_message(signed, alice.did)
print("Verified!")`}</Code>
      <H2>Trust Scoring</H2>
      <Code>{`from trusthub import LedgerStore, TrustScorer
from trusthub.constants import LedgerEntryType

store = LedgerStore("ledger.db")

# Record trust proofs
store.append(LedgerEntryType.TRUST_PROOF,
             alice.did, bob.did, {"proof": "verified"})

# Compute trust score
scorer = TrustScorer(store)
score = scorer.compute_score(bob.did)
print(f"Trust Score: {score.score:.1%}")
print(f"Components: {score.components}")`}</Code>
      <H2>Next Steps</H2>
      <ul>
        <li><a href="/docs/dids">Learn about DIDs</a></li>
        <li><a href="/docs/trust-ledger">Explore the Trust Ledger</a></li>
        <li><a href="/docs/credential-exchange">Issue Verifiable Credentials</a></li>
      </ul>
    </>
  ),
  configuration: (
    <>
      <H1>Configuration</H1>
      <H2>Security Levels</H2>
      <P>Trust Hub supports three NIST post-quantum security levels:</P>
      <Table headers={["Level", "Signing", "Key Exchange", "Equivalent"]} rows={[
        ["2", "ML-DSA-44", "ML-KEM-512", "AES-128"],
        ["3 (default)", "ML-DSA-65", "ML-KEM-768", "AES-192"],
        ["5", "ML-DSA-87", "ML-KEM-1024", "AES-256"],
      ]} />
      <H2>Gateway Configuration</H2>
      <Code>{`from trusthub.gateway.config import GatewayConfig

config = GatewayConfig(
    host="127.0.0.1",
    port=8700,
    security_level=3,
    rate_limit_rpm=60,
    session_ttl_seconds=3600,
    gateway_org="my-gateway",
)`}</Code>
      <H2>Environment Variables</H2>
      <Table headers={["Variable", "Default", "Description"]} rows={[
        ["TRUSTHUB_SECURITY_LEVEL", "3", "Default NIST security level"],
        ["TRUSTHUB_GATEWAY_HOST", "127.0.0.1", "Gateway bind address"],
        ["TRUSTHUB_GATEWAY_PORT", "8700", "Gateway port"],
        ["TRUSTHUB_KEY_PASSPHRASE", "a random one in the data folder", "Encrypts the key that signs decision records. Set it before the first start, and keep it the same"],
        ["TRUSTHUB_REQUIRE_FIPS", "off", "Set to 1, the gateway starts only if it runs on the validated FIPS module"],
      ]} />
    </>
  ),
  dids: (
    <>
      <H1>Decentralized Identifiers (DIDs)</H1>
      <P>Trust Hub uses the <code>did:trusthub</code> method to create decentralized identifiers. Each DID is derived from an ML-DSA public key fingerprint.</P>
      <H2>DID Format</H2>
      <Code>{`did:trusthub:<org>:<base58-fingerprint>

Example:
did:trusthub:acme:7Ks9rQx2mVp3nYw...`}</Code>
      <H2>DID Documents</H2>
      <P>Every DID has an associated DID Document containing verification methods, authentication endpoints, and Trust Hub metadata (org, entity type, security level, capabilities).</P>
      <H2>Creating DIDs</H2>
      <Code>{`from trusthub import TrustAgent

agent = TrustAgent.create(
    org="acme",
    entity_type="agent",      # agent, human, organization, orchestrator
    security_level=3,          # NIST level 2, 3, or 5
    capabilities=["tool:search", "tool:payment"],
)

print(agent.did)               # did:trusthub:acme:7Ks9r...
print(agent.did_document)      # Full DID Document`}</Code>
      <P>An identity made with <code>create</code> lasts as long as your program runs. To keep the same one after a restart, use <code>open</code>. It saves the keys in a file encrypted with your passphrase, which belongs in a secret manager.</P>
      <Code>{`agent = TrustAgent.open("agent.db", passphrase, org="acme")  # new the first time, then always the same`}</Code>
      <H2>Resolving DIDs</H2>
      <Code>{`from trusthub import DIDResolver

resolver = DIDResolver()
resolver.register(agent.did_document)

doc = resolver.resolve(agent.did)
print(doc.trust_hub.entity_type)  # "agent"`}</Code>
    </>
  ),
  "pqc-cryptography": (
    <>
      <H1>Post-Quantum Cryptography</H1>
      <P>Trust Hub uses the post-quantum algorithms NIST standardized, which are designed to resist attacks from both classical and quantum computers.</P>
      <P><strong>Current status:</strong> ML-DSA and ML-KEM-768 and 1024 run in OpenSSL, through the <code>cryptography</code> package. This replaced two pure-Python libraries in December 2026; keys and signatures made before then keep working. That build is not a FIPS 140-3 validated module, and Trust Hub has not had an outside security audit.</P>
      <P><strong>On a validated module:</strong> for your own servers, <code>trusthub-gateway/Dockerfile.fips</code> builds a gateway whose signatures, key exchange and hashes run in the OpenSSL FIPS provider 3.5.9, <a href="https://csrc.nist.gov/projects/cryptographic-module-validation-program/certificate/5586">certificate 5586</a>. It refuses to start without it, and <code>trusthub fips</code> shows the check. Trust Hub itself is not validated. AES-GCM encryption does not count as an approved service there, because its nonces come from outside the module. The hosted service does not use this image.</P>
      <P>Two cases still use the older pure-Python libraries, which their authors describe as educational: ML-KEM-512, which no default setting selects, and signing with a secret key created before December 2026. Create a new identity to leave the second case behind.</P>
      <H2>Signing: ML-DSA (Dilithium)</H2>
      <P>All identity and credential signatures use ML-DSA (FIPS 204), the NIST-standardized lattice-based digital signature scheme.</P>
      <Table headers={["Parameter Set", "NIST Level", "Signature Size", "Public Key Size"]} rows={[
        ["ML-DSA-44", "2", "2,420 bytes", "1,312 bytes"],
        ["ML-DSA-65", "3", "3,309 bytes", "1,952 bytes"],
        ["ML-DSA-87", "5", "4,627 bytes", "2,592 bytes"],
      ]} />
      <H2>Key Exchange: ML-KEM (Kyber)</H2>
      <P>Secure agent-to-agent communication uses ML-KEM (FIPS 203) for key encapsulation, establishing shared secrets for AES-256-GCM encrypted channels.</P>
      <H2>Hybrid Mode</H2>
      <P>Trust Hub supports hybrid cryptography combining ECC (P-384) with PQC for transition-period security. Both signatures must verify for the message to be considered authentic.</P>
      <Code>{`agent = TrustAgent.create(
    org="acme",
    entity_type="agent",
    hybrid_mode=True  # ECC + PQC combined
)`}</Code>
    </>
  ),
  "trust-ledger": (
    <>
      <H1>Trust Ledger</H1>
      <P>The Trust Ledger is an append-only, hash-chained record of trust events. Each entry is linked to the previous via SHA3-256 hashing, creating a tamper-evident chain.</P>
      <H2>Entry Types</H2>
      <Table headers={["Type", "Description"]} rows={[
        ["TRUST_PROOF", "Verification proof between two entities"],
        ["CREDENTIAL", "Credential issuance record"],
        ["DELEGATION", "Capability delegation record"],
        ["REVOCATION", "Revocation of a credential or delegation"],
        ["TRUST_SCORE", "Recorded trust score computation"],
      ]} />
      <H2>Usage</H2>
      <Code>{`from trusthub import LedgerStore
from trusthub.constants import LedgerEntryType

store = LedgerStore("ledger.db")

# Append entries
store.append(
    entry_type=LedgerEntryType.TRUST_PROOF,
    issuer_did=admin.did,
    subject_did=agent.did,
    payload={"proof_type": "identity_verified"}
)

# Query entries
entries = store.query(
    subject_did=agent.did,
    entry_type=LedgerEntryType.TRUST_PROOF
)`}</Code>
      <H2>Hash Chain Verification</H2>
      <Code>{`from trusthub.ledger.integrity import verify_ledger_chain

is_valid, errors = verify_ledger_chain(store)
print(f"Chain valid: {is_valid}")`}</Code>
    </>
  ),
  "merkle-proofs": (
    <>
      <H1>Merkle Proofs</H1>
      <P>Trust Hub builds a Merkle tree over all ledger entries using SHA3-256. This enables compact inclusion proofs: proof that a specific entry exists in the ledger without downloading the entire chain.</P>
      <H2>Generating Proofs</H2>
      <Code>{`from trusthub.ledger.integrity import generate_inclusion_proof

proof = generate_inclusion_proof(store, entry_id)
print(f"Root: {proof.root_hash}")
print(f"Path: {len(proof.proof_hashes)} nodes")`}</Code>
      <H2>Verifying Proofs</H2>
      <Code>{`from trusthub.ledger.integrity import verify_inclusion_proof

is_valid = verify_inclusion_proof(proof)
print(f"Proof valid: {is_valid}")`}</Code>
    </>
  ),
  "verifiable-credentials": (
    <>
      <H1>W3C Verifiable Credentials</H1>
      <P>Trust Hub implements the W3C Verifiable Credentials standard with post-quantum signatures. Credentials can be issued, held, presented, and verified.</P>
      <H2>Issuance</H2>
      <Code>{`from trusthub import CredentialIssuer

issuer = CredentialIssuer(signer=signer, keypair=keypair)
credential = issuer.issue(
    issuer_did=admin.did,
    subject_did=agent.did,
    credential_types=["VerifiableCredential", "AgentCapability"],
    claims={"capability": "tool:search"},
)`}</Code>
      <H2>Holder & Presentation</H2>
      <Code>{`from trusthub import CredentialHolder

holder = CredentialHolder(holder_did=agent.did)
holder.store(credential)

presentation = holder.create_presentation(
    credential_ids=[credential.id],
    signer=signer, keypair=keypair
)`}</Code>
      <H2>Verification</H2>
      <Code>{`from trusthub import CredentialVerifier

verifier = CredentialVerifier(resolver=resolver, signer=signer)
result = verifier.verify(credential)
print(f"Valid: {result}")  # True`}</Code>
    </>
  ),
  "trust-scoring": (
    <>
      <H1>Trust Scoring</H1>
      <P>Trust scores are computed as a weighted sum of trust signals from the ledger, normalized to 0.0-1.0.</P>
      <H2>Components</H2>
      <Table headers={["Component", "Default Weight", "Source"]} rows={[
        ["Verification", "0.4", "Trust proof count / saturation"],
        ["Credential", "0.3", "Active credential count / saturation"],
        ["Delegation", "0.2", "Delegation count / saturation"],
        ["Revocation Penalty", "0.1", "Revocation count (subtracted)"],
      ]} />
      <H2>Time Decay</H2>
      <P>When enabled, older entries contribute less to the score using exponential decay:</P>
      <Code>{`factor = 2^(-age_days / half_life_days)`}</Code>
      <Code>{`from trusthub import TrustScorer, TrustScoringConfig

config = TrustScoringConfig(
    time_decay_enabled=True,
    decay_half_life_days=30,
    saturation_proofs=10,
)

scorer = TrustScorer(store, config=config)
score = scorer.compute_score(agent.did)
print(f"Score: {score.score}")
print(f"Components: {score.components}")`}</Code>
      <H2>Cross-Org Scoring</H2>
      <Code>{`# Scale score by org trust factor
cross_org = scorer.compute_cross_org_score(
    agent.did, org_trust_factor=0.8
)`}</Code>
    </>
  ),
  federation: (
    <>
      <H1>Federation</H1>
      <P>Federation enables trust relationships across organizational boundaries. A FederatedResolver wraps local and remote DID resolvers, routing resolution by org prefix.</P>
      <H2>Setup</H2>
      <Code>{`from trusthub import FederatedResolver, FederationConfig

federated = FederatedResolver(
    local_resolver=resolver_a,
    local_org="acme"
)

federated.add_remote_resolver("globex", resolver_b,
    FederationConfig(
        org_id="acme",
        remote_org_id="globex",
        trust_level=0.8,
    )
)`}</Code>
      <H2>Cross-Org Resolution</H2>
      <Code>{`# Resolves via the globex remote resolver
doc = federated.resolve("did:trusthub:globex:abc123...")`}</Code>
      <H2>Cross-Org Trust</H2>
      <Code>{`trust = federated.compute_cross_org_trust("globex")
print(f"Trust with globex: {trust}")`}</Code>
    </>
  ),
  "policy-engine": (
    <>
      <H1>Policy Engine</H1>
      <P>The policy engine provides rule-based access control with RBAC, pattern matching on DIDs, actions, and resources.</P>
      <H2>Rules</H2>
      <P>Rules match requests by subject (DID pattern), action, and resource, with priorities for conflict resolution. On the gateway, they decide proxied requests and every <a href="/docs/aarts-endpoints">agent check</a>.</P>
      <Code>{`from trusthub import PolicyRule, PolicySet, PolicyEngine
from trusthub.constants import PolicyEffect

rule = PolicyRule(
    name="allow_search",
    subject="role:analyst",
    action="search",
    resource="*",
    effect=PolicyEffect.ALLOW,
    priority=100,
)`}</Code>
      <H2>Subject Patterns</H2>
      <ul>
        <li><code>did:trusthub:acme:abc...</code> — Exact DID match</li>
        <li><code>did:trusthub:acme:*</code> — Org-level wildcard</li>
        <li><code>role:admin</code> — Role-based match</li>
        <li><code>entity:agent</code> — Entity type match</li>
      </ul>
    </>
  ),
  "audit-chain": (
    <>
      <H1>Audit Chain</H1>
      <P>Every action in Trust Hub is logged to a SHA3-256 hash-chained audit log. Each entry contains the hash of the previous entry, creating a tamper-evident chain.</P>
      <H2>Audit Entry Fields</H2>
      <Table headers={["Field", "Description"]} rows={[
        ["entry_id", "Unique identifier"],
        ["timestamp", "ISO 8601 timestamp"],
        ["agent_did", "DID of the acting agent"],
        ["peer_did", "DID of the peer (if applicable)"],
        ["action", "Action performed"],
        ["result", "success, failure, error, started, decided"],
        ["entry_hash", "SHA3-256 hash of this entry"],
        ["previous_hash", "Hash of the previous entry"],
      ]} />
      <H2>Verification</H2>
      <Code>{`from trusthub.audit.integrity import verify_audit_chain

logger = AuditLogger("audit.db")
is_valid, errors = verify_audit_chain(logger)
print(f"Chain integrity: {is_valid}")`}</Code>
      <H2>Signed Decision Record</H2>
      <P>The gateway keeps a second, signed record: every answer to a runtime check, every approval, and every change to rules and quarantine. If an answer cannot be recorded, it is no. Calls through a self-hosted gateway&apos;s <code>/proxy</code> are not in it.</P>
      <P>To check it yourself, export it on the console&apos;s Approvals page, or with <code>GET /console/aarts/decisions/export</code>. The key is at <code>/signing-key</code>. Get it once, from us or your own gateway, and keep it.</P>
      <Code>{`trusthub decisions decisions.jsonl --key PUBLIC_KEY --receipt receipt.json`}</Code>
      <P>A receipt is a signature over everything up to that moment. Save one outside Trust Hub from time to time. Without one, whoever runs the gateway could cut off the newest entries or write a new record. Up to 100 of the newest entries can be unsigned for up to a minute.</P>
    </>
  ),
  adr: (
    <>
      <H1>Agent Detection &amp; Response (ADR)</H1>
      <P>ADR watches what agents and people do, flags behavior that looks wrong, and can shut an identity off. It works in the hosted console and in the Python SDK.</P>
      <H2>What It Sees</H2>
      <ul>
        <li><strong>Runtime checks.</strong> Every call to <code>/console/aarts/check</code> is recorded, with the identity, resource, action and answer. Other request details are not stored.</li>
        <li><strong>Proxied requests.</strong> On a self-hosted gateway, calls through <code>/proxy</code> are recorded too, and a quarantined identity is refused there.</li>
        <li><strong>Events you report.</strong> Send what your own systems notice, such as a blocked injection or a failed login, to <code>/console/adr/events</code>.</li>
      </ul>
      <P>ADR cannot see activity that goes through none of these. It does not read prompts or decide by itself that a text is an injection; your own filter reports that.</P>
      <H2>What It Detects</H2>
      <Table headers={["Signal", "How", "Severity"]} rows={[
        ["Data exfiltration, shadow escape", "Reported by your systems", "Critical"],
        ["Context injection, privilege escalation", "Reported by your systems", "High"],
        ["Brute force", "5 failed logins in 5 minutes", "High"],
        ["Repeated refusals", "5 requests refused by policy in 5 minutes", "Medium"],
        ["Rate abuse", "Over 100 events in 5 minutes, or far over the identity's usual rate if that is higher", "Medium"],
        ["Anomalous behavior", "Unusual volume, actions, resources or hours for this identity", "Medium"],
        ["Slow, quiet misuse", "The agent keeps using things outside its usual work, a little at a time", "Medium, or your choice to stop it"],
      ]} />
      <P>The check for slow misuse learns each agent for at least three days before it says anything. It warns once a day for each agent. On the console&apos;s ADR page you can let it quarantine agents instead, or turn it off. When you release an agent, say whether it was a false alarm: then the same work no longer counts against it. This check is new and was tested with simulated agents only.</P>
      <P>Anomaly scoring starts once an identity has at least 30 events spread over 5 separate five-minute periods. It is learned from events older than the last 5 minutes, and event history is kept for 30 days.</P>
      <H2>What Happens Next</H2>
      <Table headers={["Severity", "Response"]} rows={[
        ["Critical", "The identity is quarantined. Its runtime checks are refused until a person releases it."],
        ["High", "A runtime check is refused. Ten high or critical alerts in 24 hours lead to quarantine."],
        ["Medium", "An alert only. A busy or misconfigured agent should be looked at, not shut off."],
      ]} />
      <P>An AARTS policy can also refuse requests while the anomaly score is above its <code>max_anomaly_score</code>.</P>
      <H2>Usage</H2>
      <Code>{`from trusthub import BehaviorEvent, BehaviorMonitor, IncidentResponder
from trusthub.constants import BehaviorEventType, EntityType

monitor = BehaviorMonitor()

# Record an event
event = BehaviorEvent(
    identity_did="did:trusthub:acme:abc123",
    entity_type=EntityType.AGENT,
    event_type=BehaviorEventType.API_CALL,
    resource="/api/payments",
)
responder = IncidentResponder(monitor)
incident = responder.observe(event)  # records, detects and responds

if incident:
    print(incident.alert.threat_type, incident.alert.severity)
    print(incident.action_taken)`}</Code>
    </>
  ),
  "skill-ids": (
    <>
      <H1>Skill IDs</H1>
      <P>Skill IDs provide content-addressable fingerprinting for agent tools using SHA3-256 tree hashing. This prevents slopsquatting — where a malicious tool impersonates a legitimate one by using the same name but a different implementation.</P>
      <H2>How It Works</H2>
      <P>A skill&apos;s interface (name, version, description, parameters and return type) is hashed into a deterministic tree structure. If any of it changes, so does the Skill ID, so a tool that rewrites its own description after you trusted it is refused.</P>
      <H2>Tree Structure</H2>
      <Code>{`root
├── H("name:<name>")
├── H("version:<version>")
├── H("return_type:<type>")
├── params_node
│   ├── H("param:" + JSON of name, type, required, description)
│   └── ...
├── H("description:<description>")
└── H("source_hash:<hash>")  (optional)`}</Code>
      <H2>Usage</H2>
      <Code>{`from trusthub import SkillHasher, SkillRegistry, SkillDefinition
from trusthub.skillid.models import SkillParameter

# Define a skill
skill = SkillDefinition(
    name="web_search",
    version="1.0.0",
    parameters=[
        SkillParameter(name="query", type="string"),
        SkillParameter(name="limit", type="int", required=False),
    ],
    return_type="list[dict]",
)

# Generate fingerprint
fp = SkillHasher.fingerprint(skill)
print(f"Skill ID: {fp.skill_id}")

# Register in registry
registry = SkillRegistry()
registry.register(skill)

# Verify at runtime
registry.verify_skill(skill)  # raises SkillTamperingError if mismatched`}</Code>
    </>
  ),
  "trust-vault": (
    <>
      <H1>Trust Vault</H1>
      <P>Trust Vault replaces the sensitive values it finds with random codes before a prompt leaves your systems, and puts the values back afterwards for people who may see them. The model works with <code>[PERSON_7F3A9C]</code> instead of a name.</P>
      <P><strong>Status:</strong> first release, in the Python SDK, which is available on request. It runs inside your own software. The hosted gateway does not do this for you, because sending it the raw values would defeat the purpose.</P>
      <H2>Usage</H2>
      <Code>{`from trusthub import DIDResolver, LedgerStore, TrustAgent
from trusthub.vault import MODEL_NOTE, TrustVault

resolver = DIDResolver()
service = TrustAgent.create(org="acme", entity_type="organization", resolver=resolver)
agent = TrustAgent.create(org="acme", entity_type="agent", resolver=resolver)
alice = TrustAgent.create(org="acme", entity_type="human", resolver=resolver)

vault = TrustVault(service, resolver, LedgerStore())

with vault.session(agent) as session:
    prompt = session.tokenize("Patient: Maria Delgado, SSN 219-09-9999, asks about her bill.")
    # Patient: [PERSON_3B90C1], SSN [SSN_A41F07], asks about her bill.

    answer = call_your_model(system=MODEL_NOTE, prompt=prompt)

    print(session.restore(answer, alice))              # a person reads it
    ok = session.approve(answer, alice)                # or approves it
    session.restore(answer, service, approvals=[ok])   # and your service acts on it`}</Code>
      <H2>What It Finds</H2>
      <ul>
        <li><strong>Built-in patterns:</strong> SSNs (including the last four digits), card numbers with their expiry dates and security codes, passport, license and national ID numbers, bank account, routing, IBAN and SWIFT codes, birth dates, tax IDs, customer and vendor numbers, case and docket numbers, medical record and health plan numbers, phone numbers, addresses, e-mail, IP addresses, passwords and keys. Checksums are used where the number has one.</li>
        <li><strong>Strict mode, on by default:</strong> also hides every long number, code and full date, even if nothing says what it is. Real documents often leave out the label. Order numbers and ordinary dates are hidden too, and come back with the answer. Prices stay visible unless you add <code>AMOUNT_PATTERNS</code>. If the model must calculate with such numbers, use <code>PatternResolver(strict=False)</code> and expect to miss more.</li>
        <li><strong>Field names, on by default:</strong> <code>ssn</code>, <code>customerName</code>, <code>vendor_tax_id</code>, and SAP names such as <code>LIFNR</code>, <code>KUNNR</code> and <code>BANKN</code> are hidden whole in JSON, XML and CSV. Use <code>session.tokenize_xml</code> and <code>session.tokenize_csv</code> for those formats</li>
        <li><strong>Your own lists:</strong> <code>KnownValuesResolver</code> for customer, vendor, employee or project names. In free text this is the surest way to hide a name.</li>
        <li><strong>Your own fields:</strong> <code>FieldRuleResolver</code> for JSON paths and XML paths.</li>
        <li><strong>A local language model:</strong> <code>LocalModelResolver</code> asks a model on your own computer, through Ollama, to find names and other values in plain sentences. It receives the real text, so addresses outside your machine are refused by default. If it fails, the prompt is not sent. In our test, <code>qwen2.5:7b</code> found all 140 people and 55 of 59 companies without any list, at about 6 seconds per document. Text can also try to talk the model out of its job, so two invented values are planted around it each time. If the model misses one, the text is checked again in smaller pieces, and a piece that still fools it is hidden whole.</li>
        <li><strong>Your own catalog:</strong> <code>ExternalOntologyResolver</code> asks a metadata service which fields are sensitive. It sends field names only.</li>
      </ul>
      <P>Patterns do not understand language. A name in the middle of a sentence, with no title or label and on no list, is usually missed. Use lists and field rules for what you already know, and see the <a href="https://www.universaltrusthub.com/tests">measured results</a>.</P>
      <H2>Let a Coding Agent Add It</H2>
      <P>The <code>trust-hub</code> Agent Skill comes with the SDK. It shows a coding agent how to find every place your app sends text to a model, route those calls through Trust Vault, and put a person in front of risky actions. Copy its folder to <code>.claude/skills/trust-hub</code> in your project, then ask your agent to keep private details out of the app&apos;s AI calls.</P>
      <P>It includes a leak test. The test runs your app against a fake model on your computer and fails if a planted value is sent:</P>
      <Code>{`python leak_test.py --plant "219-09-9999" --plant "Halden Marine" -- python app.py`}</Code>
      <H2>Who Can Restore a Value</H2>
      <Table headers={["Identity", "Hide values", "Restore values"]} rows={[
        ["AI agent or orchestrator", "Yes", "Never, whatever the policy says. Each attempt raises an alert."],
        ["Person", "Yes", "The kinds your policy allows"],
        ["Your service identity", "No", "With a person's signed approval of that exact text, once, or inside a read-only lookup your policy allows"],
      ]} />
      <P>You can require approval from two different people. A quarantined agent loses access at once, even in the middle of a streamed answer.</P>
      <H2>Let an Agent Look Things Up</H2>
      <P>An agent that only has codes can still search. Your service runs the tool with the real values and hides the result again:</P>
      <Code>{`result = session.look_up(service, "lookup_order", lookup_order, {"order_id": "[CUSTOMERID_5E1F08]"})`}</Code>
      <P>No person approves each lookup, so your policy must first allow the agent <code>vault:lookup</code> on <code>tool:lookup_order</code>. The default policy allows none. Use this only for tools that change nothing and send nothing outside. Everything else needs an approval.</P>
      <H2>What Is Kept</H2>
      <P>The token map lives in memory for one session and is never written to disk. Each hide and restore is recorded in the trust ledger with an ML-DSA signature, showing counts by kind and never a value. <code>verify_vault_audit</code> checks the chain and the signatures. Each signature covers the event, its time and everything before it.</P>
      <H2>What It Does Not Do</H2>
      <ul>
        <li>It does not stop an agent from taking a harmful action. Use runtime checks, least access and approvals for that.</li>
        <li>It does not hide what the rest of the text gives away, such as a job title only one person has.</li>
        <li>Within a session the same value has the same code, so an agent that writes a guess into the conversation could see whether the guess was right.</li>
        <li>Anyone who can read your process memory can read the values.</li>
      </ul>
    </>
  ),
  aarts: (
    <>
      <H1>AARTS Protocol</H1>
      <P>AARTS (AI Agent Runtime Safety Standard) implements a Host/Adapter/Security Engine pattern for evaluating every request at runtime against safety policies.</P>
      <H2>Key Principle: Deny-by-Default</H2>
      <P>If the Security Engine fails for any reason — crash, timeout, exception — the request is <strong>denied</strong>. This is the opposite of traditional systems that fail-open.</P>
      <H2>Protocol Flow</H2>
      <Code>{`Host (Gateway)
  → Adapter (translates to AARTS format)
    → Security Engine (evaluates policies)
      → Decision: ALLOW | DENY | MODIFY | QUARANTINE`}</Code>
      <H2>Policies</H2>
      <P>AARTS policies can restrict by entity type, required/blocked skills, anomaly score thresholds, and resource patterns. They apply equally to humans and agents.</P>
      <H2>Usage</H2>
      <Code>{`from trusthub import SecurityEngine, AARTSAdapter, AARTSPolicy
from trusthub.constants import EntityType

# Create engine with policies
engine = SecurityEngine(
    behavior_monitor=monitor,
    skill_registry=registry,
)
engine.add_policy(AARTSPolicy(
    name="block-unverified-skills",
    require_verified_skills=True,
    blocked_resources=["/admin/*"],
))

# Check a request
adapter = AARTSAdapter(engine)
response = adapter.check_request(
    identity_did="did:trusthub:acme:abc123",
    entity_type=EntityType.AGENT,
    resource="/api/payments",
    action="transfer",
    skill_ids=["abc123..."],
)
print(f"Decision: {response.decision}")  # ALLOW or DENY`}</Code>
    </>
  ),
  beacon: (
    <>
      <H1>Threat Intelligence Sharing (Beacon)</H1>
      <P>Beacon enables cross-organization real-time threat intelligence sharing via PQC-signed alerts. When one organization detects a compromised identity or malicious tool, all federation members are notified immediately.</P>
      <H2>Alert Types</H2>
      <Table headers={["Type", "Description"]} rows={[
        ["Compromised identity", "A DID has been compromised or taken over"],
        ["Malicious skill", "A tool has been identified as malicious"],
        ["Active threat", "An ongoing attack is detected"],
        ["Vulnerability disclosure", "A vulnerability affecting the trust network"],
        ["Policy violation", "A cross-org policy has been violated"],
        ["Federation breach", "A federated trust relationship has been compromised"],
      ]} />
      <H2>PQC Signatures</H2>
      <P>Every beacon is signed with the publisher&apos;s ML-DSA key. Receiving organizations verify the signature against the publisher&apos;s DID document before acting on the alert.</P>
      <H2>Usage</H2>
      <Code>{`from trusthub import BeaconPublisher, BeaconReceiver, BeaconStore
from trusthub.constants import ThreatSeverity

# Publish
publisher = BeaconPublisher(
    org_id="acme", publisher_did=admin.did,
    signer=signer, keypair=keypair,
    store=BeaconStore(),
)
beacon = publisher.publish_compromised_identity(
    subject_did="did:trusthub:acme:compromised123",
    title="Compromised agent identity",
    description="Agent DID key material leaked",
    severity=ThreatSeverity.CRITICAL,
)

# Receive
receiver = BeaconReceiver(
    org_id="globex", subscriber_did=agent.did,
    resolver=resolver, store=BeaconStore(),
)
accepted = receiver.receive(beacon)
print(f"Beacon accepted: {accepted}")`}</Code>
    </>
  ),
  "trust-agent": (
    <>
      <H1>TrustAgent API</H1>
      <P>The primary interface for creating and managing trust identities.</P>
      <H2>Constructor</H2>
      <Code>{`TrustAgent.create(
    org: str,
    entity_type: str = "agent",
    security_level: int = 3,
    capabilities: list[str] = [],
    hybrid_mode: bool = False,
    framework: str | None = None,
    resolver: DIDResolver | None = None,
    audit_path: Path | None = None,
) -> TrustAgent`}</Code>
      <H2>Properties</H2>
      <Table headers={["Property", "Type", "Description"]} rows={[
        ["did", "str", "DID string (did:trusthub:org:fingerprint)"],
        ["did_document", "TrustHubDIDDocument", "Full DID document"],
        ["public_key", "bytes", "ML-DSA public key"],
        ["security_level", "int", "NIST security level (2, 3, or 5)"],
      ]} />
      <H2>Methods</H2>
      <Table headers={["Method", "Returns", "Description"]} rows={[
        ["sign_message(data: bytes)", "SignedMessage", "Sign with ML-DSA"],
        ["verify_message(signed, peer_did)", "bool", "Verify a peer's signature"],
        ["record_trust_proof(peer_did, ...)", "LedgerEntry", "Record a trust proof"],
        ["issue_credential(subject_did, ...)", "VerifiableCredential", "Issue a credential"],
        ["get_trust_score(subject_did)", "float", "Compute trust score"],
      ]} />
    </>
  ),
  "did-resolver": (
    <>
      <H1>DIDResolver API</H1>
      <P>Resolves DID strings to DID Documents.</P>
      <H2>Methods</H2>
      <Code>{`resolver = DIDResolver()

# Register a DID document
resolver.register(agent.did_document)

# Resolve
doc = resolver.resolve("did:trusthub:acme:abc123...")

# List registered DIDs
dids = resolver.list_dids()
dids_by_org = resolver.list_dids(org="acme")`}</Code>
    </>
  ),
  "pqc-signer": (
    <>
      <H1>PQCSigner API</H1>
      <P>Low-level ML-DSA signing and verification.</P>
      <Code>{`from trusthub import PQCSigner
from trusthub.constants import MLDSALevel

signer = PQCSigner(MLDSALevel.LEVEL_3)
keypair = signer.generate_keypair()

signature = signer.sign(keypair.secret_key, b"message")
valid = signer.verify(keypair.public_key, b"message", signature)`}</Code>
    </>
  ),
  "ledger-store": (
    <>
      <H1>LedgerStore API</H1>
      <P>SQLite-backed append-only hash-chained ledger.</P>
      <Code>{`store = LedgerStore("ledger.db")

# Append
entry = store.append(entry_type, issuer_did, subject_did, payload)

# Query
entries = store.query(
    subject_did="did:...",
    entry_type=LedgerEntryType.CREDENTIAL,
    limit=50,
)

# Get by ID
entry = store.get(entry_id)`}</Code>
    </>
  ),
  "trust-scorer": (
    <>
      <H1>TrustScorer API</H1>
      <Code>{`scorer = TrustScorer(store, config=TrustScoringConfig(...))

# Compute score
score = scorer.compute_score(subject_did)

# Record score to ledger
score = scorer.record_score(subject_did)

# Get history
history = scorer.get_score_history(subject_did, limit=10)

# Cross-org scoring
score = scorer.compute_cross_org_score(subject_did, org_trust_factor=0.8)`}</Code>
    </>
  ),
  "credential-issuer": (
    <>
      <H1>CredentialIssuer API</H1>
      <Code>{`# Signs with the issuing identity's own key
issuer = admin.credential_issuer()

# Issue single credential
cred = issuer.issue(
    issuer_did, subject_did,
    credential_types=["AgentCapability"],
    claims={"capability": "tool:search"},
    ttl_seconds=86400,
)

# Batch issue
creds = issuer.batch_issue([...credential_specs])`}</Code>
    </>
  ),
  "credential-verifier": (
    <>
      <H1>CredentialVerifier API</H1>
      <Code>{`verifier = CredentialVerifier(resolver=resolver, signer=signer)

# Verify credential
is_valid = verifier.verify(credential)

# Verify a presentation: signed by its holder, and issued to that holder
result = verifier.verify_presentation(presentation)
if not result["valid"]:
    raise PermissionError(result)`}</Code>
    </>
  ),
  "policy-engine-api": (
    <>
      <H1>PolicyEngine API</H1>
      <Code>{`engine = PolicyEngine(policy_set)

# Evaluate
decision = engine.evaluate(agent_did, action="search", resource="*")
print(decision.effect)      # ALLOW, DENY, or AUDIT_ONLY
print(decision.matched_rule) # Name of matching rule`}</Code>
    </>
  ),
  "audit-logger": (
    <>
      <H1>AuditLogger API</H1>
      <Code>{`logger = AuditLogger("audit.db")

# Log an entry
logger.log(agent_did, action="sign_message", result="success",
           peer_did=peer_did, metadata={"algo": "ML-DSA-65"})

# Query
entries = logger.query(agent_did=agent_did, limit=50)

# Verify chain
from trusthub.audit.integrity import verify_audit_chain
is_valid, errors = verify_audit_chain(logger)`}</Code>
    </>
  ),
  "behavior-monitor-api": (
    <>
      <H1>BehaviorMonitor API</H1>
      <P>Runtime behavioral analysis for humans and agents.</P>
      <Code>{`from trusthub import BehaviorMonitor, BehaviorEvent
from trusthub.constants import BehaviorEventType, EntityType

monitor = BehaviorMonitor(
    window_seconds=300,        # 5-minute sliding window
    anomaly_threshold=0.7,     # anomaly score threshold
    max_events_per_window=100, # rate limit
)

# Record event (returns ThreatAlert or None)
alert = monitor.record_event(event)

# Get profile
profile = monitor.get_profile("did:trusthub:acme:abc123")

# Get alerts
alerts = monitor.get_alerts(identity_did="did:...", limit=50)

# Quarantine / unquarantine
monitor.quarantine("did:...", reason="Compromised")
monitor.unquarantine("did:...")

# Update baseline from historical data
baseline = monitor.update_baseline("did:...")

# Stats
stats = monitor.get_stats()`}</Code>
      <H2>IncidentResponder</H2>
      <Code>{`from trusthub import IncidentResponder

responder = IncidentResponder(monitor=monitor)

# Auto-respond with escalation logic
incident = responder.auto_respond(alert)

# Resolve an incident
responder.resolve_incident(
    incident.incident_id,
    notes="False positive",
    unquarantine=True,
)`}</Code>
    </>
  ),
  "skill-registry-api": (
    <>
      <H1>SkillRegistry API</H1>
      <Code>{`from trusthub import SkillRegistry, SkillDefinition, SkillHasher

registry = SkillRegistry()

# Register
fp = registry.register(definition)

# Lookup by ID
entry = registry.lookup(skill_id)

# Lookup by name (slopsquatting detection)
entries = registry.lookup_by_name("web_search")

# Verify (raises SkillTamperingError if mismatch)
fp = registry.verify_skill(definition)

# Revoke
registry.revoke(skill_id, reason="Malicious implementation")

# List all
entries = registry.list_all(include_revoked=False)`}</Code>
      <H2>SkillHasher</H2>
      <Code>{`# Compute Skill ID without registry
skill_id = SkillHasher.compute_skill_id(definition)

# Generate full fingerprint
fp = SkillHasher.fingerprint(definition)

# Verify against expected ID
is_match = SkillHasher.verify(definition, expected_id)`}</Code>
    </>
  ),
  "security-engine-api": (
    <>
      <H1>SecurityEngine API (AARTS)</H1>
      <Code>{`from trusthub import SecurityEngine, AARTSAdapter, AARTSPolicy

engine = SecurityEngine(
    behavior_monitor=monitor,
    skill_registry=registry,
)

# Add / remove policies
engine.add_policy(policy)
engine.remove_policy(policy_id)

# Evaluate (returns AARTSResponse)
response = engine.evaluate(request)
# response.decision: ALLOW | DENY | MODIFY | QUARANTINE

# List policies
policies = engine.get_policies()`}</Code>
      <H2>AARTSAdapter</H2>
      <Code>{`adapter = AARTSAdapter(engine)

# Check (returns response, doesn't raise)
response = adapter.check_request(
    identity_did, entity_type, resource, action,
    skill_ids=[], session_id=None,
)

# Enforce (raises AARTSPolicyViolationError on deny)
response = adapter.enforce(
    identity_did, entity_type, resource, action,
)`}</Code>
    </>
  ),
  "beacon-api": (
    <>
      <H1>BeaconPublisher / BeaconReceiver API</H1>
      <H2>Publisher</H2>
      <Code>{`publisher = BeaconPublisher(
    org_id, publisher_did, signer, keypair,
    store=BeaconStore(), ttl_seconds=86400,
)

# Publish specific alert types
beacon = publisher.publish_compromised_identity(subject_did, title, description)
beacon = publisher.publish_malicious_skill(skill_id, title, description)
beacon = publisher.publish_active_threat(title, description)`}</Code>
      <H2>Receiver</H2>
      <Code>{`receiver = BeaconReceiver(
    org_id, subscriber_did, resolver,
    store=BeaconStore(),
)

# Add subscription filter
receiver.add_subscription(subscription)

# Register callback
receiver.on_beacon(lambda b: print(f"Alert: {b.title}"))

# Process incoming beacon (verifies PQC signature)
accepted = receiver.receive(beacon)`}</Code>
      <H2>BeaconStore</H2>
      <Code>{`store = BeaconStore()
store.store_beacon(beacon)
beacon = store.get_beacon(beacon_id)
beacons = store.get_beacons(alert_type=..., severity=..., limit=50)
beacons = store.get_by_subject(subject_did)
stats = store.get_stats()`}</Code>
    </>
  ),
  "console-overview": (
    <>
      <H1>Console API Overview</H1>
      <P>The Console API provides RESTful management endpoints under <code>/console/</code>, served by the Trust Hub Gateway (FastAPI).</P>
      <H2>Base URL</H2>
      <Code>{`https://api.universaltrusthub.com/console/   # hosted
http://localhost:8700/console/               # your own gateway`}</Code>
      <H2>Authentication</H2>
      <P>The hosted gateway needs an API key on every request except <code>/health</code>, <code>/ready</code> and <code>/console/billing/pricing</code>. Send it as <code>Authorization: Bearer th_live_...</code> or <code>X-API-Key: th_live_...</code>. The key decides the organization, and each organization has its own separate data. Create an organization and its first key on the <a href="https://console.universaltrusthub.com/login">console sign-in page</a>. Give agents a key that can <a href="/docs/billing-endpoints">only check and report</a>.</P>
      <P>A gateway started with <code>TRUSTHUB_GATEWAY_MODE=local</code> has no sign-in. Run it only on your own machine.</P>
      <H2>Endpoint Groups</H2>
      <Table headers={["Group", "Prefix", "Description"]} rows={[
        ["Identity", "/console/identity/", "DID management"],
        ["Policy", "/console/policy/", "Rule, role, and binding CRUD"],
        ["Audit", "/console/audit/", "Audit log viewer and verification"],
        ["Ledger", "/console/ledger/", "Ledger entries, scores, proofs"],
        ["Organization", "/console/org/", "Org management and federation"],
        ["ADR", "/console/adr/", "Behavioral monitoring, alerts, quarantine"],
        ["Skill IDs", "/console/skillid/", "Skill registration and verification"],
        ["AARTS", "/console/aarts/", "Runtime safety policy management"],
        ["Beacon", "/console/beacon/", "Threat intelligence alerts"],
      ]} />
    </>
  ),
  "identity-endpoints": (
    <>
      <H1>Identity Endpoints</H1>
      <Table headers={["Method", "Path", "Description"]} rows={[
        ["GET", "/console/identity/dids", "List DIDs (filter by org, entity_type)"],
        ["POST", "/console/identity/dids", "Create new DID"],
        ["GET", "/console/identity/dids/{did}", "Get DID document"],
        ["PUT", "/console/identity/dids/{did}/deactivate", "Deactivate DID"],
        ["GET", "/console/identity/stats", "DID statistics by org"],
      ]} />
      <H2>Create DID</H2>
      <Code>{`POST /console/identity/dids
{
  "org": "acme",
  "entity_type": "agent",
  "security_level": 3,
  "capabilities": ["tool:search"]
}`}</Code>
    </>
  ),
  "policy-endpoints": (
    <>
      <H1>Policy Endpoints</H1>
      <Table headers={["Method", "Path", "Description"]} rows={[
        ["GET", "/console/policy/rules", "List all rules, and the answer when none fits"],
        ["POST", "/console/policy/rules", "Add a rule"],
        ["DELETE", "/console/policy/rules/{name}", "Remove a rule"],
        ["GET", "/console/policy/roles", "List roles"],
        ["POST", "/console/policy/roles", "Add a role"],
        ["GET", "/console/policy/bindings", "List bindings"],
        ["POST", "/console/policy/bindings", "Add binding"],
        ["POST", "/console/policy/test", "Dry-run policy evaluation"],
        ["GET", "/console/policy/export", "Export policy as JSON"],
      ]} />
      <P>Every call to <code>/console/aarts/check</code> follows these rules. Without any rules, they refuse nothing. Once you have added one, anything that no rule allows is refused, for every agent, even if you delete all rules again.</P>
      <H2>Example: production is read-only</H2>
      <Code>{`POST /console/policy/rules
{"name": "everything else", "subject": "*", "effect": "allow", "priority": 0}
{"name": "protect production", "subject": "*", "resource": "db:production*", "effect": "deny", "priority": 200}
{"name": "read production", "subject": "*", "action": "read", "resource": "db:production*", "effect": "allow", "priority": 300}`}</Code>
      <P>Send one request per rule, in this order. The rule with the highest priority that fits decides. A rule that refuses also fits other spellings, such as upper case. A rule that allows has to fit exactly.</P>
      <H2>Example: ask a person before a payment</H2>
      <Code>{`POST /console/policy/rules
{"name": "everything else", "subject": "*", "effect": "allow", "priority": 0}
{"name": "wire transfers", "subject": "*", "resource": "payment:*", "effect": "ask", "approvals": 2, "priority": 100}`}</Code>
      <P><code>approvals</code> can be 1 or 2. See <a href="/docs/aarts-endpoints">AARTS endpoints</a> for what the agent gets back.</P>
    </>
  ),
  "audit-endpoints": (
    <>
      <H1>Audit Endpoints</H1>
      <Table headers={["Method", "Path", "Description"]} rows={[
        ["GET", "/console/audit/entries", "List entries (filter by agent_did, action, result)"],
        ["GET", "/console/audit/entries/{id}", "Get entry detail with metadata"],
        ["GET", "/console/audit/verify", "Verify audit hash chain"],
        ["GET", "/console/audit/stats", "Aggregate statistics"],
        ["GET", "/console/audit/export", "Export entries as JSON"],
      ]} />
    </>
  ),
  "ledger-endpoints": (
    <>
      <H1>Ledger Endpoints</H1>
      <Table headers={["Method", "Path", "Description"]} rows={[
        ["GET", "/console/ledger/entries", "List entries (filter by type, issuer, subject)"],
        ["GET", "/console/ledger/entries/{id}", "Get entry with payload"],
        ["GET", "/console/ledger/credentials", "List credentials"],
        ["GET", "/console/ledger/delegations", "List delegations"],
        ["GET", "/console/ledger/scores/{did}", "Compute trust score"],
        ["GET", "/console/ledger/verify", "Verify ledger chain"],
        ["GET", "/console/ledger/merkle-root", "Get Merkle root hash"],
        ["GET", "/console/ledger/proof/{id}", "Generate inclusion proof"],
      ]} />
    </>
  ),
  "organization-endpoints": (
    <>
      <H1>Organization Endpoints</H1>
      <Table headers={["Method", "Path", "Description"]} rows={[
        ["GET", "/console/org", "List organizations"],
        ["GET", "/console/org/{id}/dids", "List org DIDs"],
        ["GET", "/console/org/{id}/stats", "Org statistics"],
        ["GET", "/console/org/{id}/federation", "Get federation config"],
        ["PUT", "/console/org/{id}/federation", "Set federation config"],
      ]} />
    </>
  ),
  "adr-endpoints": (
    <>
      <H1>ADR Endpoints</H1>
      <Table headers={["Method", "Path", "Description"]} rows={[
        ["GET", "/console/adr/stats", "ADR statistics (events, alerts, quarantined)"],
        ["GET", "/console/adr/alerts", "List threat alerts (filter by identity_did)"],
        ["POST", "/console/adr/events", "Report one event, or up to 100 in a batch"],
        ["GET", "/console/adr/profiles", "List monitored identities"],
        ["GET", "/console/adr/profile/{did}", "Get behavioral profile for an identity"],
        ["GET", "/console/adr/quarantine", "List quarantined identities"],
        ["POST", "/console/adr/quarantine", "Manually quarantine an identity"],
        ["DELETE", "/console/adr/quarantine/{did}", "Remove from quarantine. Add ?was_attack=true or false to say what it was"],
        ["GET", "/console/adr/slow-misuse", "The setting for slow misuse, and how many agents it has learned"],
        ["PUT", "/console/adr/slow-misuse", "Set it to off, warn or stop"],
        ["GET", "/console/adr/incidents", "List incident records"],
        ["POST", "/console/adr/incidents/{id}/resolve", "Resolve an incident"],
      ]} />
      <H2>Report Events</H2>
      <Code>{`POST /console/adr/events
{
  "identity_did": "did:trusthub:acme:abc123",
  "event_type": "data_exfiltration_attempt",
  "resource": "/payroll",
  "action": "export",
  "metadata": {"blocked_by": "mail filter"}
}`}</Code>
      <P>For a batch, send <code>{`{"events": [...]}`}</code>. Each event counts as one request toward your plan. The answer says whether the event was recorded, the incident it raised if any, and whether the identity is now quarantined. Do not put prompts, personal data or secrets in <code>metadata</code>: it is stored for 30 days.</P>
      <H2>Quarantine Identity</H2>
      <Code>{`POST /console/adr/quarantine
{
  "identity_did": "did:trusthub:acme:abc123",
  "reason": "Suspicious data exfiltration pattern"
}`}</Code>
    </>
  ),
  "skillid-endpoints": (
    <>
      <H1>Skill ID Endpoints</H1>
      <Table headers={["Method", "Path", "Description"]} rows={[
        ["GET", "/console/skillid/skills", "List registered skills"],
        ["POST", "/console/skillid/skills", "Register a new skill"],
        ["GET", "/console/skillid/skills/{id}", "Get skill by ID"],
        ["GET", "/console/skillid/skills/by-name/{name}", "Lookup by name (slopsquatting check)"],
        ["POST", "/console/skillid/skills/{id}/revoke", "Revoke a skill"],
        ["POST", "/console/skillid/skills/verify", "Verify a skill against registry"],
      ]} />
      <H2>Register Skill</H2>
      <Code>{`POST /console/skillid/skills
{
  "name": "web_search",
  "version": "1.0.0",
  "parameters": [
    {"name": "query", "type": "string", "required": true}
  ],
  "return_type": "list[dict]"
}`}</Code>
    </>
  ),
  "aarts-endpoints": (
    <>
      <H1>AARTS Endpoints</H1>
      <Table headers={["Method", "Path", "Description"]} rows={[
        ["POST", "/console/aarts/check", "Check a request through AARTS engine"],
        ["GET", "/console/aarts/approvals", "List requests that wait for a person, and the latest answers"],
        ["POST", "/console/aarts/approvals/{id}", "Approve or refuse one request: person, approve"],
        ["GET", "/console/aarts/decisions", "The signed decision record, newest first"],
        ["GET", "/console/aarts/decisions/receipt", "A signature over everything up to now, to keep elsewhere"],
        ["GET", "/console/aarts/decisions/export", "The whole record, for trusthub decisions"],
        ["GET", "/console/aarts/policies", "List runtime safety policies"],
        ["POST", "/console/aarts/policies", "Add a new AARTS policy"],
        ["DELETE", "/console/aarts/policies/{id}", "Remove a policy"],
      ]} />
      <H2>AARTS Check</H2>
      <P>The answer is <code>allow</code> only if the agent is not quarantined, your security policies pass, and your <a href="/docs/policy-endpoints">access rules</a> allow this agent this action on this resource.</P>
      <Code>{`POST /console/aarts/check
{
  "identity_did": "did:trusthub:acme:abc123",
  "entity_type": "agent",
  "resource": "/api/payments",
  "action": "transfer",
  "skill_ids": ["abc123..."]
}`}</Code>
      <H2>When a person has to approve</H2>
      <P>If the rule that decides has the effect <code>ask</code>, the answer is <code>needs_approval</code> with an <code>approval_id</code>. Put what the agent will do in <code>details</code>, such as the amount and the payee: the person sees it and approves exactly that.</P>
      <Code>{`POST /console/aarts/check
{
  "identity_did": "did:trusthub:acme:abc123",
  "entity_type": "agent",
  "resource": "payment:wire",
  "action": "send",
  "details": "Pay Halden Marine $1,200.00, invoice 1182"
}
# {"decision": "needs_approval", "approval_id": "0a27...", ...}

# After a person said yes in the console, send the same request with
#   "approval_id": "0a27..."
# {"decision": "allow", "reason": "Approved by Sam Lee", ...}`}</Code>
      <ul>
        <li>A person has one hour to decide. The agent then has 15 minutes to act, once.</li>
        <li>If the agent, action, resource or details differ, the answer is no.</li>
        <li>Act only on <code>allow</code>. Treat every other answer as no.</li>
        <li>The key that asked cannot approve. A second approval needs another key and another name. The console has no accounts for single people, so give each approver their own key.</li>
      </ul>
    </>
  ),
  "beacon-endpoints": (
    <>
      <H1>Beacon Endpoints</H1>
      <Table headers={["Method", "Path", "Description"]} rows={[
        ["GET", "/console/beacon/stats", "Beacon statistics"],
        ["GET", "/console/beacon/alerts", "List beacons (filter by type, severity, org)"],
        ["GET", "/console/beacon/alerts/{id}", "Get beacon detail"],
        ["GET", "/console/beacon/subject/{did}", "Beacons by subject identity"],
      ]} />
    </>
  ),
  "credential-exchange": (
    <>
      <H1>Credential Exchange Guide</H1>
      <P>This guide walks through the full lifecycle of W3C Verifiable Credentials in Trust Hub.</P>
      <H2>1. Setup</H2>
      <Code>{`from trusthub import CredentialVerifier, DIDResolver, TrustAgent
from trusthub.constants import MLDSALevel
from trusthub.crypto.signing import PQCSigner

resolver = DIDResolver()
admin = TrustAgent.create(org="acme", entity_type="human", resolver=resolver)
agent = TrustAgent.create(org="acme", entity_type="agent", resolver=resolver)

signer = PQCSigner(MLDSALevel.LEVEL_3)`}</Code>
      <H2>2. Issue</H2>
      <Code>{`credential = admin.credential_issuer().issue(
    issuer_did=admin.did,
    subject_did=agent.did,
    credential_types=["AgentCapability"],
    claims={"capability": "tool:search"},
)`}</Code>
      <H2>3. Present</H2>
      <Code>{`presentation = agent.present([credential])  # signed by the agent`}</Code>
      <H2>4. Verify</H2>
      <Code>{`verifier = CredentialVerifier(resolver=resolver, signer=signer)
assert verifier.verify(credential)
assert verifier.verify_presentation(presentation)["valid"]`}</Code>
      <P>A presentation is refused if its holder did not sign it, or if a credential in it was issued to someone else. It does not show when it was made, so a captured one can be shown again.</P>
    </>
  ),
  "federation-setup": (
    <>
      <H1>Federation Setup Guide</H1>
      <P>Configure cross-organization trust for multi-org deployments.</P>
      <Code>{`from trusthub import FederatedResolver, FederationConfig, DIDResolver

# Org A setup
resolver_a = DIDResolver()
federated = FederatedResolver(local_resolver=resolver_a, local_org="acme")

# Add remote org
resolver_b = DIDResolver()  # populated with globex DIDs
federated.add_remote_resolver("globex", resolver_b, FederationConfig(
    org_id="acme",
    remote_org_id="globex",
    trust_level=0.8,
    allowed_capabilities=["tool:search"],
))

# Resolve cross-org
doc = federated.resolve("did:trusthub:globex:abc123...")

# Compute cross-org trust
trust = federated.compute_cross_org_trust("globex")
print(f"Trust with globex: {trust}")`}</Code>
    </>
  ),
  "policy-management": (
    <>
      <H1>Policy Management Guide</H1>
      <Code>{`from trusthub import PolicyRule, PolicySet, PolicyEngine, Role, RoleBinding
from trusthub.constants import PolicyEffect

# Define roles
analyst = Role(name="analyst", capabilities=["search", "read"])
admin = Role(name="admin", capabilities=["*"])

# Create rules
rules = [
    PolicyRule(name="allow_analysts", subject="role:analyst",
              action="search", effect=PolicyEffect.ALLOW, priority=100),
    PolicyRule(name="deny_default", subject="*",
              effect=PolicyEffect.DENY, priority=0),
]

# Create policy set
policy = PolicySet(
    roles={"analyst": analyst, "admin": admin},
    bindings=[RoleBinding(role="analyst", subjects=[agent.did])],
    rules=rules,
)

# Evaluate
engine = PolicyEngine(policy)
decision = engine.evaluate(agent.did, action="search")
print(f"Effect: {decision.effect}")  # ALLOW`}</Code>
    </>
  ),
  "trust-scoring-guide": (
    <>
      <H1>Trust Scoring Guide</H1>
      <P>Configure and compute trust scores with custom weights, time decay, and cross-org scaling.</P>
      <Code>{`from trusthub import TrustScorer, TrustScoringConfig

# Custom configuration
config = TrustScoringConfig(
    weights={
        "verification": 0.5,
        "credential": 0.2,
        "delegation": 0.2,
        "revocation_penalty": 0.1,
    },
    time_decay_enabled=True,
    decay_half_life_days=14,      # Aggressive decay
    saturation_proofs=10,          # Need 10 proofs for max score
    saturation_credentials=5,
)

scorer = TrustScorer(store, config=config)
score = scorer.compute_score(agent.did)

# Record to ledger for history tracking
scorer.record_score(agent.did)

# Get score history
history = scorer.get_score_history(agent.did, limit=10)`}</Code>
    </>
  ),
  "gateway-deployment": (
    <>
      <H1>Gateway Deployment Guide</H1>
      <Code>{`from trusthub.gateway.server import create_gateway, run_gateway
from trusthub.gateway.config import GatewayConfig, ServiceRegistration

config = GatewayConfig(
    host="0.0.0.0",
    port=8700,
    security_level=3,
    rate_limit_rpm=120,
    upstream_services={
        "payment_api": ServiceRegistration(
            name="payment_api",
            url="http://internal:8080",
        ),
    },
)

# Run
run_gateway(config)`}</Code>
      <H2>CORS for Frontend</H2>
      <Code>{`# Use start-gateway.py wrapper:
# uvicorn start-gateway:app --port 8700 --reload`}</Code>
    </>
  ),
  "langchain-integration": (
    <>
      <H1>LangChain Integration</H1>
      <Code>{`from trusthub import TrustAgent
from trusthub.integrations.langchain import TrustHubCallbackHandler

agent = TrustAgent.create(org="acme", entity_type="agent", framework="langchain")
handler = TrustHubCallbackHandler(agent)

# Attach to any LangChain chain
chain.invoke({"input": "query"}, config={"callbacks": [handler]})
# All tool calls are signed and audit-logged`}</Code>
    </>
  ),
  "claude-integration": (
    <>
      <H1>Claude SDK Integration</H1>
      <Code>{`from trusthub import TrustAgent
from trusthub.integrations.claude_sdk import TrustHubToolWrapper

agent = TrustAgent.create(org="acme", entity_type="agent", framework="claude_sdk")
wrapper = TrustHubToolWrapper(agent)

@wrapper.wrap_tool("payment_api")
def process_payment(amount: float) -> dict:
    return {"status": "ok", "amount": amount}

# Tool call is signed with PQC key and logged to audit chain
process_payment(1000.0)`}</Code>
    </>
  ),
  "cli-overview": (
    <>
      <H1>CLI Reference</H1>
      <P>The <code>trusthub</code> CLI provides command-line access to all SDK features.</P>
      <Code>{`trusthub --help`}</Code>
      <H2>Command Groups</H2>
      <Table headers={["Command", "Description"]} rows={[
        ["trusthub did", "DID generation, listing, export"],
        ["trusthub sign", "Message signing"],
        ["trusthub audit", "Audit log viewing and verification"],
        ["trusthub ledger", "Ledger entries, scores, proofs"],
        ["trusthub credential", "W3C credential issuance and verification"],
        ["trusthub federation", "Federation configuration and trust"],
        ["trusthub console", "Console API management (requires gateway)"],
        ["trusthub mcp", "Secure MCP transport testing"],
        ["trusthub key", "Key management"],
      ]} />
    </>
  ),
  "cli-identity": (
    <>
      <H1>trusthub did</H1>
      <Code>{`# Generate new DID
trusthub did generate --org acme --type agent --level 3

# List DIDs
trusthub did list --org acme --format table

# Show DID document
trusthub did show did:trusthub:acme:abc123...

# Export to file
trusthub did export did:trusthub:acme:abc123...`}</Code>
    </>
  ),
  "cli-sign": (
    <>
      <H1>trusthub sign</H1>
      <P>Sign messages and files with your TrustAgent ML-DSA identity. Produces post-quantum signatures that include the signer DID, algorithm, and key fingerprint.</P>
      <H2>Commands</H2>
      <Table headers={["Command", "Description"]} rows={[
        ["trusthub sign message", "Sign a text message or file with an agent identity"],
      ]} />
      <H2>Usage</H2>
      <Code>{`# Sign inline text
trusthub sign message --text "hello world"

# Sign a file
trusthub sign message --input message.txt`}</Code>
      <H2>Options</H2>
      <Table headers={["Option", "Description"]} rows={[
        ["--text", "Text string to sign"],
        ["--input", "Path to file to sign"],
      ]} />
      <H2>Output</H2>
      <P>On success the CLI prints the signer DID, algorithm (ML-DSA-65), key fingerprint, and signature length in bytes.</P>
      <Code>{`Message signed successfully!
  DID:         did:trusthub:cli-user:abc123...
  Algorithm:   ML-DSA-65
  Fingerprint: 3a9f...
  Sig length:  3309 bytes`}</Code>
    </>
  ),
  "cli-audit": (
    <>
      <H1>trusthub audit</H1>
      <P>View, verify, and export the tamper-evident audit log. Every SDK action is recorded with a chained hash so you can detect unauthorized modifications.</P>
      <H2>Commands</H2>
      <Table headers={["Command", "Description"]} rows={[
        ["trusthub audit show", "Display recent audit entries in a table"],
        ["trusthub audit verify", "Verify the integrity of the entire audit hash chain"],
        ["trusthub audit export", "Export the audit log to a JSON or CSV file"],
      ]} />
      <H2>Usage</H2>
      <Code>{`# Show last 20 entries (default)
trusthub audit show

# Filter by agent DID and limit
trusthub audit show --did did:trusthub:acme:abc... --last 50

# Verify the full audit chain
trusthub audit verify

# Export to JSON
trusthub audit export --format json --output audit_export.json

# Export to CSV
trusthub audit export --format csv --output audit_export.csv`}</Code>
      <H2>Options</H2>
      <Table headers={["Option", "Applies To", "Description"]} rows={[
        ["--did", "show", "Filter entries by agent DID"],
        ["--last", "show", "Number of recent entries to display (default 20)"],
        ["--format", "export", "Output format: json or csv (default json)"],
        ["--output", "export", "Output file path (default audit_export.json)"],
      ]} />
      <H2>Verify Output</H2>
      <P>The verify command checks every hash link in the audit chain and reports whether tampering is detected.</P>
      <Code>{`Audit chain verified!
  Entries: 142
  Status:  All hashes valid, no tampering detected`}</Code>
    </>
  ),
  "cli-ledger": (
    <>
      <H1>trusthub ledger</H1>
      <P>Query the append-only trust ledger, verify its hash chain, compute trust scores, and generate Merkle inclusion proofs for individual entries.</P>
      <H2>Commands</H2>
      <Table headers={["Command", "Description"]} rows={[
        ["trusthub ledger list", "List ledger entries with optional type filter"],
        ["trusthub ledger verify", "Verify the ledger hash chain integrity"],
        ["trusthub ledger score", "Compute and display the trust score for a DID"],
        ["trusthub ledger proof", "Generate a Merkle inclusion proof for an entry"],
      ]} />
      <H2>Usage</H2>
      <Code>{`# List all entries (default limit 20)
trusthub ledger list

# Filter by entry type
trusthub ledger list --type TRUST_PROOF --limit 50

# Verify the full chain
trusthub ledger verify

# Compute trust score for a DID
trusthub ledger score did:trusthub:acme:abc123...

# Generate Merkle inclusion proof
trusthub ledger proof entry-id-here`}</Code>
      <H2>Options</H2>
      <Table headers={["Option", "Applies To", "Description"]} rows={[
        ["--type", "list", "Filter by entry type (e.g. TRUST_PROOF, CREDENTIAL_ISSUED)"],
        ["--limit", "list", "Maximum entries to display (default 20)"],
      ]} />
      <H2>Trust Score Output</H2>
      <P>The score command shows the composite trust score and its individual components computed from ledger entries.</P>
      <Code>{`Trust Score for did:trusthub:acme:abc123...
  Score: 0.8542
  identity_verification: 0.9000
  credential_history: 0.8200
  interaction_frequency: 0.8425
  Based on 37 ledger entries`}</Code>
      <H2>Merkle Proof Output</H2>
      <P>The proof command generates a cryptographic inclusion proof that can be independently verified.</P>
      <Code>{`Merkle Proof
  Leaf hash:  a3f9c1...
  Root hash:  7b2e4d...
  Leaf index: 12
  Tree size:  64
  Proof path: 6 hashes`}</Code>
    </>
  ),
  "cli-credentials": (
    <>
      <H1>trusthub credential</H1>
      <P>Issue, verify, and list W3C Verifiable Credentials signed with post-quantum ML-DSA proofs. Credentials bind an issuer DID to claims about a subject DID.</P>
      <H2>Commands</H2>
      <Table headers={["Command", "Description"]} rows={[
        ["trusthub credential issue", "Issue a new W3C Verifiable Credential"],
        ["trusthub credential verify", "Verify a credential from a JSON file"],
        ["trusthub credential list", "List credentials (requires running gateway)"],
      ]} />
      <H2>Usage</H2>
      <Code>{`# Issue a credential with default type (AgentCapability)
trusthub credential issue --issuer-org acme --subject-org acme

# Issue with custom type and claims
trusthub credential issue \\
  --issuer-org acme \\
  --subject-org globex \\
  --credential-type DataAccess \\
  --claims '{"scope": "read", "dataset": "customer-records"}'

# Verify a credential file
trusthub credential verify credential.json

# List credentials (requires gateway)
trusthub credential list --holder-did did:trusthub:acme:abc...`}</Code>
      <H2>Options</H2>
      <Table headers={["Option", "Applies To", "Description"]} rows={[
        ["--issuer-org", "issue", "Organization ID of the credential issuer (required)"],
        ["--subject-org", "issue", "Organization ID of the credential subject (required)"],
        ["--credential-type", "issue", "Credential type (default AgentCapability)"],
        ["--claims", "issue", "JSON string of claims to include"],
        ["--audit-path", "issue", "Path to audit database (default audit.db)"],
        ["--holder-did", "list", "Filter credentials by holder DID"],
      ]} />
      <H2>Issue Output</H2>
      <Code>{`Credential issued: urn:uuid:7f3a...
  Issuer:  did:trusthub:acme:def456...
  Subject: did:trusthub:acme:abc123...
  Type:    VerifiableCredential, AgentCapability`}</Code>
    </>
  ),
  "cli-federation": (
    <>
      <H1>trusthub federation</H1>
      <P>Manage cross-organization federation trust. View configuration, check trust levels with remote organizations, and resolve DIDs through the federated gateway resolver.</P>
      <H2>Commands</H2>
      <Table headers={["Command", "Description"]} rows={[
        ["trusthub federation config", "Show current federation configuration"],
        ["trusthub federation trust", "Check trust level with a federated organization"],
        ["trusthub federation resolve", "Resolve a DID through the federated resolver"],
      ]} />
      <H2>Usage</H2>
      <Code>{`# Show federation config
trusthub federation config

# Check trust with a remote org
trusthub federation trust globex

# Check trust via custom gateway URL
trusthub federation trust globex --url http://gateway.example.com:8000

# Resolve a DID across federation
trusthub federation resolve did:trusthub:globex:abc123...

# Resolve via custom gateway
trusthub federation resolve did:trusthub:globex:abc123... --url http://gateway.example.com:8000`}</Code>
      <H2>Options</H2>
      <Table headers={["Option", "Applies To", "Description"]} rows={[
        ["--url", "trust, resolve", "Gateway URL (default http://localhost:8000)"],
      ]} />
      <H2>Trust Output</H2>
      <P>The trust command queries the gateway for organization statistics.</P>
      <Code>{`Organization: globex
  DIDs:        12
  Credentials: 8
  Delegations: 3`}</Code>
    </>
  ),
  "cli-console": (
    <>
      <H1>trusthub console</H1>
      <P>Manage Trust Hub through the gateway console API. Provides subcommands for identity, policy, audit, and ledger management. Requires a running Trust Hub Gateway (default http://localhost:8000).</P>
      <H2>Subcommand Groups</H2>
      <Table headers={["Group", "Description"]} rows={[
        ["trusthub console identity", "Manage DIDs via the console API"],
        ["trusthub console policy", "Manage authorization policy rules"],
        ["trusthub console audit", "View and verify the audit log"],
        ["trusthub console ledger", "View ledger entries, scores, and verify chain"],
      ]} />
      <H2>Identity Commands</H2>
      <Code>{`# List all registered DIDs
trusthub console identity list

# Create a new DID
trusthub console identity create acme --entity-type agent

# Show identity statistics
trusthub console identity stats`}</Code>
      <H2>Policy Commands</H2>
      <Code>{`# List policy rules
trusthub console policy list

# Add a new rule
trusthub console policy add allow-read --subject "did:trusthub:acme:*" --effect allow --priority 10

# Test a policy decision
trusthub console policy test did:trusthub:acme:abc... --action tool_call --resource "*"

# Export policy config
trusthub console policy export --output policy_backup.json`}</Code>
      <H2>Audit Commands</H2>
      <Code>{`# List recent audit entries
trusthub console audit list --limit 50

# Verify audit chain via gateway
trusthub console audit verify`}</Code>
      <H2>Ledger Commands</H2>
      <Code>{`# List ledger entries
trusthub console ledger list --limit 50

# Get trust score for a DID
trusthub console ledger score did:trusthub:acme:abc123...

# Verify ledger chain via gateway
trusthub console ledger verify`}</Code>
      <H2>Common Options</H2>
      <Table headers={["Option", "Description"]} rows={[
        ["--url", "Gateway URL (default http://localhost:8000). Applies to all console commands."],
      ]} />
    </>
  ),
  "architecture-overview": (
    <>
      <H1>Architecture Overview</H1>
      <Code>{`TrustAgent (public API)
├── crypto/        ML-DSA signing, ML-KEM key exchange, AES-256-GCM, HKDF
├── identity/      DID generation, documents, registry, resolver
├── keystore/      Encrypted-at-rest key storage
├── transport/     PQuAKE handshake protocol, secure sessions
├── audit/         Hash-chained, tamper-evident logging
├── policy/        Rule-based RBAC policy engine
├── ledger/        Hash-chained trust ledger with Merkle proofs
├── credentials/   W3C Verifiable Credential exchange
├── federation/    Cross-organization trust resolution
├── gateway/       FastAPI sidecar with middleware pipeline
│   └── routes/console/  Management API endpoints
├── adr/           Behavioral monitoring, anomaly detection, incident response
├── skillid/       Content-addressable tool fingerprinting, registry
├── vault/         Sensitive-value tokenizing, approvals and signed vault events
├── aarts/         Runtime safety standard (Host/Adapter/Security Engine)
├── beacon/        PQC-signed cross-org threat intelligence sharing
├── integrations/  LangChain, Claude SDK, AutoGen, CrewAI
└── cli/           Typer-based command line interface`}</Code>
      <P>The architecture is layered: crypto primitives at the bottom, identity built on crypto, ledger built on identity, and the gateway/console providing the HTTP API surface.</P>
    </>
  ),
  "security-model": (
    <>
      <H1>Security Model</H1>
      <H2>Cryptographic Foundations</H2>
      <ul>
        <li><strong>Signing:</strong> ML-DSA (FIPS 204) — lattice-based</li>
        <li><strong>Key Exchange:</strong> ML-KEM (FIPS 203) — lattice-based encapsulation</li>
        <li><strong>Symmetric:</strong> AES-256-GCM — authenticated encryption</li>
        <li><strong>KDF:</strong> HKDF-SHA256 — key derivation from shared secrets</li>
        <li><strong>Hash:</strong> SHA3-256 — hash chains and Merkle trees</li>
      </ul>
      <H2>Current Limits</H2>
      <P>ML-DSA and ML-KEM run in OpenSSL, through the <code>cryptography</code> package. That build is not a FIPS 140-3 validated module, and Trust Hub has not had an outside security audit. An image for your own servers <a href="/docs/pqc-cryptography">uses a validated module</a> for signatures, key exchange and hashes.</P>
      <P>On the self-hosted gateway's proxy, an agent's signature covers the message body but not the service, path or time. Someone who captures a signed request could send it again. Keep the proxy on a private network with TLS until this is fixed.</P>
      <P>Runtime checks work only where your software asks for them. An agent that can reach a system without going through a check is not controlled by Trust Hub, so give agents the least access they need as well.</P>
      <H2>Tamper Evidence</H2>
      <P>Both the audit log and trust ledger use SHA3-256 hash chains. Each entry includes the hash of the previous entry. An edit shows unless every later hash is recomputed too, which someone who can write to the file could do. To catch that, keep the latest hash or the Merkle root somewhere else and compare. The <a href="/docs/audit-chain">decision record</a> is signed as well.</P>
      <P>Trust Vault events go further. Each one is signed together with everything before it, so recomputing the hashes does not hide an edit, a move or a missing entry. Cutting off the newest entries still shows only against a copy of the root.</P>
      <H2>Key Storage</H2>
      <P>Private keys are encrypted at rest using AES-256-GCM with a key derived from the system keyring or a passphrase via HKDF.</P>
    </>
  ),
  "data-model": (
    <>
      <H1>Data Model</H1>
      <H2>Core Entities</H2>
      <Table headers={["Entity", "Storage", "Description"]} rows={[
        ["DID Document", "In-memory registry", "W3C DID Document with PQC verification methods"],
        ["Audit Entry", "SQLite (hash-chained)", "Action log that shows edits"],
        ["Ledger Entry", "SQLite (hash-chained)", "Trust proof, credential, delegation, revocation, score"],
        ["Trust Score", "Computed + recorded", "Weighted score with components"],
        ["Merkle Tree", "Computed from ledger", "SHA3-256 inclusion proofs"],
        ["Key Metadata", "SQLite (encrypted)", "Key info without secrets"],
        ["Policy Set", "YAML or SQLite", "Rules, roles, bindings"],
        ["Behavior Event", "SQLite (ADR)", "Behavioral event for anomaly detection"],
        ["Threat Alert", "SQLite (ADR)", "Detected threat with severity and action"],
        ["Behavior Profile", "Rebuilt from SQLite", "Behavioral baseline and anomaly score"],
        ["Incident", "SQLite (ADR)", "Response to a detected threat, open or resolved"],
        ["Vault token map", "In-memory only", "Tokens and the values behind them, for one session"],
        ["Skill Fingerprint", "SQLite", "Content-addressable tool/skill hash"],
        ["AARTS Policy", "In-memory", "Runtime safety policy (deny-by-default)"],
        ["Threat Beacon", "SQLite", "PQC-signed cross-org threat intelligence alert"],
        ["Property Credential", "SQLite (RWA)", "PQC-signed property ownership credential"],
        ["Governance Record", "SQLite (RWA)", "Cross-border compliance proof and transfer record"],
        ["Jurisdiction Config", "SQLite (RWA)", "Registered jurisdiction with regulatory framework"],
      ]} />
    </>
  ),
  "rwa-governance": (
    <>
      <H1>RWA Tokenization Governance</H1>
      <P>Trust Hub provides cross-border governance for tokenized real-world assets (RWAs). The RWA module bridges the gap between on-chain tokenization and off-chain regulatory compliance across multiple jurisdictions.</P>
      <H2>The Problem: 5 Governance Gaps</H2>
      <P>Existing tokenization platforms leave critical governance gaps when assets move across borders:</P>
      <Table headers={["Gap", "Description"]} rows={[
        ["1. Jurisdiction Mismatch", "Token created under one regulatory framework may not be recognized in another"],
        ["2. Credential Portability", "Property ownership credentials lack cross-border verifiability"],
        ["3. Attestation Fragmentation", "Regulatory attestations from different bodies are siloed and incompatible"],
        ["4. Compliance Proof Absence", "No unified mechanism to prove compliance across multiple jurisdictions simultaneously"],
        ["5. Governance Chain Breaks", "Transfer history loses regulatory context when assets cross borders"],
      ]} />
      <H2>Key Concepts</H2>
      <H3>Jurisdiction Registry</H3>
      <P>A registry of jurisdictions with their regulatory bodies, legal frameworks, and recognized credential types. Jurisdictions can establish bilateral trust relationships to enable cross-border transfers.</P>
      <H3>Property Credentials</H3>
      <P>PQC-signed W3C Verifiable Credentials that attest to property ownership, valuation, encumbrances, and regulatory status within a specific jurisdiction.</P>
      <H3>Regulatory Attestations</H3>
      <P>Signed statements from recognized regulatory bodies confirming that an asset or entity meets specific compliance requirements (KYC/AML, zoning, tax status, etc.).</P>
      <H3>Compliance Proofs</H3>
      <P>Cryptographic proofs that an asset satisfies the regulatory requirements of both the source and target jurisdictions for a given transfer. These are generated by the ComplianceEngine during transfer evaluation.</P>
      <H3>Multi-Jurisdictional Policy Evaluation</H3>
      <P>The ComplianceEngine evaluates transfer requests against the policies of all involved jurisdictions simultaneously, producing a single pass/fail decision with detailed reasoning.</P>
      <H3>Governance Chain</H3>
      <P>An append-only, hash-chained record of all governance events (credential issuance, attestations, tokenization, transfers, compliance proofs) providing a complete audit trail for any tokenized asset.</P>
      <H2>End-to-End Flow: Nairobi to Abu Dhabi</H2>
      <P>Consider a commercial property in Nairobi being tokenized and a fraction transferred to an investor in Abu Dhabi (ADGM):</P>
      <ol>
        <li><strong>Register Jurisdictions</strong> — Kenya (CMA) and Abu Dhabi ADGM (FSRA) are registered with their regulatory frameworks</li>
        <li><strong>Establish Trust</strong> — Bilateral trust is established between KE and AE-AZ jurisdictions</li>
        <li><strong>Issue Property Credential</strong> — A PQC-signed credential attests to the property ownership, valuation, and title status under Kenyan law</li>
        <li><strong>Submit Attestations</strong> — CMA provides regulatory attestation (KYC/AML cleared, no encumbrances); FSRA provides investor qualification attestation</li>
        <li><strong>Tokenize</strong> — The property is tokenized into ERC-3643 compliant tokens with governance metadata embedded</li>
        <li><strong>Request Transfer</strong> — A cross-border transfer request triggers multi-jurisdictional compliance evaluation</li>
        <li><strong>Compliance Proof</strong> — The ComplianceEngine generates a cryptographic proof that both KE and AE-AZ requirements are satisfied</li>
        <li><strong>Execute &amp; Record</strong> — Transfer executes and the governance chain records the complete provenance</li>
      </ol>
      <H2>Usage Example</H2>
      <Code>{`from trusthub.rwa import TokenizationGovernor
from trusthub.crypto.signing import PQCSigner
from trusthub.constants import MLDSALevel

signer = PQCSigner(MLDSALevel.LEVEL_3)
keypair = signer.generate_keypair()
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

# Establish bilateral trust
governor.registry.establish_trust(source="KE", target="AE-AZ")

# Issue property credential
credential = governor.issue_property_credential(
    jurisdiction="KE",
    owner_did="did:trusthub:acme:owner123",
    property_data={
        "address": "Westlands, Nairobi",
        "type": "commercial",
        "value_usd": 250_000,
        "title_deed": "LR-2024-00451",
    },
)

# Submit regulatory attestation
governor.submit_attestation(
    jurisdiction="KE",
    credential_id=credential.id,
    attestation_type="regulatory_clearance",
    body="Capital Markets Authority",
    claims={"kyc": "passed", "aml": "cleared", "encumbrances": "none"},
)

# Tokenize the asset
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
    recipient_did="did:trusthub:globex:investor456",
)
print(f"Transfer: {transfer.status}")
print(f"Proof: {transfer.proof_id}")

# Verify full governance chain
chain_valid = governor.verify_governance_chain()
print(f"Governance chain valid: {chain_valid}")`}</Code>
      <H2>Pricing</H2>
      <P>RWA Governance is a paid module with a 14-day free trial. See <a href="https://www.universaltrusthub.com/#pricing">pricing</a> for tier details.</P>
    </>
  ),
  "tokenization-governor-api": (
    <>
      <H1>TokenizationGovernor API</H1>
      <P>The <code>TokenizationGovernor</code> is the primary entry point for all RWA tokenization governance operations. It coordinates the jurisdiction registry, compliance engine, credential issuance, and governance chain.</P>
      <H2>Initialization</H2>
      <Code>{`from trusthub.rwa import TokenizationGovernor
from trusthub.crypto.signing import PQCSigner
from trusthub.constants import MLDSALevel
from trusthub import LedgerStore

signer = PQCSigner(MLDSALevel.LEVEL_3)
keypair = signer.generate_keypair()
ledger = LedgerStore("ledger.db")

governor = TokenizationGovernor(signer=signer, ledger=ledger)`}</Code>
      <H2>Jurisdiction Registry</H2>
      <Code>{`# Register a jurisdiction
governor.registry.register({
    "jurisdiction_id": "KE",
    "name": "Kenya",
    "regulatory_body": "Capital Markets Authority",
    "frameworks": ["Capital Markets Act"],
    "credential_types": ["PropertyOwnership", "RegulatoryAttestation"],
    "transfer_requirements": ["kyc", "aml", "title_verification"],
})

# Establish bilateral trust between jurisdictions
governor.registry.establish_trust(source="KE", target="AE-AZ")

# List registered jurisdictions
jurisdictions = governor.registry.list_jurisdictions()

# Get jurisdiction details
jurisdiction = governor.registry.get("KE")

# Check trust relationship
is_trusted = governor.registry.is_trusted(source="KE", target="AE-AZ")`}</Code>
      <H2>Property Credentials</H2>
      <Code>{`# Issue a property credential (PQC-signed)
credential = governor.issue_property_credential(
    jurisdiction="KE",
    owner_did="did:trusthub:acme:owner123",
    property_data={
        "address": "Westlands, Nairobi",
        "type": "commercial",
        "value_usd": 250_000,
        "title_deed": "LR-2024-00451",
    },
)
# Returns: PropertyCredential with .id, .jurisdiction, .owner_did, .claims, .signature`}</Code>
      <H2>Regulatory Attestations</H2>
      <Code>{`# Submit an attestation from a regulatory body
attestation = governor.submit_attestation(
    jurisdiction="KE",
    credential_id=credential.id,
    attestation_type="regulatory_clearance",
    body="Capital Markets Authority",
    claims={"kyc": "passed", "aml": "cleared", "encumbrances": "none"},
)
# Returns: Attestation with .id, .jurisdiction, .credential_id, .body, .claims`}</Code>
      <H2>Tokenization</H2>
      <Code>{`# Tokenize an asset
result = governor.tokenize(
    credential_id=credential.id,
    token_standard="ERC-3643",     # or "ERC-1400", "ERC-3525"
    partitions=4,                   # number of fractional tokens
    metadata={"chain": "polygon"},  # optional metadata
)
# Returns: TokenizationResult with .token_id, .credential_id, .partitions, .standard`}</Code>
      <H2>Cross-Border Transfers</H2>
      <Code>{`# Request a cross-border transfer (triggers compliance evaluation)
transfer = governor.request_transfer(
    token_id=result.token_id,
    from_jurisdiction="KE",
    to_jurisdiction="AE-AZ",
    recipient_did="did:trusthub:globex:investor456",
    amount=1,                       # number of partitions to transfer
)
# Returns: TransferResult with .transfer_id, .status, .proof_id, .compliance_details

# Status is one of: "approved", "denied", "pending_attestation"
# If approved, .proof_id points to the compliance proof`}</Code>
      <H2>Compliance Proofs</H2>
      <Code>{`# Retrieve a compliance proof by ID
proof = governor.get_compliance_proof(proof_id=transfer.proof_id)
# Returns: ComplianceProof with .proof_id, .jurisdictions, .requirements, .result, .signature

# proof.requirements: list of evaluated requirements per jurisdiction
# proof.result: "pass" or "fail"
# proof.signature: PQC signature over the proof payload`}</Code>
      <H2>Governance Chain Verification</H2>
      <Code>{`# Verify the full governance chain integrity (hash-chain + signatures)
is_valid = governor.verify_governance_chain()
# Returns: bool

# Get governance history for a specific asset
history = governor.get_asset_history(token_id=result.token_id)
# Returns: list of GovernanceEvent entries`}</Code>
      <H2>Supporting Classes</H2>
      <H3>JurisdictionRegistry</H3>
      <Code>{`from trusthub.rwa import JurisdictionRegistry

registry = JurisdictionRegistry()
registry.register(config)
registry.establish_trust(source, target)
registry.revoke_trust(source, target)
jurisdictions = registry.list_jurisdictions()
jurisdiction = registry.get(jurisdiction_id)
is_trusted = registry.is_trusted(source, target)`}</Code>
      <H3>ComplianceEngine</H3>
      <Code>{`from trusthub.rwa import ComplianceEngine

engine = ComplianceEngine(registry=registry, signer=signer)

# Evaluate a transfer against multi-jurisdictional policies
evaluation = engine.evaluate_transfer(
    from_jurisdiction="KE",
    to_jurisdiction="AE-AZ",
    credential=credential,
    attestations=attestations,
)
# evaluation.decision: "approved" | "denied"
# evaluation.proof: ComplianceProof (if approved)
# evaluation.missing_requirements: list (if denied)`}</Code>
      <H3>RWAStore</H3>
      <Code>{`from trusthub.rwa import RWAStore

store = RWAStore("rwa.db")
store.store_credential(credential)
store.store_attestation(attestation)
store.store_token(token_result)
store.store_transfer(transfer)
store.store_proof(proof)

# Query
credentials = store.get_credentials(jurisdiction="KE")
tokens = store.get_tokens(credential_id=credential.id)
transfers = store.get_transfers(token_id=token_id, status="approved")
history = store.get_governance_chain(token_id=token_id)`}</Code>
    </>
  ),
  "rwa-endpoints": (
    <>
      <H1>RWA Endpoints</H1>
      <P>The RWA Console API provides 22 endpoints for managing cross-border tokenized asset governance. All endpoints are under <code>/console/rwa/</code>.</P>
      <H2>Jurisdiction Management</H2>
      <Table headers={["Method", "Path", "Description"]} rows={[
        ["GET", "/console/rwa/jurisdictions", "List registered jurisdictions"],
        ["POST", "/console/rwa/jurisdictions", "Register a new jurisdiction"],
        ["GET", "/console/rwa/jurisdictions/{id}", "Get jurisdiction details"],
        ["PUT", "/console/rwa/jurisdictions/{id}", "Update jurisdiction configuration"],
        ["DELETE", "/console/rwa/jurisdictions/{id}", "Remove a jurisdiction"],
        ["POST", "/console/rwa/jurisdictions/trust", "Establish trust between two jurisdictions"],
        ["DELETE", "/console/rwa/jurisdictions/trust", "Revoke trust between two jurisdictions"],
      ]} />
      <H2>Property Credentials</H2>
      <Table headers={["Method", "Path", "Description"]} rows={[
        ["GET", "/console/rwa/credentials", "List property credentials (filter by jurisdiction, owner)"],
        ["POST", "/console/rwa/credentials", "Issue a new property credential"],
        ["GET", "/console/rwa/credentials/{id}", "Get credential details"],
        ["POST", "/console/rwa/credentials/{id}/revoke", "Revoke a property credential"],
      ]} />
      <H2>Attestations</H2>
      <Table headers={["Method", "Path", "Description"]} rows={[
        ["GET", "/console/rwa/attestations", "List attestations (filter by jurisdiction, credential)"],
        ["POST", "/console/rwa/attestations", "Submit a regulatory attestation"],
        ["GET", "/console/rwa/attestations/{id}", "Get attestation details"],
      ]} />
      <H2>Tokenization &amp; Transfers</H2>
      <Table headers={["Method", "Path", "Description"]} rows={[
        ["POST", "/console/rwa/tokenize", "Tokenize a credentialed asset"],
        ["GET", "/console/rwa/tokens", "List tokenized assets"],
        ["GET", "/console/rwa/tokens/{id}", "Get token details and governance history"],
        ["POST", "/console/rwa/transfers", "Request a cross-border transfer"],
        ["GET", "/console/rwa/transfers", "List transfers (filter by token, status, jurisdiction)"],
        ["GET", "/console/rwa/transfers/{id}", "Get transfer details with compliance proof"],
        ["GET", "/console/rwa/proofs/{id}", "Get compliance proof by ID"],
      ]} />
      <H2>Register Jurisdiction</H2>
      <Code>{`POST /console/rwa/jurisdictions
{
  "jurisdiction_id": "KE",
  "name": "Kenya",
  "regulatory_body": "Capital Markets Authority",
  "frameworks": ["Capital Markets Act"],
  "credential_types": ["PropertyOwnership", "RegulatoryAttestation"],
  "transfer_requirements": ["kyc", "aml", "title_verification"]
}`}</Code>
      <H2>Issue Property Credential</H2>
      <Code>{`POST /console/rwa/credentials
{
  "jurisdiction": "KE",
  "owner_did": "did:trusthub:acme:owner123",
  "property_data": {
    "address": "Westlands, Nairobi",
    "type": "commercial",
    "value_usd": 250000,
    "title_deed": "LR-2024-00451"
  }
}`}</Code>
      <H2>Request Cross-Border Transfer</H2>
      <Code>{`POST /console/rwa/transfers
{
  "token_id": "tok_abc123",
  "from_jurisdiction": "KE",
  "to_jurisdiction": "AE-AZ",
  "recipient_did": "did:trusthub:globex:investor456",
  "amount": 1
}

# Response (approved):
{
  "transfer_id": "txfr_def456",
  "status": "approved",
  "proof_id": "proof_ghi789",
  "compliance_details": {
    "source_requirements": ["kyc", "aml", "title_verification"],
    "target_requirements": ["investor_qualification", "aml"],
    "all_satisfied": true
  }
}`}</Code>
      <H2>Pricing Note</H2>
      <P>RWA endpoints require a paid tier or active trial. New organizations receive a 14-day free trial with full access. After the trial, access requires a Pro or Enterprise subscription. See billing endpoints at <code>/console/billing/</code> for tier management.</P>
    </>
  ),
  "billing-endpoints": (
    <>
      <H1>Billing Endpoints</H1>
      <P>The billing API manages API keys, subscriptions, usage metering, and pricing tiers. All endpoints are prefixed with <code>/console/billing</code>.</P>
      <Table headers={["Method", "Path", "Description"]} rows={[
        ["POST", "/console/billing/keys", "Create a new API key"],
        ["GET", "/console/billing/keys", "List API keys for an organization"],
        ["DELETE", "/console/billing/keys/{key_id}", "Revoke an API key"],
        ["GET", "/console/billing/subscription/{org_id}", "Get subscription status"],
        ["GET", "/console/billing/session", "Get the signed-in organization and its plan"],
        ["POST", "/console/billing/subscription", "Update subscription tier (service only)"],
        ["GET", "/console/billing/usage/{org_id}", "Get usage data"],
        ["GET", "/console/billing/pricing", "Get pricing tiers and limits"],
        ["GET", "/console/billing/stats", "Get billing overview stats (service only)"],
      ]} />

      <H2>Create API Key</H2>
      <P>Generate a new API key for an organization. The raw key is returned only once and must be stored securely. Keys use the format <code>th_live_&#123;secret&#125;</code>.</P>
      <Code>{`POST /console/billing/keys
{
  "org_id": "acme",
  "name": "Production Key",
  "start_trial": true
}

# Response:
{
  "api_key": "th_live_aBcDeFgH...",
  "key_id": "key_abc123",
  "key_prefix": "th_live_aBcDeFgH...",
  "org_id": "acme",
  "tier": "pro",
  "name": "Production Key",
  "created_at": "2026-03-16T00:00:00+00:00",
  "trial_ends_at": "2026-03-30T00:00:00+00:00",
  "warning": "Store this API key securely — it cannot be retrieved again."
}`}</Code>

      <H2>List API Keys</H2>
      <P>List all API keys for an organization. Keys are returned masked (prefix only).</P>
      <Code>{`GET /console/billing/keys?org_id=acme

# Response:
{
  "keys": [
    {
      "key_id": "key_abc123",
      "key_prefix": "th_live_aBcDeFgH...",
      "org_id": "acme",
      "tier": "pro",
      "name": "Production Key",
      "created_at": "2026-03-16T00:00:00+00:00",
      "last_used_at": "2026-03-16T12:30:00+00:00",
      "revoked": false,
      "trial_ends_at": null
    }
  ],
  "total": 1
}`}</Code>

      <H2>Revoke API Key</H2>
      <P>Permanently revoke an API key. Revoked keys cannot be reactivated.</P>
      <Code>{`DELETE /console/billing/keys/{key_id}

# Response:
{
  "status": "revoked",
  "key_id": "key_abc123"
}`}</Code>

      <H2>Get Subscription</H2>
      <P>Retrieve the current subscription status and tier limits for an organization. Returns free-tier defaults if no subscription exists.</P>
      <Code>{`GET /console/billing/subscription/{org_id}

# Response:
{
  "org_id": "acme",
  "tier": "pro",
  "status": "active",
  "limits": {
    "requests_per_day": 50000,
    "requests_per_minute": 120,
    "max_dids": 500,
    "max_skills": 100
  },
  "subscription": {
    "stripe_subscription_id": "sub_abc123",
    "stripe_customer_id": "cus_xyz789",
    "current_period_start": "2026-03-01",
    "current_period_end": "2026-04-01",
    "cancel_at_period_end": false
  }
}`}</Code>

      <H2>Update Subscription</H2>
      <P>Store an organization's subscription. Only the console server may call this, when Stripe confirms a change; API keys are refused.</P>
      <Code>{`POST /console/billing/subscription
{
  "org_id": "acme",
  "tier": "pro",
  "stripe_subscription_id": "sub_abc123",
  "stripe_customer_id": "cus_xyz789",
  "stripe_price_id": "price_def456"
}

# Response:
{
  "status": "updated",
  "org_id": "acme",
  "tier": "pro",
  "limits": {
    "requests_per_day": 50000,
    "requests_per_minute": 120,
    "max_dids": 500,
    "max_skills": 100
  }
}`}</Code>

      <H2>Get Usage</H2>
      <P>Retrieve usage data for an organization over a configurable window (default 30 days). Includes daily breakdowns and aggregate totals alongside current tier limits.</P>
      <Code>{`GET /console/billing/usage/{org_id}?days=30

# Response:
{
  "org_id": "acme",
  "tier": "pro",
  "limits": {
    "requests_per_day": 50000,
    "requests_per_minute": 120,
    "max_dids": 500,
    "max_skills": 100
  },
  "totals": {
    "total_requests": 12450,
    "total_dids_created": 87,
    "total_skills_registered": 12
  },
  "daily_usage": [
    {
      "date": "2026-03-16",
      "request_count": 430,
      "dids_created": 3,
      "skills_registered": 1
    }
  ]
}`}</Code>

      <H2>Get Pricing</H2>
      <P>Public endpoint returning all pricing tiers, their limits, and free trial duration. Used by the marketing site and console UI.</P>
      <Code>{`GET /console/billing/pricing

# Response:
{
  "free_trial_days": 14,
  "tiers": {
    "free": {
      "name": "Community",
      "price": "$0",
      "price_monthly": 0,
      "description": "For individual developers",
      "limits": { ... }
    },
    "pro": {
      "name": "Pro",
      "price": "$99/mo",
      "price_monthly": 99,
      "description": "For teams building AI agent systems",
      "limits": { ... }
    },
    "enterprise": {
      "name": "Enterprise",
      "price": "Custom",
      "price_monthly": null,
      "description": "For organizations with advanced security and compliance needs",
      "limits": { ... }
    }
  }
}`}</Code>

      <H2>Get Billing Stats</H2>
      <P>Service only. Returns an overview of API key statistics including total keys, active keys, and distribution by tier.</P>
      <Code>{`GET /console/billing/stats

# Response:
{
  "total_keys": 42,
  "active_keys": 38,
  "by_tier": {
    "free": 20,
    "pro": 15,
    "enterprise": 3
  }
}`}</Code>

      <H2>Authentication</H2>
      <P>Every billing endpoint except pricing needs a valid API key, and a key only works for its own organization. Keys are stored as SHA-256 hashes and checked for revocation and expiration. Each organization gets one 14-day trial; when it ends, the organization moves to the free tier unless it has a paid plan.</P>

      <H2>Keys for Agents</H2>
      <P>Give each agent its own key. It works only for <code>POST /console/aarts/check</code> and <code>POST /console/adr/events</code>, and only for the identity you name. A full key can change rules and lift a quarantine, so never give one to an agent.</P>
      <Code>{`POST /console/billing/keys
{
  "name": "Intake agent",
  "scope": "check",
  "identity_did": "did:trusthub:acme:5f2c..."
}`}</Code>

      <H2>Rate Limiting</H2>
      <P>Usage is enforced at two levels: a one-minute window and a daily count, shared by all keys of an organization. An organization can have 20 full keys, and as many agent keys as its plan has DIDs. Limits vary by tier:</P>
      <Table headers={["Tier", "Requests/Day", "Requests/Min", "Max DIDs", "Max Skills"]} rows={[
        ["Community (Free)", "1,000", "30", "25", "10"],
        ["Pro ($99/mo)", "50,000", "120", "500", "100"],
        ["Enterprise (Custom)", "500,000", "600", "10,000", "1,000"],
      ]} />
    </>
  ),
  "changelog": (
    <>
      <H1>Changelog</H1>
      <P>Release history for the Trust Hub platform.</P>

      <H2>December 2026</H2>
      <ul>
        <li><strong>Ask a person</strong>: an access rule can now send an action to one or two people first. They decide on the console&apos;s new Approvals page, and their yes counts once, for exactly that request</li>
        <li><strong>Signed decision record</strong>: every answer to an agent, every approval and every rule change. Export it and check it offline with <code>trusthub decisions</code></li>
        <li><strong>Slow, quiet misuse</strong>: threat detection now learns each agent&apos;s usual work and warns when it drifts away. It is on for every organization, as a warning only. Turn it off or let it stop agents on the ADR page</li>
        <li><strong>Identities that last</strong>: <code>TrustAgent.open</code> gives your program the same identity after every restart</li>
        <li><strong>FIPS 140-3</strong>: an image for your own servers that runs signatures, key exchange and hashes in a validated OpenSSL module, and <code>trusthub fips</code> to check it. Trust Hub itself is not validated</li>
        <li><code>trusthub scan --sbom file.json</code> saves a project&apos;s packages as a software bill of materials in CycloneDX</li>
        <li>Fixed: access rules saved on the hosted service were not used when an agent asked for a check. Only the dry run used them. Every check now follows them, so please review your rules. If you have any, whatever no rule allows is refused</li>
        <li>Fixed: adding an access rule in the console failed, and a rule with a slash in its name could not be deleted</li>
        <li>Fixed: a tool could rewrite its own description and keep its Skill ID. The ID now covers the description and all parameters, so register your tools again</li>
        <li>Fixed: agents that opened an encrypted connection to each other did not prove who they were. Give each side its identity and a resolver, and both now sign the whole exchange. Check <code>session.peer_verified</code>. Older and newer versions cannot connect to each other</li>
        <li>Fixed: the passphrase of a keystore file could be guessed quickly by someone who copied the file. Older files are upgraded the next time you unlock them. Replace keys if an old file may have been copied</li>
        <li>Fixed: invisible characters inside a number could hide it from Trust Vault, and look-alike letters could get past a rule that refuses</li>
        <li><strong>Website check</strong>: <code>trusthub site www.example.com</code> shows whether browsers will stop trusting a site&apos;s certificate in 2027 because of P-256, and whether the site offers post-quantum key exchange</li>
        <li><code>trusthub scan --cbom file.json</code> saves the cryptography it found as a CycloneDX bill of materials, and puts 256-bit elliptic curves first</li>
        <li>Hybrid signatures now use P-384 with ML-DSA for new keys. Signatures made with P-256 can still be checked</li>
        <li><strong>Scan</strong>: <code>trusthub scan</code> lists where a project names cryptography that a large quantum computer could break, and with <code>--online</code> the packages with known weaknesses, those used in attacks first</li>
        <li><strong>Defense loop</strong>, experimental, in the Python SDK: <code>trusthub.defense</code> learns each agent&apos;s usual work, stops one that leaves it, checks that it stopped, and practices against its own attacker</li>
        <li><strong>Read-only in one step</strong>: the console&apos;s Policy page can protect a system from changes by agents. Security policies can now list allowed and blocked resources there too</li>
        <li><strong>Trust Vault</strong>, first release in the Python SDK: hides the sensitive values it finds from a model, and restores them only inside your systems, for the people and uses your policy allows. Strict mode is on by default, and read-only look-ups let an agent use a hidden customer number without seeing it</li>
        <li>The code is <a href="https://github.com/smaan712gb/Trust-Hub">on GitHub</a></li>
        <li>Fixed: someone able to write to the ledger file could reorder, copy or remove vault events and redo the hashes without being noticed. Signatures now cover each event&apos;s place. Vault events written before this change no longer pass <code>verify_vault_audit</code></li>
        <li>Fixed: writing to the ledger or audit log from several threads at once could break the chain</li>
        <li>Fixed: changing the details of an audit entry did not show</li>
        <li>Fixed: Trust Vault did not hide very short names and codes, or a password inside another word, when they came up again</li>
        <li>Fixed: an allowed folder or address could be left with a question mark in a file name, or with a wildcard in the host name</li>
        <li><strong>Agent Skill</strong> that shows coding agents how to add Trust Vault to an app and prove it with a leak test</li>
        <li>Fixed: opening a ledger, key store or registry with a plain text path crashed</li>
        <li>Fixed: runtime safety policies on the hosted service were lost when it restarted. They are now saved. If you added any before this release, check that they are still listed</li>
        <li>Fixed: the credential verifier did not check who signed a presentation, so a copied credential could be shown by someone else. Both the signature and the holder are now checked, and unsigned presentations are refused</li>
        <li><strong>Keys for agents</strong> that can only check actions and report events, for one named identity. Before, the key an agent needed for checks could also lift its own quarantine, so please replace keys your agents hold</li>
        <li>Fixed: a restart ignored saved access rules until the next edit, and deactivated identities kept working</li>
        <li>Fixed: writing a blocked resource or a quarantined identity another way, such as <code>//payroll</code>, avoided the check. The entity type now comes from the registered identity, not the caller</li>
        <li>Fixed: federation and RWA settings on the hosted service were lost when it restarted. They are now saved. If you set any before this release, please enter them again</li>
        <li>Changed: credentials from or shown by a deactivated identity are refused</li>
        <li>Changed: plan limits count per organization, not per key. Requests can be 32 KB, or 256 KB for event reports, and policies have limits on length and number. Resources in a check must be one line of text</li>
        <li>Changed: new IDs and credentials name universaltrusthub.com in their context, not trusthub.dev. Old ones still verify</li>
        <li><strong>Threat detection works in the hosted console.</strong> Runtime checks feed it, your own systems can report events, and incidents survive a restart</li>
        <li>ML-DSA and ML-KEM-768 and 1024 now run in OpenSSL. Older keys and signatures keep working</li>
        <li>Fixed: ledger verification did not notice when the body of an entry was edited. It now does</li>
        <li>Published <a href="https://www.universaltrusthub.com/tests">test results</a>, including what was missed</li>
        <li>The hosted console and API now need an API key, and each organization has its own separate data</li>
        <li>Pro checkout, billing management and cancellation through Stripe</li>
        <li>Plan limits are enforced, and the limits listed in these docs now match the product</li>
        <li>Clearer wording on the current state of the cryptography and how to get the SDK</li>
      </ul>

      <H2>v1.0.0 — March 2026</H2>
      <P>Initial public launch of the Trust Hub platform: a universal trust infrastructure for humans and AI agents.</P>

      <H3>Products Shipped</H3>
      <ul>
        <li><strong>Trust Hub Identity</strong> — PQC-native decentralized identity (ML-DSA / ML-KEM DIDs)</li>
        <li><strong>Trust Hub Gateway</strong> — FastAPI sidecar for identity-aware API routing</li>
        <li><strong>Trust Hub Ledger</strong> — Append-only trust ledger with Merkle proofs</li>
        <li><strong>Trust Hub SDK</strong> — Python SDK with LangChain and Claude Agent SDK integrations</li>
        <li><strong>Trust Hub Console</strong> — Management API for organizations, policies, and audit</li>
        <li><strong>Agent Detection &amp; Response (ADR)</strong> — Behavioral anomaly detection for AI agents</li>
        <li><strong>AARTS Protocol</strong> — Runtime safety policy engine (Authentication, Authorization, Risk, Trust, Safety)</li>
        <li><strong>Skill IDs</strong> — Capability-scoped identity tokens for agent tool access</li>
        <li><strong>Beacon</strong> — Threat intelligence publication and subscription network</li>
        <li><strong>RWA Governance</strong> — Tokenized real-world asset compliance with multi-jurisdiction support</li>
        <li><strong>Federation</strong> — Cross-organization trust resolution and credential exchange</li>
        <li><strong>Billing &amp; Usage</strong> — API key management, tiered subscriptions, and usage metering</li>
      </ul>

      <H3>Key Highlights</H3>
      <ul>
        <li>More than 750 automated tests across the SDK and gateway</li>
        <li>Post-quantum algorithms by default (NIST ML-DSA-65 and ML-KEM-768)</li>
        <li>W3C Verifiable Credentials with PQC proof suites</li>
        <li>Composite trust scoring across identity, behavior, credential, and network dimensions</li>
        <li>Full CLI toolchain (<code>trusthub</code>) for identity, signing, audit, ledger, credentials, federation, and console operations</li>
        <li>Three-tier pricing: Community (free), Pro ($99/mo), Enterprise (custom)</li>
        <li>14-day free trial with full Pro access</li>
      </ul>
    </>
  ),
};
