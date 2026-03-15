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
  const [credentialId, setCredentialId] = useState("");
  const [tokenStandard, setTokenStandard] = useState("");
  const [valuation, setValuation] = useState("");
  const [currency, setCurrency] = useState("USD");
  const [transferTokenId, setTransferTokenId] = useState("");
  const [toDid, setToDid] = useState("");
  const [toJurisdiction, setToJurisdiction] = useState("");
  const { data, isLoading, error } = useRWATokens({ limit: 50 });
  const tokenize = useTokenizeAsset();
  const transfer = useRequestTransfer();

  const handleTokenize = async () => {
    if (!credentialId || !tokenStandard || !valuation) return;
    await tokenize.mutateAsync({ credential_id: credentialId, token_standard: tokenStandard, valuation: Number(valuation), currency });
    setCredentialId("");
    setTokenStandard("");
    setValuation("");
    setShowTokenize(false);
  };

  const handleTransfer = async () => {
    if (!transferTokenId || !toDid || !toJurisdiction) return;
    await transfer.mutateAsync({ token_id: transferTokenId, to_did: toDid, to_jurisdiction: toJurisdiction });
    setTransferTokenId("");
    setToDid("");
    setToJurisdiction("");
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
              <Input placeholder="Credential ID" value={credentialId} onChange={(e) => setCredentialId(e.target.value)} />
              <Input placeholder="Token standard (e.g. ERC-3643)" value={tokenStandard} onChange={(e) => setTokenStandard(e.target.value)} />
              <Input placeholder="Valuation" type="number" value={valuation} onChange={(e) => setValuation(e.target.value)} />
              <Input placeholder="Currency" value={currency} onChange={(e) => setCurrency(e.target.value)} />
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
            <CardTitle className="text-lg">Request Transfer</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <Input placeholder="Token ID" value={transferTokenId} onChange={(e) => setTransferTokenId(e.target.value)} />
              <Input placeholder="Recipient DID" value={toDid} onChange={(e) => setToDid(e.target.value)} />
              <Input placeholder="Target jurisdiction" value={toJurisdiction} onChange={(e) => setToJurisdiction(e.target.value)} />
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
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Asset Type</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Owner</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Valuation</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Standard</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Status</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Created</th>
                  </tr>
                </thead>
                <tbody>
                  {data.tokens.map((t) => (
                    <tr key={t.token_id} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2 font-mono text-xs">{t.token_id}</td>
                      <td className="py-3 px-2"><Badge variant="secondary">{t.asset_type}</Badge></td>
                      <td className="py-3 px-2 font-mono text-xs">{formatDid(t.owner_did, 24)}</td>
                      <td className="py-3 px-2">{t.valuation.toLocaleString()} {t.currency}</td>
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
