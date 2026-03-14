"use client";

import { use } from "react";
import { useRouter } from "next/navigation";
import { useDid, useDeactivateDid } from "@/lib/hooks/use-identity";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { JsonViewer } from "@/components/shared/json-viewer";
import { CopyButton } from "@/components/shared/copy-button";
import { CardSkeleton } from "@/components/shared/loading-skeleton";

export default function DIDDetailPage({ params }: { params: Promise<{ did: string }> }) {
  const { did: encodedDid } = use(params);
  const did = decodeURIComponent(encodedDid);
  const router = useRouter();
  const { data, isLoading, error } = useDid(did);
  const deactivate = useDeactivateDid();

  if (isLoading) return <CardSkeleton />;
  if (error) return <p className="text-destructive">Failed to load DID: {error.message}</p>;

  const doc = data?.document;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <Button variant="ghost" size="sm" onClick={() => router.back()} className="mb-2">
            &larr; Back
          </Button>
          <h1 className="text-2xl font-bold">DID Detail</h1>
        </div>
        <Button
          variant="destructive"
          size="sm"
          onClick={async () => {
            if (confirm("Deactivate this DID?")) {
              await deactivate.mutateAsync(did);
              router.push("/dashboard/identity");
            }
          }}
          disabled={deactivate.isPending}
        >
          Deactivate
        </Button>
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="text-lg font-mono break-all">{did}</CardTitle>
            <CopyButton text={did} />
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          {doc?.trust_hub && (
            <div className="flex gap-2 flex-wrap">
              <Badge variant="secondary">Org: {doc.trust_hub.org}</Badge>
              <Badge variant="secondary">Type: {doc.trust_hub.entity_type}</Badge>
              <Badge variant="outline">Level {doc.trust_hub.security_level}</Badge>
              {doc.trust_hub.capabilities?.map((cap) => (
                <Badge key={cap} variant="success">{cap}</Badge>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">DID Document</CardTitle>
        </CardHeader>
        <CardContent>
          <JsonViewer data={doc} />
        </CardContent>
      </Card>
    </div>
  );
}
