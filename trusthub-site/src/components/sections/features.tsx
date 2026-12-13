"use client";

import { motion } from "framer-motion";

const features = [
  { name: "Post-Quantum Crypto", desc: "ML-DSA-44/65/87 signing, ML-KEM key exchange. NIST-standardized algorithms." },
  { name: "Merkle Proofs", desc: "SHA3-256 inclusion proofs for any ledger entry. Tamper-evident and verifiable." },
  { name: "W3C Verifiable Credentials", desc: "Issue, hold, present, and verify credentials modeled on the W3C standard." },
  { name: "Cross-Org Federation", desc: "Resolve DIDs and compute trust across organizational boundaries." },
  { name: "Behavioral Monitoring", desc: "Anomaly detection, risk scoring, and automated quarantine for agents that misbehave." },
  { name: "Runtime Safety (AARTS)", desc: "Policy checks on agent actions, with skill verification. If the check fails to run, the action is refused." },
  { name: "Skill Fingerprinting", desc: "Content-based tool IDs that help detect look-alike or altered tools." },
  { name: "Threat Intelligence", desc: "Signed threat alerts that other organizations can check and act on." },
  { name: "RWA Governance", desc: "Rule checks for tokenized assets that cross jurisdictions." },
  { name: "Policy Engine", desc: "RBAC with pattern matching, dry-run testing, role bindings, and hot-reload." },
  { name: "Audit Chain", desc: "SHA3-256 hash-chained, tamper-evident logging with Merkle proof verification." },
  { name: "Trust Scoring", desc: "Weighted scores with time decay, configurable saturation, and history tracking." },
  { name: "Framework Integrations", desc: "Adapters for LangChain, Claude SDK, AutoGen, and CrewAI." },
  { name: "CLI & SDK", desc: "Python SDK, command-line tool, and FastAPI gateway." },
  { name: "Tier-Based Billing", desc: "API key management, usage metering, and 14-day free trial built in." },
];

export function Features() {
  return (
    <section id="features" className="py-24 px-6">
      <div className="max-w-7xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="text-center mb-16"
        >
          <h2 className="text-3xl md:text-4xl font-bold mb-4">Built for the Future</h2>
          <p className="text-muted-foreground text-lg max-w-2xl mx-auto">
            Identity, policy, audit, and trust scoring that work together across organizations.
          </p>
        </motion.div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {features.map((f, i) => (
            <motion.div
              key={f.name}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.05 }}
              className="p-6 rounded-xl border border-border hover:border-primary/30 transition-colors"
            >
              <h3 className="font-semibold mb-2">{f.name}</h3>
              <p className="text-sm text-muted-foreground">{f.desc}</p>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
