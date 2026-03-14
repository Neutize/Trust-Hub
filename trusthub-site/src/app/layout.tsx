import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Trust Hub — Post-Quantum Trust Infrastructure for AI Agents",
  description:
    "Universal trust infrastructure for the AI agent economy. PQC-based identity, verifiable credentials, trust scoring, and cross-organization federation.",
  openGraph: {
    title: "Trust Hub",
    description: "Post-quantum trust infrastructure for AI agents and humans",
    type: "website",
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
