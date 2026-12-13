"use client";

import { motion } from "framer-motion";
import { CONTACT_EMAIL, SDK_MAILTO } from "@/lib/contact";

export function CTA() {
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
          The console is open now. The Python SDK and gateway are available on request.
        </p>

        <div className="flex flex-col items-center gap-4">
          <a
            href={SDK_MAILTO}
            className="bg-muted border border-border rounded-xl px-6 py-4 text-lg hover:border-primary/50 transition-colors w-full max-w-md"
          >
            Request SDK access: {CONTACT_EMAIL}
          </a>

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
