"use client";

import { use } from "react";
import { useRouter } from "next/navigation";
import { useMerkleProof, useMerkleRoot } from "@/lib/hooks/use-ledger";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { CopyButton } from "@/components/shared/copy-button";
import { formatHash } from "@/lib/utils/format";
import { CardSkeleton } from "@/components/shared/loading-skeleton";

export default function MerkleProofPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const router = useRouter();
  const { data: proof, isLoading, error } = useMerkleProof(id);
  const { data: rootData } = useMerkleRoot();

  if (isLoading) return <CardSkeleton />;
  if (error) return <p className="text-destructive">Failed to load proof: {error.message}</p>;
  if (!proof) return <p className="text-muted-foreground">No proof found</p>;

  const rootMatches = rootData && proof.root_hash === rootData.merkle_root;

  return (
    <div className="space-y-6">
      <div>
        <Button variant="ghost" size="sm" onClick={() => router.back()} className="mb-2">
          &larr; Back
        </Button>
        <h1 className="text-2xl font-bold">Merkle Inclusion Proof</h1>
        <p className="text-muted-foreground mt-1">Entry: {id}</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Proof Details</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <p className="text-sm text-muted-foreground">Leaf Hash</p>
              <div className="flex items-center gap-2">
                <code className="text-xs break-all">{proof.leaf_hash}</code>
                <CopyButton text={proof.leaf_hash} />
              </div>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Root Hash</p>
              <div className="flex items-center gap-2">
                <code className="text-xs break-all">{proof.root_hash}</code>
                <CopyButton text={proof.root_hash} />
                {rootMatches !== undefined && (
                  <Badge variant={rootMatches ? "success" : "destructive"}>
                    {rootMatches ? "Matches Current Root" : "Root Mismatch"}
                  </Badge>
                )}
              </div>
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Leaf Index</p>
              <p>{proof.leaf_index} of {proof.tree_size}</p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Proof Path ({proof.proof_hashes.length} nodes)</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <div className="flex items-center gap-2 p-2 bg-trust-high/10 rounded">
                <Badge variant="success">Leaf</Badge>
                <code className="text-xs">{formatHash(proof.leaf_hash, 24)}</code>
              </div>
              {proof.proof_hashes.map((hash, i) => (
                <div key={i} className="flex items-center gap-2 p-2 bg-muted rounded ml-4">
                  <Badge variant="outline">{proof.directions[i]}</Badge>
                  <code className="text-xs">{formatHash(hash, 24)}</code>
                </div>
              ))}
              <div className="flex items-center gap-2 p-2 bg-primary/10 rounded">
                <Badge>Root</Badge>
                <code className="text-xs">{formatHash(proof.root_hash, 24)}</code>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
