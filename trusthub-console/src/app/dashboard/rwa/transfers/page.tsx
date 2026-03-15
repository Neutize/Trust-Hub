"use client";

import { useState } from "react";
import { useRequestTransfer, useTransferProof } from "@/lib/hooks/use-rwa";
import { useQuery } from "@tanstack/react-query";
import { rwaApi } from "@/lib/api/rwa";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { TableSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatDid, formatDate } from "@/lib/utils/format";
import type { TransferDecision } from "@/lib/types/rwa";

const transferStatusVariant = (status: string) => {
  switch (status) {
    case "completed": return "success" as const;
    case "approved": return "success" as const;
    case "pending": return "warning" as const;
    case "denied": return "destructive" as const;
    default: return "outline" as const;
  }
};

export default function TransfersPage() {
  const [showForm, setShowForm] = useState(false);
  const [proofTransferId, setProofTransferId] = useState("");
  const [tokenId, setTokenId] = useState("");
  const [toDid, setToDid] = useState("");
  const [toJurisdiction, setToJurisdiction] = useState("");

  const { data, isLoading, error } = useQuery({
    queryKey: ["rwa", "transfers-list"],
    queryFn: () => rwaApi.listGovernanceRecords({ limit: 50 }),
  });

  const transfer = useRequestTransfer();
  const proof = useTransferProof(proofTransferId);

  const handleTransfer = async () => {
    if (!tokenId || !toDid || !toJurisdiction) return;
    await transfer.mutateAsync({ token_id: tokenId, to_did: toDid, to_jurisdiction: toJurisdiction });
    setTokenId("");
    setToDid("");
    setToJurisdiction("");
    setShowForm(false);
  };

  // Cast governance records as transfer-like data for display
  const transfers = (data?.records ?? []) as unknown as TransferDecision[];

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
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <Input placeholder="Token ID" value={tokenId} onChange={(e) => setTokenId(e.target.value)} />
              <Input placeholder="Recipient DID" value={toDid} onChange={(e) => setToDid(e.target.value)} />
              <Input placeholder="Target jurisdiction" value={toJurisdiction} onChange={(e) => setToJurisdiction(e.target.value)} />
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
                <p className="text-sm text-muted-foreground">Rules Evaluated</p>
                <p className="text-xl font-bold">{proof.data.rules_evaluated}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Rules Passed</p>
                <p className="text-xl font-bold">{proof.data.rules_passed}</p>
              </div>
              <div>
                <p className="text-sm text-muted-foreground">Valid</p>
                <Badge variant={proof.data.valid ? "success" : "destructive"}>
                  {proof.data.valid ? "Yes" : "No"}
                </Badge>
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
          {isLoading ? (
            <TableSkeleton cols={6} />
          ) : error ? (
            <p className="text-destructive text-sm">Failed to load transfers: {error.message}</p>
          ) : !transfers.length ? (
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
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Transfer ID</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">From</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">To</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Jurisdictions</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Status</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {transfers.map((t) => (
                    <tr key={t.transfer_id} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2 font-mono text-xs">{t.transfer_id}</td>
                      <td className="py-3 px-2 font-mono text-xs">{formatDid(t.from_did, 24)}</td>
                      <td className="py-3 px-2 font-mono text-xs">{formatDid(t.to_did, 24)}</td>
                      <td className="py-3 px-2 text-xs">{t.from_jurisdiction} → {t.to_jurisdiction}</td>
                      <td className="py-3 px-2">
                        <Badge variant={transferStatusVariant(t.status)}>{t.status}</Badge>
                      </td>
                      <td className="py-3 px-2">
                        <Button variant="ghost" size="sm" onClick={() => setProofTransferId(t.transfer_id)}>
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
