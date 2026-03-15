"use client";

import { useState } from "react";
import { useSkills, useRegisterSkill, useVerifySkill, useRevokeSkill } from "@/lib/hooks/use-skillid";
import type { RegisterSkillPayload, SkillListEntry } from "@/lib/types/skillid";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { TableSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";
import { formatDid, formatDate } from "@/lib/utils/format";

const revokedVariant = (revoked: boolean) =>
  revoked ? ("destructive" as const) : ("success" as const);

export default function SkillIdPage() {
  const [showForm, setShowForm] = useState(false);
  const [includeRevoked, setIncludeRevoked] = useState(false);
  const [name, setName] = useState("");
  const [version, setVersion] = useState("");
  const [description, setDescription] = useState("");
  const [returnType, setReturnType] = useState("any");
  const [providerDid, setProviderDid] = useState("");
  const [sourceHash, setSourceHash] = useState("");
  const [revokeReason, setRevokeReason] = useState("");
  const [revokeTarget, setRevokeTarget] = useState<string | null>(null);

  const { data, isLoading, error } = useSkills({ include_revoked: includeRevoked });
  const register = useRegisterSkill();
  const verify = useVerifySkill();
  const revoke = useRevokeSkill();

  const handleRegister = async () => {
    if (!name || !version) return;
    const payload: RegisterSkillPayload = {
      name,
      version,
      description: description || undefined,
      return_type: returnType || "any",
      provider_did: providerDid || null,
      source_hash: sourceHash || null,
    };
    await register.mutateAsync(payload);
    setName("");
    setVersion("");
    setDescription("");
    setReturnType("any");
    setProviderDid("");
    setSourceHash("");
    setShowForm(false);
  };

  /** Verify re-sends the full skill definition so the registry can compare fingerprints. */
  const handleVerify = (skill: SkillListEntry) => {
    verify.mutate({
      name: skill.name,
      version: skill.version,
    });
  };

  const handleRevoke = (skillId: string) => {
    if (!revokeReason.trim()) return;
    revoke.mutate({ skillId, reason: revokeReason });
    setRevokeReason("");
    setRevokeTarget(null);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Skill ID</h1>
          <p className="text-muted-foreground mt-1">Register, verify, and manage agent skill fingerprints</p>
        </div>
        <div className="flex items-center gap-3">
          <label className="flex items-center gap-2 text-sm text-muted-foreground">
            <input
              type="checkbox"
              checked={includeRevoked}
              onChange={(e) => setIncludeRevoked(e.target.checked)}
            />
            Show revoked
          </label>
          <Button onClick={() => setShowForm(!showForm)}>
            {showForm ? "Cancel" : "Register Skill"}
          </Button>
        </div>
      </div>

      {showForm && (
        <Card>
          <CardHeader>
            <CardTitle className="text-lg">Register New Skill</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Input placeholder="Skill name *" value={name} onChange={(e) => setName(e.target.value)} />
              <Input placeholder="Version (e.g. 1.0.0) *" value={version} onChange={(e) => setVersion(e.target.value)} />
              <Input placeholder="Description" value={description} onChange={(e) => setDescription(e.target.value)} />
              <Input placeholder="Return type (default: any)" value={returnType} onChange={(e) => setReturnType(e.target.value)} />
              <Input placeholder="Provider DID" value={providerDid} onChange={(e) => setProviderDid(e.target.value)} />
              <Input placeholder="Source hash" value={sourceHash} onChange={(e) => setSourceHash(e.target.value)} />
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
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Provider</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Trust Score</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Registered</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Status</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Verified</th>
                    <th className="text-left py-3 px-2 font-medium text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {data.skills.map((skill) => (
                    <tr key={skill.skill_id} className="border-b border-border hover:bg-muted/50">
                      <td className="py-3 px-2 font-medium">{skill.name}</td>
                      <td className="py-3 px-2"><Badge variant="outline">{skill.version}</Badge></td>
                      <td className="py-3 px-2 font-mono text-xs">
                        {skill.provider_did ? formatDid(skill.provider_did, 24) : "-"}
                      </td>
                      <td className="py-3 px-2">{skill.trust_score}</td>
                      <td className="py-3 px-2 text-xs">{formatDate(skill.registered_at)}</td>
                      <td className="py-3 px-2">
                        <Badge variant={revokedVariant(skill.revoked)}>
                          {skill.revoked ? "Revoked" : "Active"}
                        </Badge>
                      </td>
                      <td className="py-3 px-2">
                        <Badge variant={skill.verified ? "success" : "warning"}>
                          {skill.verified ? "Verified" : "Unverified"}
                        </Badge>
                      </td>
                      <td className="py-3 px-2">
                        <div className="flex gap-1 items-center">
                          {!skill.verified && !skill.revoked && (
                            <Button variant="ghost" size="sm" onClick={() => handleVerify(skill)} disabled={verify.isPending}>
                              Verify
                            </Button>
                          )}
                          {!skill.revoked && (
                            <>
                              {revokeTarget === skill.skill_id ? (
                                <div className="flex gap-1 items-center">
                                  <Input
                                    className="h-8 w-40 text-xs"
                                    placeholder="Reason *"
                                    value={revokeReason}
                                    onChange={(e) => setRevokeReason(e.target.value)}
                                  />
                                  <Button variant="destructive" size="sm" onClick={() => handleRevoke(skill.skill_id)} disabled={revoke.isPending}>
                                    Confirm
                                  </Button>
                                  <Button variant="ghost" size="sm" onClick={() => { setRevokeTarget(null); setRevokeReason(""); }}>
                                    Cancel
                                  </Button>
                                </div>
                              ) : (
                                <Button variant="ghost" size="sm" onClick={() => setRevokeTarget(skill.skill_id)}>
                                  Revoke
                                </Button>
                              )}
                            </>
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
