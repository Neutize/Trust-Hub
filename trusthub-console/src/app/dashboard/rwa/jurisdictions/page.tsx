"use client";

import { useState } from "react";
import { useJurisdictions, useRegisterJurisdiction, useEstablishTrust } from "@/lib/hooks/use-rwa";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { TableSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatDate } from "@/lib/utils/format";

const trustStatusVariant = (status: string) => {
  switch (status) {
    case "established": return "success" as const;
    case "pending": return "warning" as const;
    case "suspended":
    case "revoked": return "destructive" as const;
    default: return "outline" as const;
  }
};

export default function JurisdictionsPage() {
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [countryCode, setCountryCode] = useState("");
  const [framework, setFramework] = useState("");
  const { data, isLoading, error } = useJurisdictions({ limit: 50 });
  const register = useRegisterJurisdiction();
  const establish = useEstablishTrust();

  const handleRegister = async () => {
    if (!name || !countryCode || !framework) return;
    await register.mutateAsync({ name, country_code: countryCode, regulatory_framework: framework });
    setName("");
    setCountryCode("");
    setFramework("");
    setShowForm(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Jurisdictions</h1>
          <p className="text-muted-foreground mt-1">Register and manage regulatory jurisdictions</p>
        </div>
        <Button onClick={() => setShowForm(!showForm)}>
          {showForm ? "Cancel" : "Register Jurisdiction"}
        </Button>
      </div>

      {showForm && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Register New Jurisdiction</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <Input placeholder="Jurisdiction name" value={name} onChange={(e) => setName(e.target.value)} />
              <Input placeholder="Country code (e.g. US)" value={countryCode} onChange={(e) => setCountryCode(e.target.value)} />
              <Input placeholder="Regulatory framework" value={framework} onChange={(e) => setFramework(e.target.value)} />
            </div>
            <Button className="mt-4" onClick={handleRegister} disabled={register.isPending}>
              {register.isPending ? "Registering..." : "Register"}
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
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Name</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Country</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Framework</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Trust Status</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Created</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {data.jurisdictions.map((j) => (
                    <tr key={j.jurisdiction_id} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2 font-medium">{j.name}</td>
                      <td className="py-3 px-2">{j.country_code}</td>
                      <td className="py-3 px-2">{j.regulatory_framework}</td>
                      <td className="py-3 px-2">
                        <Badge variant={trustStatusVariant(j.trust_status)}>{j.trust_status}</Badge>
                      </td>
                      <td className="py-3 px-2 text-xs text-muted-foreground">{formatDate(j.created_at)}</td>
                      <td className="py-3 px-2">
                        {j.trust_status === "pending" && (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => establish.mutate(j.jurisdiction_id)}
                            disabled={establish.isPending}
                          >
                            Establish Trust
                          </Button>
                        )}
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
