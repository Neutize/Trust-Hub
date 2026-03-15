"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils/cn";

const navItems = [
  { label: "Overview", href: "/dashboard", icon: "grid" },
  { label: "Identity", href: "/dashboard/identity", icon: "fingerprint" },
  { label: "Trust Ledger", href: "/dashboard/ledger", icon: "link" },
  { label: "Credentials", href: "/dashboard/credentials", icon: "award" },
  { label: "Policy", href: "/dashboard/policy", icon: "shield" },
  { label: "Audit", href: "/dashboard/audit", icon: "scroll" },
  { label: "Federation", href: "/dashboard/federation", icon: "globe" },
  { label: "Billing", href: "/dashboard/billing", icon: "creditcard" },
  { label: "Settings", href: "/dashboard/settings", icon: "settings" },
];

const iconMap: Record<string, string> = {
  grid: "M3 3h7v7H3V3zm11 0h7v7h-7V3zm-11 11h7v7H3v-7zm11 0h7v7h-7v-7z",
  fingerprint: "M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-1 17.93c-3.94-.49-7-3.85-7-7.93 0-.62.08-1.22.21-1.79L9 15v1c0 1.1.9 2 2 2v1.93z",
  link: "M10 13a5 5 0 007.54.54l3-3a5 5 0 00-7.07-7.07l-1.72 1.71",
  award: "M12 15l-2 5h4l-2-5zm-3.5-3a5.5 5.5 0 1011 0 5.5 5.5 0 00-11 0z",
  shield: "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z",
  scroll: "M8 21h12a2 2 0 002-2v-2H10v2a2 2 0 01-2 2zm0 0a2 2 0 01-2-2V5a2 2 0 012-2h8l4 4v12",
  globe: "M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-1 17.93c-3.95-.49-7-3.85-7-7.93h4c0 2.03.94 3.84 2.41 5.03",
  creditcard: "M1 4h22v16H1V4zm0 4h22M5 12h4",
  settings: "M12 8a4 4 0 100 8 4 4 0 000-8zm-9.46 2a9.96 9.96 0 010-2l2.04-1.59a7.96 7.96 0 011-1.73L4.56 3.64a10 10 0 011.73-1L8.5 4.2A8 8 0 0110 3.54V1.5",
};

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="hidden lg:flex lg:flex-col w-64 border-r border-sidebar-border bg-sidebar">
      <div className="p-6 border-b border-sidebar-border">
        <Link href="/dashboard" className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
            <span className="text-primary-foreground font-bold text-sm">TH</span>
          </div>
          <div>
            <h1 className="font-bold text-sidebar-foreground">Trust Hub</h1>
            <p className="text-xs text-muted-foreground">Console</p>
          </div>
        </Link>
      </div>
      <nav className="flex-1 p-4 space-y-1">
        {navItems.map((item) => {
          const isActive =
            item.href === "/dashboard"
              ? pathname === "/dashboard"
              : pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-3 px-3 py-2 rounded-md text-sm font-medium transition-colors",
                isActive
                  ? "bg-sidebar-accent text-sidebar-foreground"
                  : "text-muted-foreground hover:text-sidebar-foreground hover:bg-sidebar-accent"
              )}
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d={iconMap[item.icon] || iconMap.grid} />
              </svg>
              {item.label}
            </Link>
          );
        })}
      </nav>
      <div className="p-4 border-t border-sidebar-border">
        <p className="text-xs text-muted-foreground">Trust Hub SDK v0.1.0</p>
      </div>
    </aside>
  );
}
