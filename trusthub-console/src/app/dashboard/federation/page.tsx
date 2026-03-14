"use client";

import Link from "next/link";
import { useOrgs } from "@/lib/hooks/use-org";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { TableSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";

export default function FederationPage() {
  const { data, isLoading } = useOrgs();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Federation</h1>
        <p className="text-muted-foreground mt-1">Cross-organization trust management</p>
      </div>

      <Card>
        <CardHeader><CardTitle className="text-lg">Organizations</CardTitle></CardHeader>
        <CardContent>
          {isLoading ? <TableSkeleton cols={3} /> : !data?.organizations?.length ? (
            <EmptyState title="No organizations" description="Create DIDs to register organizations." />
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border">
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">Organization</th>
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">DIDs</th>
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">Federation</th>
                </tr>
              </thead>
              <tbody>
                {data.organizations.map((org) => (
                  <tr key={org.org_id} className="border-b border-border hover:bg-muted/50">
                    <td className="py-3 px-2 font-medium">{org.org_id}</td>
                    <td className="py-3 px-2"><Badge variant="secondary">{org.did_count}</Badge></td>
                    <td className="py-3 px-2">
                      <Link href={`/dashboard/federation/${org.org_id}`}>
                        <Button variant="ghost" size="sm">Configure</Button>
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
