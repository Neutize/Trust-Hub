"use client";

import { motion } from "framer-motion";

const products = [
  {
    name: "Identity",
    description: "ML-DSA (Dilithium) based DIDs with W3C DID Core compliance. Quantum-resistant from day one.",
    icon: "M16 21v-2a4 4 0 00-4-4H6a4 4 0 00-4-4v2h0a4 4 0 004 4h6a4 4 0 004 4z",
    color: "bg-blue-500/10 text-blue-500",
  },
  {
    name: "Gateway",
    description: "FastAPI sidecar with policy engine, identity verification, rate limiting, and audit middleware.",
    icon: "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z",
    color: "bg-green-500/10 text-green-500",
  },
  {
    name: "Ledger",
    description: "Hash-chained append-only trust ledger with SHA3-256 integrity and Merkle tree inclusion proofs.",
    icon: "M10 13a5 5 0 007.54.54l3-3a5 5 0 00-7.07-7.07l-1.72 1.71",
    color: "bg-purple-500/10 text-purple-500",
  },
  {
    name: "Console",
    description: "Full management API and dashboard for identity, policy, audit, ledger, and federation.",
    icon: "M3 3h7v7H3V3zm11 0h7v7h-7V3zm-11 11h7v7H3v-7zm11 0h7v7h-7v-7z",
    color: "bg-orange-500/10 text-orange-500",
  },
  {
    name: "Credentials",
    description: "W3C Verifiable Credential issuance, presentation, and verification with PQC signatures.",
    icon: "M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z",
    color: "bg-pink-500/10 text-pink-500",
  },
];

export function Products() {
  return (
    <section id="products" className="py-24 px-6 bg-muted/30">
      <div className="max-w-7xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="text-center mb-16"
        >
          <h2 className="text-3xl md:text-4xl font-bold mb-4">Five Products, One Platform</h2>
          <p className="text-muted-foreground text-lg max-w-2xl mx-auto">
            Everything you need to build trust into AI agent systems.
          </p>
        </motion.div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {products.map((product, i) => (
            <motion.div
              key={product.name}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.1 }}
              className="glow-card p-6"
            >
              <div className={`w-10 h-10 rounded-lg ${product.color} flex items-center justify-center mb-4`}>
                <svg width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2">
                  <path d={product.icon} />
                </svg>
              </div>
              <h3 className="text-xl font-bold mb-2">{product.name}</h3>
              <p className="text-muted-foreground text-sm leading-relaxed">{product.description}</p>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
