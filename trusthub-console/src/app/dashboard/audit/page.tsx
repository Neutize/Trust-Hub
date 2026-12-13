"use client";

import { useState } from "react";
import Link from "next/link";
import { useAuditEntries, useAuditVerify } from "@/lib/hooks/use-audit";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { TableSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatDid, formatDate, formatHash } from "@/lib/utils/format";

export default function AuditPage() {
  const [agentDid, setAgentDid] = useState("");
  const [action, setAction] = useState("");
  const [result, setResult] = useState("");
  const { data, isLoading, error } = useAuditEntries({
    agent_did: agentDid || undefined,
    action: action || undefined,
    result: result || undefined,
    limit: 50,
  });
  const verify = useAuditVerify();

  const resultBadge = (r: string) => {
    const v = r === "success" ? "success" : r === "failure" || r === "error" ? "destructive" : "secondary";
    return <Badge variant={v}>{r}</Badge>;
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Audit Log</h1>
          <p className="text-muted-foreground mt-1">SHA3-256 hash-chained tamper-evident audit trail</p>
        </div>
        <div className="flex gap-2">
          <Link href="/dashboard/audit/stats"><Button variant="outline">Stats</Button></Link>
          <Button variant="outline" onClick={() => verify.refetch()} disabled={verify.isFetching}>
            {verify.isFetching ? "Verifying..." : "Verify Chain"}
          </Button>
        </div>
      </div>

      {verify.data && (
        <Card>
          <CardContent className="p-4">
            <Badge variant={verify.data.valid ? "success" : "destructive"}>
              {verify.data.valid ? "Chain Valid" : "Chain Invalid"}
            </Badge>
            <span className="text-sm text-muted-foreground ml-2">{verify.data.entries_checked} entries checked</span>
          </CardContent>
        </Card>
      )}

      <div className="flex gap-4 flex-wrap">
        <Input placeholder="Agent DID..." value={agentDid} onChange={(e) => setAgentDid(e.target.value)} className="max-w-xs" />
        <Input placeholder="Action..." value={action} onChange={(e) => setAction(e.target.value)} className="max-w-xs" />
        <Select value={result} onChange={(e) => setResult(e.target.value)} className="max-w-xs">
          <option value="">All results</option>
          <option value="success">Success</option>
          <option value="failure">Failure</option>
          <option value="error">Error</option>
          <option value="started">Started</option>
          <option value="decided">Decided</option>
        </Select>
      </div>

      <Card>
        <CardHeader><CardTitle className="text-lg">Entries</CardTitle></CardHeader>
        <CardContent>
          {isLoading ? <TableSkeleton cols={5} /> : error ? (
            <p className="text-destructive text-sm">{error.message}</p>
          ) : !data?.entries?.length ? (
            <EmptyState title="No audit entries" description="No audit records found matching your filters." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Time</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Agent</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Action</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Result</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Hash</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Detail</th>
                  </tr>
                </thead>
                <tbody>
                  {data.entries.map((entry) => (
                    <tr key={entry.entry_id} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2 text-xs text-muted-foreground">{formatDate(entry.timestamp)}</td>
                      <td className="py-3 px-2 font-mono text-xs">{formatDid(entry.agent_did, 24)}</td>
                      <td className="py-3 px-2">{entry.action}</td>
                      <td className="py-3 px-2">{resultBadge(entry.result)}</td>
                      <td className="py-3 px-2 font-mono text-xs">{formatHash(entry.entry_hash || "")}</td>
                      <td className="py-3 px-2">
                        <Link href={`/dashboard/audit/${entry.entry_id}`}>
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
