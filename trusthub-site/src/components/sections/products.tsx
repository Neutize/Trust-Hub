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
    name: "Credentials",
    description: "W3C Verifiable Credential issuance, presentation, and verification with PQC signatures.",
    icon: "M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z",
    color: "bg-pink-500/10 text-pink-500",
  },
  {
    name: "ADR",
    description: "Agent Detection & Response. Real-time behavioral monitoring, anomaly scoring, and quarantine.",
    icon: "M12 9v2m0 4h.01M5.07 19H19a2 2 0 001.75-2.96l-7-12A2 2 0 0012 3a2 2 0 00-1.75 1.04l-7 12A2 2 0 005.07 19z",
    color: "bg-red-500/10 text-red-500",
  },
  {
    name: "Skill ID",
    description: "Content-addressable tool fingerprinting to prevent slopsquatting and verify skill integrity.",
    icon: "M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8l-6-6z",
    color: "bg-cyan-500/10 text-cyan-500",
  },
  {
    name: "AARTS",
    description: "AI Agent Runtime Trust & Safety. Deny-by-default enforcement with skill verification gates.",
    icon: "M9 3v2m6-2v2M9 19v2m6-2v2M5 9H3m2 6H3m18-6h-2m2 6h-2M7 19h10a2 2 0 002-2V7a2 2 0 00-2-2H7a2 2 0 00-2 2v10a2 2 0 002 2z",
    color: "bg-amber-500/10 text-amber-500",
  },
  {
    name: "Beacon",
    description: "PQC-signed threat intelligence sharing across federated organizations in real time.",
    icon: "M13 10V3L4 14h7v7l9-11h-7z",
    color: "bg-yellow-500/10 text-yellow-500",
  },
  {
    name: "RWA Governance",
    description: "Cross-border tokenized asset governance with multi-jurisdictional compliance and hash-chained audit.",
    icon: "M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4",
    color: "bg-emerald-500/10 text-emerald-500",
  },
  {
    name: "Federation",
    description: "Cross-organization trust resolution with configurable trust modes and DID discovery.",
    icon: "M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.66 0 3-4.03 3-9s-1.34-9-3-9m0 18c-1.66 0-3-4.03-3-9s1.34-9 3-9",
    color: "bg-indigo-500/10 text-indigo-500",
  },
  {
    name: "Console",
    description: "Full management dashboard for identity, policy, audit, ledger, federation, and all modules.",
    icon: "M3 3h7v7H3V3zm11 0h7v7h-7V3zm-11 11h7v7H3v-7zm11 0h7v7h-7v-7z",
    color: "bg-orange-500/10 text-orange-500",
  },
  {
    name: "Policy Engine",
    description: "RBAC with pattern matching, dry-run testing, role bindings, and hot-reload for trust policies.",
    icon: "M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z",
    color: "bg-slate-500/10 text-slate-500",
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
          <h2 className="text-3xl md:text-4xl font-bold mb-4">Twelve Products, One Platform</h2>
          <p className="text-muted-foreground text-lg max-w-2xl mx-auto">
            Everything you need to build trust into AI agent systems — from identity to compliance.
          </p>
        </motion.div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
          {products.map((product, i) => (
            <motion.div
              key={product.name}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.05 }}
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
