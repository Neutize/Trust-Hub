"use client";

import { useState } from "react";
import { motion } from "framer-motion";

const examples = [
  {
    label: "Create Agent",
    code: `from trusthub import TrustAgent

# Create an agent with post-quantum identity
alice = TrustAgent.create(
    org="acme",
    entity_type="agent",
    security_level=3  # ML-DSA-65
)

print(f"DID: {alice.did}")
print(f"Algorithm: ML-DSA-65")`,
  },
  {
    label: "Sign & Verify",
    code: `# Sign a message with PQC signature
signed = alice.sign_message(
    b"Transfer $500 to account XYZ"
)

# Verify with Bob's resolver
bob._resolver.register(alice.did_document)
assert bob.verify_message(signed, alice.did)
print("Signature verified!")`,
  },
  {
    label: "Trust Score",
    code: `from trusthub import LedgerStore, TrustScorer
from trusthub import TrustScoringConfig

store = LedgerStore("ledger.db")
config = TrustScoringConfig(
    time_decay_enabled=True,
    decay_half_life_days=30
)

scorer = TrustScorer(store, config=config)
score = scorer.compute_score(agent.did)
print(f"Trust: {score.score:.1%}")`,
  },
  {
    label: "Credentials",
    code: `from trusthub import CredentialIssuer

issuer = CredentialIssuer(
    signer=signer, keypair=keypair
)

credential = issuer.issue(
    issuer_did=admin.did,
    subject_did=agent.did,
    credential_types=["AgentCapability"],
    claims={"capability": "tool:search"},
)
# W3C Verifiable Credential issued!`,
  },
];

export function CodeExamples() {
  const [active, setActive] = useState(0);

  return (
    <section className="py-24 px-6">
      <div className="max-w-5xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="text-center mb-12"
        >
          <h2 className="text-3xl md:text-4xl font-bold mb-4">Developer-First</h2>
          <p className="text-muted-foreground text-lg">
            A Python SDK for agent identity, signing, trust scores and credentials.
          </p>
        </motion.div>

        <div className="flex gap-2 mb-4 overflow-x-auto">
          {examples.map((ex, i) => (
            <button
              key={ex.label}
              onClick={() => setActive(i)}
              className={`px-4 py-2 rounded-lg text-sm font-medium whitespace-nowrap transition-colors ${
                active === i ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground hover:text-foreground"
              }`}
            >
              {ex.label}
            </button>
          ))}
        </div>

        <motion.div
          key={active}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="bg-muted border border-border rounded-xl p-6 overflow-x-auto"
        >
          <pre className="font-mono text-sm leading-relaxed">
            <code>{examples[active].code}</code>
          </pre>
        </motion.div>
      </div>
    </section>
  );
}
