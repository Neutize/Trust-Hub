"use client";

import { useState } from "react";
import Link from "next/link";
import { useLedgerEntries, useLedgerVerify } from "@/lib/hooks/use-ledger";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { TableSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatDid, formatDate, formatHash } from "@/lib/utils/format";

const entryTypes = ["", "TRUST_PROOF", "CREDENTIAL", "DELEGATION", "REVOCATION", "TRUST_SCORE"];

export default function LedgerPage() {
  const [entryType, setEntryType] = useState("");
  const [subjectDid, setSubjectDid] = useState("");
  const { data, isLoading, error } = useLedgerEntries({
    entry_type: entryType || undefined,
    subject_did: subjectDid || undefined,
    limit: 50,
  });
  const verify = useLedgerVerify();

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Trust Ledger</h1>
          <p className="text-muted-foreground mt-1">Hash-chained append-only trust records with Merkle proofs</p>
        </div>
        <div className="flex gap-2">
          <Link href="/dashboard/ledger/scores">
            <Button variant="outline">Trust Scores</Button>
          </Link>
          <Button variant="outline" onClick={() => verify.refetch()} disabled={verify.isFetching}>
            {verify.isFetching ? "Verifying..." : "Verify Chain"}
          </Button>
        </div>
      </div>

      {verify.data && (
        <Card>
          <CardContent className="p-4">
            <div className="flex items-center gap-2">
              <Badge variant={verify.data.valid ? "success" : "destructive"}>
                {verify.data.valid ? "Chain Valid" : "Chain Invalid"}
              </Badge>
              <span className="text-sm text-muted-foreground">
                {verify.data.entries_checked} entries checked
              </span>
            </div>
          </CardContent>
        </Card>
      )}

      <div className="flex gap-4">
        <Select value={entryType} onChange={(e) => setEntryType(e.target.value)} className="max-w-xs">
          <option value="">All types</option>
          {entryTypes.filter(Boolean).map((t) => (
            <option key={t} value={t}>{t}</option>
          ))}
        </Select>
        <Input
          placeholder="Filter by subject DID..."
          value={subjectDid}
          onChange={(e) => setSubjectDid(e.target.value)}
          className="max-w-sm"
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Entries</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <TableSkeleton cols={5} />
          ) : error ? (
            <p className="text-destructive text-sm">{error.message}</p>
          ) : !data?.entries?.length ? (
            <EmptyState title="No entries" description="The trust ledger is empty." />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Seq</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Type</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Issuer</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Subject</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Hash</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Time</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Proof</th>
                  </tr>
                </thead>
                <tbody>
                  {data.entries.map((entry) => (
                    <tr key={entry.entry_id} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2">#{entry.sequence}</td>
                      <td className="py-3 px-2"><Badge variant="outline">{entry.entry_type}</Badge></td>
                      <td className="py-3 px-2 font-mono text-xs">{formatDid(entry.issuer_did, 24)}</td>
                      <td className="py-3 px-2 font-mono text-xs">{formatDid(entry.subject_did, 24)}</td>
                      <td className="py-3 px-2 font-mono text-xs">{formatHash(entry.entry_hash)}</td>
                      <td className="py-3 px-2 text-xs text-muted-foreground">{formatDate(entry.timestamp)}</td>
                      <td className="py-3 px-2">
                        <Link href={`/dashboard/ledger/proof/${entry.entry_id}`}>
                          <Button variant="ghost" size="sm">Proof</Button>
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
