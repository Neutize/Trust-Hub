"use client";

import { usePathname } from "next/navigation";
import { useTheme } from "next-themes";
import { Button } from "@/components/ui/button";

const titles: Record<string, string> = {
  "/dashboard": "Overview",
  "/dashboard/identity": "Identity Management",
  "/dashboard/ledger": "Trust Ledger",
  "/dashboard/credentials": "Credentials",
  "/dashboard/policy": "Policy Engine",
  "/dashboard/audit": "Audit Log",
  "/dashboard/federation": "Federation",
  "/dashboard/settings": "Settings",
};

export function Header() {
  const pathname = usePathname();
  const { theme, setTheme } = useTheme();

  const title = Object.entries(titles).find(([path]) =>
    path === "/dashboard" ? pathname === path : pathname.startsWith(path)
  )?.[1] || "Trust Hub Console";

  return (
    <header className="h-14 border-b border-border flex items-center justify-between px-6 bg-background">
      <h2 className="text-lg font-semibold">{title}</h2>
      <div className="flex items-center gap-2">
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
        >
          {theme === "dark" ? "Light" : "Dark"}
        </Button>
      </div>
    </header>
  );
}
