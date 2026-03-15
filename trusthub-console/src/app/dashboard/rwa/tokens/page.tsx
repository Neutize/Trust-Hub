"use client";

import { useState } from "react";
import { useRWATokens, useTokenizeAsset, useRequestTransfer } from "@/lib/hooks/use-rwa";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { TableSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatDid, formatDate } from "@/lib/utils/format";

const tokenStatusVariant = (status: string) => {
  switch (status) {
    case "active": return "success" as const;
    case "frozen": return "warning" as const;
    case "redeemed": return "secondary" as const;
    default: return "outline" as const;
  }
};

export default function TokensPage() {
  const [showTokenize, setShowTokenize] = useState(false);
  const [showTransfer, setShowTransfer] = useState(false);
  const [ownerDid, setOwnerDid] = useState("");
  const [credentialId, setCredentialId] = useState("");
  const [tokenStandard, setTokenStandard] = useState("ERC-3643");
  const [chainId, setChainId] = useState("");
  const [transferCredentialId, setTransferCredentialId] = useState("");
  const [senderDid, setSenderDid] = useState("");
  const [receiverDid, setReceiverDid] = useState("");
  const [sourceJurisdiction, setSourceJurisdiction] = useState("");
  const [targetJurisdiction, setTargetJurisdiction] = useState("");
  const { data, isLoading, error } = useRWATokens({ limit: 50 });
  const tokenize = useTokenizeAsset();
  const transfer = useRequestTransfer();

  const handleTokenize = async () => {
    if (!ownerDid || !credentialId) return;
    await tokenize.mutateAsync({
      owner_did: ownerDid,
      credential_id: credentialId,
      token_standard: tokenStandard || undefined,
      chain_id: chainId || undefined,
    });
    setOwnerDid("");
    setCredentialId("");
    setTokenStandard("ERC-3643");
    setChainId("");
    setShowTokenize(false);
  };

  const handleTransfer = async () => {
    if (!transferCredentialId || !senderDid || !receiverDid || !sourceJurisdiction || !targetJurisdiction) return;
    await transfer.mutateAsync({
      asset_credential_id: transferCredentialId,
      sender_did: senderDid,
      receiver_did: receiverDid,
      source_jurisdiction: sourceJurisdiction,
      target_jurisdiction: targetJurisdiction,
    });
    setTransferCredentialId("");
    setSenderDid("");
    setReceiverDid("");
    setSourceJurisdiction("");
    setTargetJurisdiction("");
    setShowTransfer(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Tokenized Assets</h1>
          <p className="text-muted-foreground mt-1">Tokenize real-world assets and manage cross-border transfers</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => { setShowTransfer(!showTransfer); setShowTokenize(false); }}>
            {showTransfer ? "Cancel" : "Transfer"}
          </Button>
          <Button onClick={() => { setShowTokenize(!showTokenize); setShowTransfer(false); }}>
            {showTokenize ? "Cancel" : "Tokenize Asset"}
          </Button>
        </div>
      </div>

      {showTokenize && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Tokenize Asset</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Input placeholder="Owner DID" value={ownerDid} onChange={(e) => setOwnerDid(e.target.value)} />
              <Input placeholder="Credential ID" value={credentialId} onChange={(e) => setCredentialId(e.target.value)} />
              <Input placeholder="Token standard (default: ERC-3643)" value={tokenStandard} onChange={(e) => setTokenStandard(e.target.value)} />
              <Input placeholder="Chain ID (optional)" value={chainId} onChange={(e) => setChainId(e.target.value)} />
            </div>
            <Button className="mt-4" onClick={handleTokenize} disabled={tokenize.isPending}>
              {tokenize.isPending ? "Tokenizing..." : "Tokenize"}
            </Button>
          </CardContent>
        </Card>
      )}

      {showTransfer && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Request Cross-Border Transfer</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Input placeholder="Asset credential ID" value={transferCredentialId} onChange={(e) => setTransferCredentialId(e.target.value)} />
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

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Tokens ({data?.total ?? 0})</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <TableSkeleton cols={6} />
          ) : error ? (
            <p className="text-destructive text-sm">Failed to load tokens: {error.message}</p>
          ) : !data?.tokens?.length ? (
            <EmptyState
              title="No tokens"
              description="Tokenize your first real-world asset to get started."
              action={{ label: "Tokenize Asset", onClick: () => setShowTokenize(true) }}
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Token ID</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Owner</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Credential</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Standard</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Status</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Created</th>
                  </tr>
                </thead>
                <tbody>
                  {data.tokens.map((t) => (
                    <tr key={t.token_id} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2 font-mono text-xs">{t.token_id}</td>
                      <td className="py-3 px-2 font-mono text-xs">{formatDid(t.owner_did, 24)}</td>
                      <td className="py-3 px-2 font-mono text-xs">{t.credential_id}</td>
                      <td className="py-3 px-2"><Badge variant="outline">{t.token_standard}</Badge></td>
                      <td className="py-3 px-2"><Badge variant={tokenStatusVariant(t.status)}>{t.status}</Badge></td>
                      <td className="py-3 px-2 text-xs text-muted-foreground">{formatDate(t.created_at)}</td>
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
