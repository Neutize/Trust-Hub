"use client";

import { motion } from "framer-motion";

const layers = [
  { name: "TrustAgent", items: ["Create", "Sign", "Verify", "Score"], color: "bg-blue-500/20 border-blue-500/40" },
  { name: "Crypto Layer", items: ["ML-DSA", "ML-KEM", "AES-256-GCM", "HKDF"], color: "bg-purple-500/20 border-purple-500/40" },
  { name: "Identity", items: ["DIDs", "Documents", "Registry", "Resolver"], color: "bg-green-500/20 border-green-500/40" },
  { name: "Trust Layer", items: ["Ledger", "Merkle", "Scoring", "Credentials"], color: "bg-orange-500/20 border-orange-500/40" },
  { name: "Policy & Audit", items: ["RBAC Engine", "Hash Chain", "Transport", "Sessions"], color: "bg-pink-500/20 border-pink-500/40" },
  { name: "Gateway", items: ["Console API", "Middleware", "Rate Limiting", "Federation"], color: "bg-cyan-500/20 border-cyan-500/40" },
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
          <p className="text-muted-foreground text-lg">Layered, modular, and auditable at every level.</p>
        </motion.div>

        <div className="space-y-3">
          {layers.map((layer, i) => (
            <motion.div
              key={layer.name}
              initial={{ opacity: 0, x: -20 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.1 }}
              className={`rounded-xl border p-4 ${layer.color}`}
            >
              <div className="flex flex-col md:flex-row md:items-center gap-3">
                <span className="font-bold min-w-[140px]">{layer.name}</span>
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
