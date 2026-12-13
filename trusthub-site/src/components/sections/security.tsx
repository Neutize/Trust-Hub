"use client";

import { motion } from "framer-motion";

const levels = [
  { level: 2, signing: "ML-DSA-44", kem: "ML-KEM-512", equiv: "AES-128", use: "Standard operations" },
  { level: 3, signing: "ML-DSA-65", kem: "ML-KEM-768", equiv: "AES-192", use: "Default — recommended" },
  { level: 5, signing: "ML-DSA-87", kem: "ML-KEM-1024", equiv: "AES-256", use: "Maximum security" },
];

export function Security() {
  return (
    <section id="security" className="py-24 px-6 bg-muted/30">
      <div className="max-w-5xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="text-center mb-16"
        >
          <h2 className="text-3xl md:text-4xl font-bold mb-4">NIST Post-Quantum Security Levels</h2>
          <p className="text-muted-foreground text-lg max-w-2xl mx-auto">
            Choose your security level. The algorithms are the ones NIST standardized in FIPS 203 and FIPS 204.
          </p>
        </motion.div>

        <motion.div
          initial={{ opacity: 0 }}
          whileInView={{ opacity: 1 }}
          viewport={{ once: true }}
          className="overflow-x-auto"
        >
          <table className="w-full text-sm border border-border rounded-xl overflow-hidden">
            <thead>
              <tr className="bg-muted">
                <th className="text-left py-4 px-6 font-semibold">Level</th>
                <th className="text-left py-4 px-6 font-semibold">Signing</th>
                <th className="text-left py-4 px-6 font-semibold">Key Exchange</th>
                <th className="text-left py-4 px-6 font-semibold">Classical Equivalent</th>
                <th className="text-left py-4 px-6 font-semibold">Use Case</th>
              </tr>
            </thead>
            <tbody>
              {levels.map((l) => (
                <tr key={l.level} className={`border-t border-border ${l.level === 3 ? "bg-primary/5" : ""}`}>
                  <td className="py-4 px-6">
                    <span className={`font-bold text-lg ${l.level === 3 ? "text-primary" : ""}`}>
                      {l.level}
                    </span>
                  </td>
                  <td className="py-4 px-6 font-mono">{l.signing}</td>
                  <td className="py-4 px-6 font-mono">{l.kem}</td>
                  <td className="py-4 px-6">{l.equiv}</td>
                  <td className="py-4 px-6 text-muted-foreground">
                    {l.use}
                    {l.level === 3 && (
                      <span className="ml-2 text-xs bg-primary/10 text-primary px-2 py-0.5 rounded-full">
                        Default
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </motion.div>

        <p className="mt-6 text-sm text-muted-foreground max-w-3xl mx-auto text-center">
          Current status: Trust Hub uses open-source Python implementations of ML-DSA and ML-KEM whose
          authors describe them as educational. They are not FIPS 140-3 validated, so do not rely on
          them yet to protect sensitive production data.
        </p>
      </div>
    </section>
  );
}
