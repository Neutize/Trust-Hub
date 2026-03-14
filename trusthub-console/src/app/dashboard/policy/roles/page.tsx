"use client";

import { useState } from "react";
import { useRoles, useAddRole, useDeleteRole } from "@/lib/hooks/use-policy";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { TableSkeleton } from "@/components/shared/loading-skeleton";

export default function RolesPage() {
  const { data, isLoading } = useRoles();
  const addRole = useAddRole();
  const deleteRole = useDeleteRole();
  const [name, setName] = useState("");
  const [caps, setCaps] = useState("");

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    await addRole.mutateAsync({ name, capabilities: caps.split(",").map((c) => c.trim()) });
    setName("");
    setCaps("");
  };

  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">Roles</h1>
      <Card>
        <CardContent className="p-4">
          <form onSubmit={handleAdd} className="flex gap-3">
            <Input placeholder="Role name" value={name} onChange={(e) => setName(e.target.value)} required />
            <Input placeholder="Capabilities (comma-separated)" value={caps} onChange={(e) => setCaps(e.target.value)} className="flex-1" required />
            <Button type="submit" disabled={addRole.isPending}>Add Role</Button>
          </form>
        </CardContent>
      </Card>
      <Card>
        <CardHeader><CardTitle className="text-lg">Roles</CardTitle></CardHeader>
        <CardContent>
          {isLoading ? <TableSkeleton cols={3} /> : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border">
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">Name</th>
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">Capabilities</th>
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">Actions</th>
                </tr>
              </thead>
              <tbody>
                {data?.roles?.map((role) => (
                  <tr key={role.name} className="border-b border-border">
                    <td className="py-3 px-2 font-medium">{role.name}</td>
                    <td className="py-3 px-2">{role.capabilities.map((c) => <Badge key={c} variant="secondary" className="mr-1">{c}</Badge>)}</td>
                    <td className="py-3 px-2"><Button variant="ghost" size="sm" onClick={() => deleteRole.mutate(role.name)}>Delete</Button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
