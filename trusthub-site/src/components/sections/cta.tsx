"use client";

import { useState } from "react";
import { motion } from "framer-motion";

export function CTA() {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText("pip install trusthub-sdk");
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <section id="cta" className="py-24 px-6">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        className="max-w-3xl mx-auto text-center"
      >
        <h2 className="text-3xl md:text-4xl font-bold mb-4">
          Start Building with <span className="gradient-text">Trust Hub</span>
        </h2>
        <p className="text-muted-foreground text-lg mb-10">
          Trust Hub is live. Install the SDK, spin up the gateway, and ship quantum-safe trust today.
        </p>

        <div className="flex flex-col items-center gap-4">
          {/* Primary: pip install with copy */}
          <button
            onClick={handleCopy}
            className="group relative bg-muted border border-border rounded-xl px-6 py-4 font-mono text-lg hover:border-primary/50 transition-colors w-full max-w-md flex items-center justify-between gap-4"
          >
            <span className="text-foreground">pip install trusthub-sdk</span>
            <span className="text-muted-foreground group-hover:text-foreground transition-colors text-sm">
              {copied ? (
                <span className="text-trust-high font-medium">Copied!</span>
              ) : (
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  width="18"
                  height="18"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <rect x="9" y="9" width="13" height="13" rx="2" ry="2" />
                  <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
                </svg>
              )}
            </span>
          </button>

          {/* Copied feedback animation */}
          {copied && (
            <motion.div
              initial={{ opacity: 0, y: -4 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              className="bg-trust-high/10 border border-trust-high/20 rounded-lg px-4 py-2"
            >
              <p className="text-trust-high text-sm font-medium">Copied to clipboard!</p>
            </motion.div>
          )}

          {/* Secondary CTAs */}
          <div className="flex flex-col sm:flex-row items-center gap-3 mt-4">
            <a
              href="https://console.universaltrusthub.com"
              className="bg-primary text-primary-foreground px-8 py-3 rounded-lg font-medium hover:bg-primary/90 transition-colors text-lg"
            >
              Open Console
            </a>
            <a
              href="https://docs.universaltrusthub.com"
              className="border border-border px-8 py-3 rounded-lg font-medium hover:bg-muted transition-colors text-lg"
            >
              Read the Docs
            </a>
          </div>
        </div>
      </motion.div>
    </section>
  );
}
