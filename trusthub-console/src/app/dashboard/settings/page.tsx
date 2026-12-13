"use client";

import Link from "next/link";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useSession } from "@/lib/hooks/use-billing";

export default function SettingsPage() {
  const { data: session, isLoading, isError } = useSession();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Settings</h1>
        <p className="text-muted-foreground mt-1">Your organization and connection</p>
      </div>

      <Card>
        <CardHeader><CardTitle className="text-lg">Organization</CardTitle></CardHeader>
        <CardContent className="space-y-2 text-sm">
          <p>{session?.org_id ?? "-"}</p>
          <Link className="underline" href="/dashboard/billing">API keys and plan</Link>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle className="text-lg">Gateway connection</CardTitle></CardHeader>
        <CardContent>
          {isLoading && <Badge variant="secondary">Checking...</Badge>}
          {session && <Badge variant="success">Connected</Badge>}
          {isError && <Badge variant="destructive">Connection failed</Badge>}
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle className="text-lg">About</CardTitle></CardHeader>
        <CardContent className="space-y-2 text-sm text-muted-foreground">
          <p>Trust Hub Console v0.1.0</p>
          <p>Algorithms: ML-DSA signatures and ML-KEM key exchange (FIPS 204 and FIPS 203)</p>
          <p>The software has not been validated under FIPS 140-3.</p>
        </CardContent>
      </Card>
    </div>
  );
}
