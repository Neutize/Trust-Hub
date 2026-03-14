"use client";

import { use } from "react";
import { useRouter } from "next/navigation";
import { useAuditEntry } from "@/lib/hooks/use-audit";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { JsonViewer } from "@/components/shared/json-viewer";
import { CopyButton } from "@/components/shared/copy-button";
import { CardSkeleton } from "@/components/shared/loading-skeleton";

export default function AuditDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const router = useRouter();
  const { data, isLoading, error } = useAuditEntry(id);

  if (isLoading) return <CardSkeleton />;
  if (error) return <p className="text-destructive">{error.message}</p>;

  const entry = data?.entry;
  if (!entry) return <p>Not found</p>;

  return (
    <div className="space-y-6">
      <Button variant="ghost" size="sm" onClick={() => router.back()}>&larr; Back</Button>
      <h1 className="text-2xl font-bold">Audit Entry</h1>

      <Card>
        <CardHeader><CardTitle className="text-lg">Details</CardTitle></CardHeader>
        <CardContent className="space-y-3 text-sm">
          <div className="flex justify-between"><span className="text-muted-foreground">Entry ID</span><div className="flex items-center gap-1"><code>{entry.entry_id}</code><CopyButton text={entry.entry_id} /></div></div>
          <div className="flex justify-between"><span className="text-muted-foreground">Agent</span><code>{entry.agent_did}</code></div>
          {entry.peer_did && <div className="flex justify-between"><span className="text-muted-foreground">Peer</span><code>{entry.peer_did}</code></div>}
          <div className="flex justify-between"><span className="text-muted-foreground">Action</span><span>{entry.action}</span></div>
          <div className="flex justify-between"><span className="text-muted-foreground">Result</span><Badge variant={entry.result === "success" ? "success" : "destructive"}>{entry.result}</Badge></div>
          <div className="flex justify-between"><span className="text-muted-foreground">Time</span><span>{new Date(entry.timestamp).toLocaleString()}</span></div>
          {entry.entry_hash && <div className="flex justify-between"><span className="text-muted-foreground">Hash</span><code className="text-xs break-all">{entry.entry_hash}</code></div>}
          {entry.previous_hash && <div className="flex justify-between"><span className="text-muted-foreground">Previous Hash</span><code className="text-xs break-all">{entry.previous_hash}</code></div>}
        </CardContent>
      </Card>

      {entry.metadata && Object.keys(entry.metadata).length > 0 && (
        <Card>
          <CardHeader><CardTitle className="text-lg">Metadata</CardTitle></CardHeader>
          <CardContent><JsonViewer data={entry.metadata} /></CardContent>
        </Card>
      )}
    </div>
  );
}
