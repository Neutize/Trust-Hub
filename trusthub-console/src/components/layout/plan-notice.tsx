"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { PLAN_REQUIRED_EVENT } from "@/lib/api-client";

/** Says why a page is empty when the gateway refuses it because of the plan. */
export function PlanNotice() {
  const pathname = usePathname();
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    const show = (e: Event) => setMessage((e as CustomEvent<string>).detail);
    window.addEventListener(PLAN_REQUIRED_EVENT, show);
    return () => {
      window.removeEventListener(PLAN_REQUIRED_EVENT, show);
      setMessage(null);
    };
  }, [pathname]);

  if (!message) return null;
  return (
    <div role="status" className="mb-6 rounded-md border border-border bg-muted p-4 text-sm">
      {message}{" "}
      <Link href="/dashboard/billing" className="font-medium underline">See plans</Link>
    </div>
  );
}
