"use client";

import { motion } from "framer-motion";

const tiers = [
  {
    name: "Community",
    price: "Free",
    desc: "Open-source SDK for individual developers",
    features: ["Full Python SDK", "CLI tools", "Unlimited DIDs", "Trust Ledger", "Apache 2.0 License"],
    cta: "Get Started",
    highlighted: false,
  },
  {
    name: "Pro",
    price: "Coming Soon",
    desc: "Managed gateway and console for teams",
    features: ["Everything in Community", "Managed Gateway", "Console Dashboard", "Federation Support", "Priority Support", "SLA Guarantees"],
    cta: "Join Waitlist",
    highlighted: true,
  },
  {
    name: "Enterprise",
    price: "Contact Us",
    desc: "Custom deployment with dedicated support",
    features: ["Everything in Pro", "On-Premise Deployment", "Custom Integrations", "Compliance Reports", "Dedicated Support", "Volume Licensing"],
    cta: "Contact Sales",
    highlighted: false,
  },
];

export function Pricing() {
  return (
    <section className="py-24 px-6">
      <div className="max-w-7xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="text-center mb-16"
        >
          <h2 className="text-3xl md:text-4xl font-bold mb-4">Simple Pricing</h2>
          <p className="text-muted-foreground text-lg">Start free. Scale as you grow.</p>
        </motion.div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {tiers.map((tier, i) => (
            <motion.div
              key={tier.name}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.1 }}
              className={`rounded-2xl border p-8 ${
                tier.highlighted
                  ? "border-primary bg-primary/5 ring-1 ring-primary/20"
                  : "border-border"
              }`}
            >
              <h3 className="text-xl font-bold">{tier.name}</h3>
              <p className="text-3xl font-bold mt-2 mb-2">{tier.price}</p>
              <p className="text-sm text-muted-foreground mb-6">{tier.desc}</p>
              <ul className="space-y-3 mb-8">
                {tier.features.map((f) => (
                  <li key={f} className="flex items-center gap-2 text-sm">
                    <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" className="text-trust-high shrink-0">
                      <path d="M4 8l3 3 5-5" />
                    </svg>
                    {f}
                  </li>
                ))}
              </ul>
              <a
                href="#cta"
                className={`block w-full text-center py-3 rounded-lg font-medium transition-colors ${
                  tier.highlighted
                    ? "bg-primary text-primary-foreground hover:bg-primary/90"
                    : "border border-border hover:bg-muted"
                }`}
              >
                {tier.cta}
              </a>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
