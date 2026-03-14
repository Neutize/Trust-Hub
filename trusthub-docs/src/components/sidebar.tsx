"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { docSections } from "@/lib/docs";
import { clsx } from "clsx";

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="hidden lg:block w-64 shrink-0 border-r border-sidebar-border bg-sidebar overflow-y-auto h-[calc(100vh-56px)] sticky top-14">
      <nav className="p-4 space-y-6">
        {docSections.map((section) => (
          <div key={section.title}>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground mb-2">
              {section.title}
            </h3>
            <ul className="space-y-1">
              {section.pages.map((page) => {
                const href = `/docs/${page.slug}`;
                const isActive = pathname === href;
                return (
                  <li key={page.slug}>
                    <Link
                      href={href}
                      className={clsx(
                        "block px-3 py-1.5 rounded-md text-sm transition-colors",
                        isActive
                          ? "bg-primary/10 text-primary font-medium"
                          : "text-muted-foreground hover:text-foreground hover:bg-muted"
                      )}
                    >
                      {page.title}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>
    </aside>
  );
}
