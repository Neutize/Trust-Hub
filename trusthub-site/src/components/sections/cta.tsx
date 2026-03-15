"use client";

import { useState } from "react";
import { motion } from "framer-motion";

export function CTA() {
  const [email, setEmail] = useState("");
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (email) {
      // Store locally for now — integrate with email service later
      const waitlist = JSON.parse(localStorage.getItem("trusthub_waitlist") || "[]");
      waitlist.push({ email, timestamp: new Date().toISOString() });
      localStorage.setItem("trusthub_waitlist", JSON.stringify(waitlist));
      setSubmitted(true);
    }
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
          Ready to Build <span className="gradient-text">Quantum-Safe Trust?</span>
        </h2>
        <p className="text-muted-foreground text-lg mb-8">
          Join the waitlist for managed Trust Hub or start building with the open-source SDK today.
        </p>

        {submitted ? (
          <div className="bg-trust-high/10 border border-trust-high/20 rounded-xl p-6">
            <p className="text-trust-high font-medium text-lg">You&apos;re on the list!</p>
            <p className="text-muted-foreground mt-2">We&apos;ll notify you when managed Trust Hub is ready.</p>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="flex flex-col sm:flex-row gap-3 max-w-md mx-auto">
            <input
              type="email"
              placeholder="you@company.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="flex-1 px-4 py-3 rounded-lg bg-muted border border-border text-foreground placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-primary"
            />
            <button
              type="submit"
              className="bg-primary text-primary-foreground px-8 py-3 rounded-lg font-medium hover:bg-primary/90 transition-colors whitespace-nowrap"
            >
              Join Waitlist
            </button>
          </form>
        )}

        <div className="mt-8 flex items-center justify-center gap-6 text-sm text-muted-foreground">
          <span>pip install trusthub-sdk</span>
          <span>|</span>
          <a href="https://docs.universaltrusthub.com" className="hover:text-foreground transition-colors">
            Read the Docs
          </a>
        </div>
      </motion.div>
    </section>
  );
}
