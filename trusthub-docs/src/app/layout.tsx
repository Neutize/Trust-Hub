import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  metadataBase: new URL("https://docs.universaltrusthub.com"),
  title: { default: "Universal Trust Hub documentation", template: "%s | Universal Trust Hub docs" },
  description: "Developer documentation for the Trust Hub SDK, gateway and console",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="antialiased bg-background text-foreground">{children}</body>
    </html>
  );
}
