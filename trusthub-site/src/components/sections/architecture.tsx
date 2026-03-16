"use client";

import { motion } from "framer-motion";

const layerGroups = [
  {
    name: "Agent Layer",
    items: ["TrustAgent", "Credentials", "LangChain", "Claude SDK"],
    color: "bg-blue-500/20 border-blue-500/40",
  },
  {
    name: "Crypto Layer",
    items: ["ML-DSA", "ML-KEM", "AES-256-GCM", "HKDF", "Hybrid"],
    color: "bg-purple-500/20 border-purple-500/40",
  },
  {
    name: "Identity Layer",
    items: ["DIDs", "Documents", "Registry", "Resolver", "Keystore"],
    color: "bg-green-500/20 border-green-500/40",
  },
  {
    name: "Trust Layer",
    items: ["Ledger", "Merkle Proofs", "Trust Scoring", "Federation"],
    color: "bg-orange-500/20 border-orange-500/40",
  },
  {
    name: "Security Layer",
    items: ["ADR", "AARTS", "Skill ID", "Beacon"],
    color: "bg-red-500/20 border-red-500/40",
  },
  {
    name: "Policy & Audit",
    items: ["Policy Engine", "RBAC", "Audit Chain", "Billing"],
    color: "bg-pink-500/20 border-pink-500/40",
  },
  {
    name: "Governance",
    items: ["RWA Tokenization", "Jurisdictions", "Compliance"],
    color: "bg-amber-500/20 border-amber-500/40",
  },
  {
    name: "Gateway",
    items: ["Console API", "Middleware", "Rate Limiting", "Sessions", "Transport"],
    color: "bg-cyan-500/20 border-cyan-500/40",
  },
];

export function Architecture() {
  return (
    <section className="py-24 px-6 bg-muted/30">
      <div className="max-w-5xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="text-center mb-16"
        >
          <h2 className="text-3xl md:text-4xl font-bold mb-4">Architecture</h2>
          <p className="text-muted-foreground text-lg">
            8 layers. Fully modular. Auditable at every level.
          </p>
        </motion.div>

        <div className="space-y-3">
          {layerGroups.map((layer, i) => (
            <motion.div
              key={layer.name}
              initial={{ opacity: 0, x: -20 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.08 }}
              className={`rounded-xl border p-4 ${layer.color}`}
            >
              <div className="flex flex-col md:flex-row md:items-center gap-3">
                <span className="font-bold min-w-[160px] text-sm uppercase tracking-wider opacity-80">
                  {layer.name}
                </span>
                <div className="flex flex-wrap gap-2">
                  {layer.items.map((item) => (
                    <span
                      key={item}
                      className="px-3 py-1 rounded-md bg-background/50 text-sm font-mono"
                    >
                      {item}
                    </span>
                  ))}
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
