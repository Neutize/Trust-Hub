"use client";

import { motion } from "framer-motion";

export function Problem() {
  return (
    <section className="py-24 px-6">
      <div className="max-w-7xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="text-center mb-16"
        >
          <h2 className="text-3xl md:text-4xl font-bold mb-4">Two Existential Challenges</h2>
          <p className="text-muted-foreground text-lg max-w-2xl mx-auto">
            The AI agent economy is growing exponentially, but trust infrastructure hasn&apos;t kept up.
          </p>
        </motion.div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          <motion.div
            initial={{ opacity: 0, x: -30 }}
            whileInView={{ opacity: 1, x: 0 }}
            viewport={{ once: true }}
            className="glow-card p-8"
          >
            <div className="w-12 h-12 rounded-lg bg-primary/10 flex items-center justify-center mb-6">
              <svg width="24" height="24" fill="none" stroke="currentColor" strokeWidth="2" className="text-primary">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
              </svg>
            </div>
            <h3 className="text-2xl font-bold mb-3">The Agent Trust Gap</h3>
            <p className="text-muted-foreground leading-relaxed">
              AI agents are making decisions, spending money, and accessing sensitive systems &mdash; but they have
              no verifiable identity, no auditable trail, and no way to prove they&apos;re authorized. The current
              approach of API keys and bearer tokens was designed for humans, not autonomous agents.
            </p>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, x: 30 }}
            whileInView={{ opacity: 1, x: 0 }}
            viewport={{ once: true }}
            className="glow-card p-8"
          >
            <div className="w-12 h-12 rounded-lg bg-accent/10 flex items-center justify-center mb-6">
              <svg width="24" height="24" fill="none" stroke="currentColor" strokeWidth="2" className="text-accent">
                <circle cx="12" cy="12" r="10" />
                <path d="M12 6v6l4 2" />
              </svg>
            </div>
            <h3 className="text-2xl font-bold mb-3">The Quantum Threat</h3>
            <p className="text-muted-foreground leading-relaxed">
              Quantum computers will break RSA and ECC within this decade. Every digital signature, every
              TLS handshake, every identity system built on classical cryptography is on a countdown timer.
              The time to migrate to post-quantum cryptography is now &mdash; not after Q-Day.
            </p>
          </motion.div>
        </div>
      </div>
    </section>
  );
}
