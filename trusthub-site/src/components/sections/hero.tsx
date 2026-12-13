"use client";

import { motion } from "framer-motion";

export function Hero() {
  return (
    <section className="relative min-h-screen flex items-center justify-center overflow-hidden pt-16">
      {/* Animated gradient background */}
      <div className="absolute inset-0 -z-10">
        <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-primary/20 rounded-full blur-3xl animate-pulse" />
        <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-accent/20 rounded-full blur-3xl animate-pulse delay-1000" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-primary/5 rounded-full blur-3xl" />
      </div>

      <div className="max-w-5xl mx-auto px-6 text-center">
        <motion.div
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8 }}
        >
          <div className="inline-flex items-center gap-2 bg-muted border border-border rounded-full px-4 py-1.5 mb-8">
            <span className="w-2 h-2 rounded-full bg-trust-high animate-pulse" />
            <span className="text-sm text-muted-foreground">Now live — built on NIST post-quantum algorithms</span>
          </div>

          <h1 className="text-5xl md:text-7xl font-bold leading-tight mb-6">
            Universal Trust for the{" "}
            <span className="gradient-text">AI Agent Economy</span>
          </h1>

          <p className="text-xl md:text-2xl text-muted-foreground max-w-3xl mx-auto mb-10">
            Verifiable identity, credentials, and trust scoring for AI agents and humans,
            using the NIST post-quantum algorithms ML-DSA and ML-KEM.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <a
              href="https://docs.universaltrusthub.com"
              className="bg-primary text-primary-foreground px-8 py-3 rounded-lg font-medium hover:bg-primary/90 transition-colors text-lg"
            >
              Get Started
            </a>
            <a
              href="https://docs.universaltrusthub.com"
              className="border border-border px-8 py-3 rounded-lg font-medium hover:bg-muted transition-colors text-lg"
            >
              Read Docs
            </a>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 1, duration: 1 }}
          className="mt-16 text-sm text-muted-foreground"
        >
          <p className="font-medium">12 products · 750+ automated tests · Python SDK licensed under Apache 2.0</p>
          <div className="flex items-center justify-center gap-8 mt-4 opacity-50">
            <span className="font-mono">ML-DSA-65</span>
            <span>|</span>
            <span className="font-mono">ML-KEM-768</span>
            <span>|</span>
            <span className="font-mono">AES-256-GCM</span>
            <span>|</span>
            <span className="font-mono">SHA3-256</span>
          </div>
        </motion.div>
      </div>
    </section>
  );
}
