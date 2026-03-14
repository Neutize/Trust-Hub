"use client";

import { useState } from "react";
import { useBindings, useAddBinding } from "@/lib/hooks/use-policy";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { TableSkeleton } from "@/components/shared/loading-skeleton";

export default function BindingsPage() {
  const { data, isLoading } = useBindings();
  const addBinding = useAddBinding();
  const [role, setRole] = useState("");
  const [subjects, setSubjects] = useState("");

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    await addBinding.mutateAsync({ role, subjects: subjects.split(",").map((s) => s.trim()) });
    setRole("");
    setSubjects("");
  };

  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">Role Bindings</h1>
      <Card>
        <CardContent className="p-4">
          <form onSubmit={handleAdd} className="flex gap-3">
            <Input placeholder="Role name" value={role} onChange={(e) => setRole(e.target.value)} required />
            <Input placeholder="Subjects (comma-separated DIDs)" value={subjects} onChange={(e) => setSubjects(e.target.value)} className="flex-1" required />
            <Button type="submit" disabled={addBinding.isPending}>Bind</Button>
          </form>
        </CardContent>
      </Card>
      <Card>
        <CardHeader><CardTitle className="text-lg">Bindings</CardTitle></CardHeader>
        <CardContent>
          {isLoading ? <TableSkeleton cols={2} /> : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border">
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">Role</th>
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">Subjects</th>
                </tr>
              </thead>
              <tbody>
                {data?.bindings?.map((b, i) => (
                  <tr key={i} className="border-b border-border">
                    <td className="py-3 px-2 font-medium">{b.role}</td>
                    <td className="py-3 px-2">{b.subjects.map((s) => <Badge key={s} variant="outline" className="mr-1 font-mono text-xs">{s}</Badge>)}</td>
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
