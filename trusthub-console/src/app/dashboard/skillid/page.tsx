"use client";

import { useState } from "react";
import { useSkills, useRegisterSkill, useVerifySkill, useRevokeSkill } from "@/lib/hooks/use-skillid";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { TableSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatDid, formatDate, formatHash } from "@/lib/utils/format";

const statusVariant = (status: string) => {
  switch (status) {
    case "active": return "success" as const;
    case "deprecated": return "warning" as const;
    case "revoked": return "destructive" as const;
    default: return "outline" as const;
  }
};

export default function SkillIdPage() {
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [version, setVersion] = useState("");
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState("");
  const [capabilities, setCapabilities] = useState("");
  const [ownerDid, setOwnerDid] = useState("");

  const { data, isLoading, error } = useSkills({ limit: 50 });
  const register = useRegisterSkill();
  const verify = useVerifySkill();
  const revoke = useRevokeSkill();

  const handleRegister = async () => {
    if (!name || !version || !description || !category || !ownerDid) return;
    await register.mutateAsync({
      name, version, description, category, owner_did: ownerDid,
      capabilities: capabilities.split(",").map((c) => c.trim()).filter(Boolean),
    });
    setName("");
    setVersion("");
    setDescription("");
    setCategory("");
    setCapabilities("");
    setOwnerDid("");
    setShowForm(false);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Skill ID</h1>
          <p className="text-muted-foreground mt-1">Register, verify, and manage agent skill fingerprints</p>
        </div>
        <Button onClick={() => setShowForm(!showForm)}>
          {showForm ? "Cancel" : "Register Skill"}
        </Button>
      </div>

      {showForm && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Register New Skill</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Input placeholder="Skill name" value={name} onChange={(e) => setName(e.target.value)} />
              <Input placeholder="Version (e.g. 1.0.0)" value={version} onChange={(e) => setVersion(e.target.value)} />
              <Input placeholder="Description" value={description} onChange={(e) => setDescription(e.target.value)} />
              <Input placeholder="Category" value={category} onChange={(e) => setCategory(e.target.value)} />
              <Input placeholder="Capabilities (comma-separated)" value={capabilities} onChange={(e) => setCapabilities(e.target.value)} />
              <Input placeholder="Owner DID" value={ownerDid} onChange={(e) => setOwnerDid(e.target.value)} />
            </div>
            <Button className="mt-4" onClick={handleRegister} disabled={register.isPending}>
              {register.isPending ? "Registering..." : "Register"}
            </Button>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Registered Skills ({data?.total ?? 0})</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <TableSkeleton cols={7} />
          ) : error ? (
            <p className="text-destructive text-sm">Failed to load skills: {error.message}</p>
          ) : !data?.skills?.length ? (
            <EmptyState
              title="No skills registered"
              description="Register your first agent skill to start building verifiable capabilities."
              action={{ label: "Register Skill", onClick: () => setShowForm(true) }}
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Name</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Version</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Category</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Owner</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Fingerprint</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Status</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Verified</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {data.skills.map((skill) => (
                    <tr key={skill.registry_id} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2 font-medium">{skill.name}</td>
                      <td className="py-3 px-2"><Badge variant="outline">{skill.version}</Badge></td>
                      <td className="py-3 px-2"><Badge variant="secondary">{skill.category}</Badge></td>
                      <td className="py-3 px-2 font-mono text-xs">{formatDid(skill.owner_did, 24)}</td>
                      <td className="py-3 px-2 font-mono text-xs">{formatHash(skill.fingerprint.hash)}</td>
                      <td className="py-3 px-2"><Badge variant={statusVariant(skill.status)}>{skill.status}</Badge></td>
                      <td className="py-3 px-2">
                        <Badge variant={skill.verified ? "success" : "warning"}>
                          {skill.verified ? "Verified" : "Unverified"}
                        </Badge>
                      </td>
                      <td className="py-3 px-2">
                        <div className="flex gap-1">
                          {!skill.verified && skill.status === "active" && (
                            <Button variant="ghost" size="sm" onClick={() => verify.mutate(skill.skill_id)} disabled={verify.isPending}>
                              Verify
                            </Button>
                          )}
                          {skill.status === "active" && (
                            <Button variant="ghost" size="sm" onClick={() => revoke.mutate(skill.skill_id)} disabled={revoke.isPending}>
                              Revoke
                            </Button>
                          )}
                        </div>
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
