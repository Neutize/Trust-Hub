"use client";

import { useState } from "react";
import { useRequestTransfer, useTransferProof, useGovernanceRecords } from "@/lib/hooks/use-rwa";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { TableSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatDid, formatDate } from "@/lib/utils/format";

const transferStatusVariant = (status: string) => {
  switch (status) {
    case "completed": return "success" as const;
    case "approved":
    case "cleared": return "success" as const;
    case "pending": return "warning" as const;
    case "denied":
    case "blocked": return "destructive" as const;
    default: return "outline" as const;
  }
};

export default function TransfersPage() {
  const [showForm, setShowForm] = useState(false);
  const [proofTransferId, setProofTransferId] = useState("");
  const [assetCredentialId, setAssetCredentialId] = useState("");
  const [senderDid, setSenderDid] = useState("");
  const [receiverDid, setReceiverDid] = useState("");
  const [sourceJurisdiction, setSourceJurisdiction] = useState("");
  const [targetJurisdiction, setTargetJurisdiction] = useState("");

  const governance = useGovernanceRecords({ record_type: "transfer_requested", limit: 50 });
  const transfer = useRequestTransfer();
  const proof = useTransferProof(proofTransferId);

  const handleTransfer = async () => {
    if (!assetCredentialId || !senderDid || !receiverDid || !sourceJurisdiction || !targetJurisdiction) return;
    await transfer.mutateAsync({
      asset_credential_id: assetCredentialId,
      sender_did: senderDid,
      receiver_did: receiverDid,
      source_jurisdiction: sourceJurisdiction,
      target_jurisdiction: targetJurisdiction,
    });
    setAssetCredentialId("");
    setSenderDid("");
    setReceiverDid("");
    setSourceJurisdiction("");
    setTargetJurisdiction("");
    setShowForm(false);
  };

  const records = governance.data?.records ?? [];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Transfers</h1>
          <p className="text-muted-foreground mt-1">Cross-border asset transfers with compliance verification</p>
        </div>
        <Button onClick={() => setShowForm(!showForm)}>
          {showForm ? "Cancel" : "Request Transfer"}
        </Button>
      </div>

      {showForm && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Request Transfer</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Input placeholder="Asset credential ID" value={assetCredentialId} onChange={(e) => setAssetCredentialId(e.target.value)} />
              <Input placeholder="Sender DID" value={senderDid} onChange={(e) => setSenderDid(e.target.value)} />
              <Input placeholder="Receiver DID" value={receiverDid} onChange={(e) => setReceiverDid(e.target.value)} />
              <Input placeholder="Source jurisdiction" value={sourceJurisdiction} onChange={(e) => setSourceJurisdiction(e.target.value)} />
              <Input placeholder="Target jurisdiction" value={targetJurisdiction} onChange={(e) => setTargetJurisdiction(e.target.value)} />
            </div>
            <Button className="mt-4" onClick={handleTransfer} disabled={transfer.isPending}>
              {transfer.isPending ? "Requesting..." : "Request Transfer"}
            </Button>
          </CardContent>
        </Card>
      )}

      {proofTransferId && proof.data && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Compliance Proof</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
              <div>
                <p className="text-sm text-muted-foreground">Credential</p>
                <p className="text-xs font-mono">{proof.data.credential_id}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Federation Verified</p>
                <Badge variant={proof.data.federation_verified ? "success" : "destructive"}>
                  {proof.data.federation_verified ? "Yes" : "No"}
                </Badge>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Route</p>
                <p className="text-sm">{proof.data.source_jurisdiction} -&gt; {proof.data.target_jurisdiction}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Generated</p>
                <p className="text-sm">{formatDate(proof.data.generated_at)}</p>
              </div>
            </div>
            <Button variant="ghost" size="sm" onClick={() => setProofTransferId("")}>Close</Button>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Transfer History</CardTitle>
        </CardHeader>
        <CardContent>
          {governance.isLoading ? (
            <TableSkeleton cols={5} />
          ) : governance.error ? (
            <p className="text-destructive text-sm">Failed to load transfers: {governance.error.message}</p>
          ) : !records.length ? (
            <EmptyState
              title="No transfers"
              description="No cross-border transfers have been requested yet."
              action={{ label: "Request Transfer", onClick: () => setShowForm(true) }}
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Record ID</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Type</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Actor</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Jurisdiction</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Created</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {records.map((r) => (
                    <tr key={r.record_id} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2 font-mono text-xs">{r.record_id}</td>
                      <td className="py-3 px-2"><Badge variant="outline">{r.record_type}</Badge></td>
                      <td className="py-3 px-2 font-mono text-xs">{formatDid(r.actor_did, 24)}</td>
                      <td className="py-3 px-2">{r.jurisdiction}</td>
                      <td className="py-3 px-2 text-xs text-muted-foreground">{formatDate(r.created_at)}</td>
                      <td className="py-3 px-2">
                        <Button variant="ghost" size="sm" onClick={() => setProofTransferId(r.subject_id)}>
                          View Proof
                        </Button>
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
