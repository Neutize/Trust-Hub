import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Trust Hub — Trust Infrastructure for AI Agents",
  description:
    "Universal trust infrastructure for the AI agent economy. Identity built on NIST post-quantum algorithms, verifiable credentials, trust scoring, and cross-organization federation.",
  openGraph: {
    title: "Trust Hub",
    description: "Trust infrastructure for AI agents and humans",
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
