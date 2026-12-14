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
  { label: "Approvals", href: "/dashboard/approvals", icon: "check" },
  { label: "Audit", href: "/dashboard/audit", icon: "scroll" },
  { label: "Federation", href: "/dashboard/federation", icon: "globe" },
  { label: "ADR", href: "/dashboard/adr", icon: "radar" },
  { label: "Skill ID", href: "/dashboard/skillid", icon: "cpu" },
  { label: "AARTS", href: "/dashboard/aarts", icon: "lock" },
  { label: "Beacon", href: "/dashboard/beacon", icon: "radio" },
  { label: "Billing", href: "/dashboard/billing", icon: "creditcard" },
  { label: "Settings", href: "/dashboard/settings", icon: "settings" },
];

const tokenizationItems = [
  { label: "Overview", href: "/dashboard/rwa", icon: "coins" },
  { label: "Jurisdictions", href: "/dashboard/rwa/jurisdictions", icon: "globe" },
  { label: "Credentials", href: "/dashboard/rwa/credentials", icon: "award" },
  { label: "Tokens", href: "/dashboard/rwa/tokens", icon: "coins" },
  { label: "Transfers", href: "/dashboard/rwa/transfers", icon: "transfer" },
];

const iconMap: Record<string, string> = {
  grid: "M3 3h7v7H3V3zm11 0h7v7h-7V3zm-11 11h7v7H3v-7zm11 0h7v7h-7v-7z",
  fingerprint: "M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-1 17.93c-3.94-.49-7-3.85-7-7.93 0-.62.08-1.22.21-1.79L9 15v1c0 1.1.9 2 2 2v1.93z",
  link: "M10 13a5 5 0 007.54.54l3-3a5 5 0 00-7.07-7.07l-1.72 1.71",
  award: "M12 15l-2 5h4l-2-5zm-3.5-3a5.5 5.5 0 1011 0 5.5 5.5 0 00-11 0z",
  shield: "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z",
  check: "M22 11.08V12a10 10 0 11-5.93-9.14M22 4L12 14.01l-3-3",
  scroll: "M8 21h12a2 2 0 002-2v-2H10v2a2 2 0 01-2 2zm0 0a2 2 0 01-2-2V5a2 2 0 012-2h8l4 4v12",
  globe: "M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-1 17.93c-3.95-.49-7-3.85-7-7.93h4c0 2.03.94 3.84 2.41 5.03",
  creditcard: "M1 4h22v16H1V4zm0 4h22M5 12h4",
  settings: "M12 8a4 4 0 100 8 4 4 0 000-8zm-9.46 2a9.96 9.96 0 010-2l2.04-1.59a7.96 7.96 0 011-1.73L4.56 3.64a10 10 0 011.73-1L8.5 4.2A8 8 0 0110 3.54V1.5",
  radar: "M12 12m-1 0a1 1 0 102 0 1 1 0 10-2 0M12 7a5 5 0 015 5M12 2a10 10 0 0110 10",
  cpu: "M6 4h12v16H6V4zm-2 4h2m-2 4h2m-2 4h2m14-8h-2m2 4h-2m2 4h-2M10 4V2m4 2V2m-4 18v-2m4 2v-2",
  lock: "M19 11H5a2 2 0 00-2 2v7a2 2 0 002 2h14a2 2 0 002-2v-7a2 2 0 00-2-2zM7 11V7a5 5 0 0110 0v4",
  radio: "M12 12m-2 0a2 2 0 104 0 2 2 0 10-4 0M16.24 7.76a6 6 0 010 8.49m-8.48-8.49a6 6 0 000 8.49M20.48 3.51a11 11 0 010 16.97m-16.96 0a11 11 0 010-16.97",
  coins: "M12 2a8 8 0 100 16 8 8 0 000-16zm0 4v4l3 3",
  transfer: "M17 1l4 4-4 4M3 5h18M7 23l-4-4 4-4M21 19H3",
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
      <nav className="flex-1 p-4 space-y-1 overflow-y-auto">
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
        <div className="pt-4 pb-1">
          <p className="px-3 text-xs font-semibold text-muted-foreground uppercase tracking-wider">Tokenization</p>
        </div>
        {tokenizationItems.map((item) => {
          const isActive = item.href === "/dashboard/rwa"
            ? pathname === "/dashboard/rwa"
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
