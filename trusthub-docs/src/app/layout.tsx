import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Trust Hub Documentation",
  description: "Developer documentation for Trust Hub post-quantum trust infrastructure SDK",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="antialiased bg-background text-foreground">{children}</body>
    </html>
  );
}
