import type { Metadata } from "next";
import { Footer } from "@/components/layout/footer";
import { Navbar } from "@/components/layout/navbar";
import { TrustBot } from "@/components/trust-bot";
import { entries } from "@/lib/bot-entries";

const title = "Try it: see what an AI model would receive";
const description =
  "Type made-up private details and watch Trust Vault replace them with codes. Runs in your browser with plain rules. Nothing you type is sent to us.";

export const metadata: Metadata = {
  title, description, alternates: { canonical: "/try" }, openGraph: { title, description },
};

export default function Try() {
  return (
    <>
      <Navbar />
      <main className="band wrap" style={{ maxWidth: 1000 }}>
        <h1>See what an AI model would receive</h1>
        <p className="lead soft" style={{ margin: "18px 0 32px" }}>
          Trust Bot hides the private values it finds, and answers questions about Trust Hub. It is a
          set of rules running in your browser, not an AI model. Nothing you type here is sent to us.
        </p>
        <TrustBot entries={entries} />
      </main>
      <Footer />
    </>
  );
}
