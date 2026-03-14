"use client";

import { useState } from "react";
import Link from "next/link";
import { useDids } from "@/lib/hooks/use-identity";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { TableSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatDid } from "@/lib/utils/format";

export default function IdentityPage() {
  const [orgFilter, setOrgFilter] = useState("");
  const { data, isLoading, error } = useDids(orgFilter ? { org: orgFilter } : undefined);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Identity</h1>
          <p className="text-muted-foreground mt-1">Manage decentralized identifiers (DIDs)</p>
        </div>
        <Link href="/dashboard/identity/new">
          <Button>Create DID</Button>
        </Link>
      </div>

      <div className="flex gap-4">
        <Input
          placeholder="Filter by organization..."
          value={orgFilter}
          onChange={(e) => setOrgFilter(e.target.value)}
          className="max-w-xs"
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">DIDs ({data?.total ?? 0})</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <TableSkeleton />
          ) : error ? (
            <p className="text-destructive text-sm">Failed to load DIDs: {error.message}</p>
          ) : !data?.dids?.length ? (
            <EmptyState
              title="No DIDs found"
              description="Create your first decentralized identifier to get started."
              action={{ label: "Create DID", onClick: () => window.location.href = "/dashboard/identity/new" }}
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">DID</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Entity Type</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Security Level</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {data.dids.map((d) => (
                    <tr key={d.did} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2">
                        <Link href={`/dashboard/identity/${encodeURIComponent(d.did)}`} className="text-blue-500 hover:underline font-mono text-xs">
                          {formatDid(d.did, 48)}
                        </Link>
                      </td>
                      <td className="py-3 px-2">
                        <Badge variant="secondary">{d.entity_type ?? "agent"}</Badge>
                      </td>
                      <td className="py-3 px-2">
                        <Badge variant="outline">Level {d.security_level ?? 3}</Badge>
                      </td>
                      <td className="py-3 px-2">
                        <Link href={`/dashboard/identity/${encodeURIComponent(d.did)}`}>
                          <Button variant="ghost" size="sm">View</Button>
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
