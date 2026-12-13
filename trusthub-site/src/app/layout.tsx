import type { Metadata } from "next";
import { IBM_Plex_Mono, Public_Sans } from "next/font/google";
import { BotButton } from "@/components/bot-button";
import { SITE_NAME, SITE_SUMMARY, SITE_URL } from "@/lib/site";
import "./globals.css";

const sans = Public_Sans({ subsets: ["latin"], variable: "--font-public-sans" });
const mono = IBM_Plex_Mono({ subsets: ["latin"], weight: ["400", "500"], variable: "--font-plex-mono" });

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default: `AI agent security: identity, data protection and audit | ${SITE_NAME}`,
    template: `%s | ${SITE_NAME}`,
  },
  description: SITE_SUMMARY,
  openGraph: { siteName: SITE_NAME, type: "website", locale: "en_US" },
  twitter: { card: "summary_large_image" },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${sans.variable} ${mono.variable}`}>
      <body className="antialiased">{children}<BotButton /></body>
    </html>
  );
}
