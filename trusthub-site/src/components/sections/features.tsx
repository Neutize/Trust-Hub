"use client";

import { motion } from "framer-motion";

const features = [
  { name: "Post-Quantum Crypto", desc: "ML-DSA-44/65/87 signing, ML-KEM key exchange. NIST-standardized algorithms." },
  { name: "Merkle Proofs", desc: "SHA3-256 inclusion proofs for any ledger entry. Tamper-evident and verifiable." },
  { name: "W3C Verifiable Credentials", desc: "Issue, hold, present, and verify credentials per W3C standard." },
  { name: "Cross-Org Federation", desc: "Resolve DIDs and compute trust across organizational boundaries." },
  { name: "Behavioral Monitoring", desc: "Real-time anomaly detection, risk scoring, and automated quarantine for rogue agents." },
  { name: "Runtime Safety (AARTS)", desc: "Deny-by-default agent access control with skill verification gates." },
  { name: "Skill Fingerprinting", desc: "Content-addressable tool IDs prevent slopsquatting and verify skill integrity." },
  { name: "Threat Intelligence", desc: "PQC-signed beacon alerts shared across federated organizations in real time." },
  { name: "RWA Governance", desc: "Cross-border tokenized asset compliance with multi-jurisdictional rule evaluation." },
  { name: "Policy Engine", desc: "RBAC with pattern matching, dry-run testing, role bindings, and hot-reload." },
  { name: "Audit Chain", desc: "SHA3-256 hash-chained tamper-proof logging with Merkle proof verification." },
  { name: "Trust Scoring", desc: "Weighted scores with time decay, configurable saturation, and history tracking." },
  { name: "Framework Integrations", desc: "LangChain, Claude SDK, AutoGen, and CrewAI adapters out of the box." },
  { name: "CLI & SDK", desc: "Full Python SDK, Typer CLI, and FastAPI gateway. pip install ready." },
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
            Every feature designed for quantum-resistant, cross-organization trust.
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
