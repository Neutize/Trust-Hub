"use client";

import { useState } from "react";
import { useJurisdictions, useRegisterJurisdiction, useEstablishTrust } from "@/lib/hooks/use-rwa";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { TableSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";

export default function JurisdictionsPage() {
  const [showForm, setShowForm] = useState(false);
  const [showTrustForm, setShowTrustForm] = useState(false);
  const [jurisdictionCode, setJurisdictionCode] = useState("");
  const [name, setName] = useState("");
  const [regulatoryBody, setRegulatoryBody] = useState("");
  const [regulatoryBodyDid, setRegulatoryBodyDid] = useState("");
  const [sourceJurisdiction, setSourceJurisdiction] = useState("");
  const [targetJurisdiction, setTargetJurisdiction] = useState("");
  const [trustLevel, setTrustLevel] = useState<"mutual" | "one-way" | "provisional">("mutual");
  const { data, isLoading, error } = useJurisdictions({ limit: 50 });
  const register = useRegisterJurisdiction();
  const establish = useEstablishTrust();

  const handleRegister = async () => {
    if (!jurisdictionCode || !name || !regulatoryBody || !regulatoryBodyDid) return;
    await register.mutateAsync({
      jurisdiction_code: jurisdictionCode,
      name,
      regulatory_body: regulatoryBody,
      regulatory_body_did: regulatoryBodyDid,
    });
    setJurisdictionCode("");
    setName("");
    setRegulatoryBody("");
    setRegulatoryBodyDid("");
    setShowForm(false);
  };

  const handleEstablishTrust = async () => {
    if (!sourceJurisdiction || !targetJurisdiction) return;
    await establish.mutateAsync({
      source_jurisdiction: sourceJurisdiction,
      target_jurisdiction: targetJurisdiction,
      trust_level: trustLevel,
    });
    setSourceJurisdiction("");
    setTargetJurisdiction("");
    setTrustLevel("mutual");
    setShowTrustForm(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Jurisdictions</h1>
          <p className="text-muted-foreground mt-1">Register and manage regulatory jurisdictions</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => { setShowTrustForm(!showTrustForm); setShowForm(false); }}>
            {showTrustForm ? "Cancel" : "Establish Trust"}
          </Button>
          <Button onClick={() => { setShowForm(!showForm); setShowTrustForm(false); }}>
            {showForm ? "Cancel" : "Register Jurisdiction"}
          </Button>
        </div>
      </div>

      {showForm && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Register New Jurisdiction</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Input placeholder="Jurisdiction code (e.g. US, EU, SG)" value={jurisdictionCode} onChange={(e) => setJurisdictionCode(e.target.value)} />
              <Input placeholder="Jurisdiction name" value={name} onChange={(e) => setName(e.target.value)} />
              <Input placeholder="Regulatory body" value={regulatoryBody} onChange={(e) => setRegulatoryBody(e.target.value)} />
              <Input placeholder="Regulatory body DID" value={regulatoryBodyDid} onChange={(e) => setRegulatoryBodyDid(e.target.value)} />
            </div>
            <Button className="mt-4" onClick={handleRegister} disabled={register.isPending}>
              {register.isPending ? "Registering..." : "Register"}
            </Button>
          </CardContent>
        </Card>
      )}

      {showTrustForm && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Establish Trust Between Jurisdictions</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <Input placeholder="Source jurisdiction code" value={sourceJurisdiction} onChange={(e) => setSourceJurisdiction(e.target.value)} />
              <Input placeholder="Target jurisdiction code" value={targetJurisdiction} onChange={(e) => setTargetJurisdiction(e.target.value)} />
              <select
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                value={trustLevel}
                onChange={(e) => setTrustLevel(e.target.value as "mutual" | "one-way" | "provisional")}
              >
                <option value="mutual">Mutual</option>
                <option value="one-way">One-way</option>
                <option value="provisional">Provisional</option>
              </select>
            </div>
            <Button className="mt-4" onClick={handleEstablishTrust} disabled={establish.isPending}>
              {establish.isPending ? "Establishing..." : "Establish Trust"}
            </Button>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Jurisdictions ({data?.total ?? 0})</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <TableSkeleton cols={5} />
          ) : error ? (
            <p className="text-destructive text-sm">Failed to load jurisdictions: {error.message}</p>
          ) : !data?.jurisdictions?.length ? (
            <EmptyState
              title="No jurisdictions"
              description="Register your first jurisdiction to start tokenizing real-world assets."
              action={{ label: "Register Jurisdiction", onClick: () => setShowForm(true) }}
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Code</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Name</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Regulatory Body</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Asset Types</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">AML Framework</th>
                  </tr>
                </thead>
                <tbody>
                  {data.jurisdictions.map((j) => (
                    <tr key={j.jurisdiction_code} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2 font-mono text-xs font-medium">{j.jurisdiction_code}</td>
                      <td className="py-3 px-2">{j.name}</td>
                      <td className="py-3 px-2">{j.regulatory_body}</td>
                      <td className="py-3 px-2">
                        {j.recognized_asset_types.length > 0
                          ? j.recognized_asset_types.map((t) => (
                              <Badge key={t} variant="secondary" className="mr-1">{t}</Badge>
                            ))
                          : <span className="text-muted-foreground text-xs">None</span>
                        }
                      </td>
                      <td className="py-3 px-2 text-xs">{j.aml_framework || "N/A"}</td>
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
