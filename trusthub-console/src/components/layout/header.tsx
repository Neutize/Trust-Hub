"use client";

import { usePathname } from "next/navigation";
import { useTheme } from "next-themes";
import { Button } from "@/components/ui/button";
import { useSession } from "@/lib/hooks/use-billing";

const titles: Record<string, string> = {
  "/dashboard": "Overview",
  "/dashboard/identity": "Identity Management",
  "/dashboard/ledger": "Trust Ledger",
  "/dashboard/credentials": "Credentials",
  "/dashboard/policy": "Policy Engine",
  "/dashboard/approvals": "Approvals",
  "/dashboard/audit": "Audit Log",
  "/dashboard/federation": "Federation",
  "/dashboard/billing": "Billing",
  "/dashboard/settings": "Settings",
};

export function Header() {
  const pathname = usePathname();
  const { resolvedTheme: theme, setTheme } = useTheme();
  const { data: session } = useSession();

  const signOut = async () => {
    await fetch("/api/auth/logout", { method: "POST" });
    window.location.assign("/login");
  };

  const title = Object.entries(titles).find(([path]) =>
    path === "/dashboard" ? pathname === path : pathname.startsWith(path)
  )?.[1] || "Trust Hub Console";

  return (
    <header className="h-14 border-b border-border flex items-center justify-between px-6 bg-background">
      <h2 className="text-lg font-semibold">{title}</h2>
      <div className="flex items-center gap-2">
        {session && <span className="text-sm text-muted-foreground">{session.org_id}</span>}
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
        >
          {/* The server does not know the theme, so CSS picks the word */}
          <span className="dark:hidden">Dark</span>
          <span className="hidden dark:inline">Light</span>
        </Button>
        <Button variant="ghost" size="sm" onClick={signOut}>
          Sign out
        </Button>
      </div>
    </header>
  );
}
