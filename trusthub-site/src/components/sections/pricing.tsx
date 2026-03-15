"use client";

import { motion } from "framer-motion";

const CONSOLE_URL = process.env.NEXT_PUBLIC_CONSOLE_URL || "https://console.universaltrusthub.com";

const tiers = [
  {
    name: "Community",
    price: "Free",
    period: "",
    desc: "Open-source SDK for individual developers",
    features: [
      "Full Python SDK & CLI",
      "25 DIDs",
      "1,000 API requests/day",
      "Trust Ledger",
      "Audit Chain",
      "Apache 2.0 License",
    ],
    cta: "Get Started",
    href: `${CONSOLE_URL}/dashboard/billing`,
    highlighted: false,
  },
  {
    name: "Pro",
    price: "$99",
    period: "/mo",
    desc: "For teams building production AI agent systems",
    features: [
      "Everything in Community",
      "500 DIDs, 50K requests/day",
      "Federation Support",
      "ADR (Threat Detection)",
      "AARTS (Runtime Safety)",
      "Beacon (Threat Intel)",
      "Skill ID Verification",
      "RWA Governance (14-day trial)",
      "Audit Export",
      "14-day free trial",
    ],
    cta: "Start Free Trial",
    href: `${CONSOLE_URL}/dashboard/billing`,
    highlighted: true,
  },
  {
    name: "Enterprise",
    price: "Custom",
    period: "",
    desc: "For organizations with advanced security needs",
    features: [
      "Everything in Pro",
      "10,000 DIDs, 500K req/day",
      "50 Organizations",
      "Priority Support",
      "On-Premise Deployment",
      "Custom Integrations",
      "Compliance Reports",
      "Volume Licensing",
    ],
    cta: "Contact Sales",
    href: "#cta",
    highlighted: false,
  },
];

export function Pricing() {
  return (
    <section className="py-24 px-6" id="pricing">
      <div className="max-w-7xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="text-center mb-16"
        >
          <h2 className="text-3xl md:text-4xl font-bold mb-4">Simple, Transparent Pricing</h2>
          <p className="text-muted-foreground text-lg">Start free. Scale as you grow. 14-day Pro trial included.</p>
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
              <div className="mt-2 mb-2">
                <span className="text-3xl font-bold">{tier.price}</span>
                {tier.period && <span className="text-muted-foreground">{tier.period}</span>}
              </div>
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
                href={tier.href}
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
