"use client";

import { useState } from "react";
import Link from "next/link";
import { useRules, useAddRule, useDeleteRule } from "@/lib/hooks/use-policy";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { TableSkeleton } from "@/components/shared/loading-skeleton";
import { EmptyState } from "@/components/shared/empty-state";

export default function PolicyPage() {
  const { data, isLoading } = useRules();
  const addRule = useAddRule();
  const deleteRule = useDeleteRule();
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ name: "", subject: "*", action: "*", resource: "*", effect: "ALLOW", priority: 100 });

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    await addRule.mutateAsync({ ...form, priority: Number(form.priority) });
    setShowForm(false);
    setForm({ name: "", subject: "*", action: "*", resource: "*", effect: "ALLOW", priority: 100 });
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold">Policy Engine</h1>
          <p className="text-muted-foreground mt-1">Rule-based access control with RBAC</p>
        </div>
        <div className="flex gap-2">
          <Link href="/dashboard/policy/roles"><Button variant="outline">Roles</Button></Link>
          <Link href="/dashboard/policy/bindings"><Button variant="outline">Bindings</Button></Link>
          <Link href="/dashboard/policy/test"><Button variant="outline">Test</Button></Link>
          <Button onClick={() => setShowForm(!showForm)}>Add Rule</Button>
        </div>
      </div>

      {showForm && (
        <Card>
          <CardContent className="p-4">
            <form onSubmit={handleAdd} className="grid grid-cols-2 md:grid-cols-6 gap-3">
              <Input placeholder="Name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
              <Input placeholder="Subject" value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} />
              <Input placeholder="Action" value={form.action} onChange={(e) => setForm({ ...form, action: e.target.value })} />
              <Input placeholder="Resource" value={form.resource} onChange={(e) => setForm({ ...form, resource: e.target.value })} />
              <Select value={form.effect} onChange={(e) => setForm({ ...form, effect: e.target.value })}>
                <option value="ALLOW">ALLOW</option>
                <option value="DENY">DENY</option>
                <option value="AUDIT_ONLY">AUDIT_ONLY</option>
              </Select>
              <Button type="submit" disabled={addRule.isPending}>Add</Button>
            </form>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader><CardTitle className="text-lg">Rules</CardTitle></CardHeader>
        <CardContent>
          {isLoading ? <TableSkeleton /> : !data?.rules?.length ? (
            <EmptyState title="No rules" description="Add your first policy rule." />
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border">
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">Name</th>
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">Subject</th>
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">Action</th>
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">Resource</th>
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">Effect</th>
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">Priority</th>
                  <th className="text-left py-3 px-2 font-medium text-muted-foreground">Actions</th>
                </tr>
              </thead>
              <tbody>
                {data.rules.map((rule) => (
                  <tr key={rule.name} className="border-b border-border hover:bg-muted/50">
                    <td className="py-3 px-2 font-medium">{rule.name}</td>
                    <td className="py-3 px-2 font-mono text-xs">{rule.subject}</td>
                    <td className="py-3 px-2">{rule.action}</td>
                    <td className="py-3 px-2">{rule.resource}</td>
                    <td className="py-3 px-2">
                      <Badge variant={rule.effect === "ALLOW" ? "success" : rule.effect === "DENY" ? "destructive" : "warning"}>
                        {rule.effect}
                      </Badge>
                    </td>
                    <td className="py-3 px-2">{rule.priority}</td>
                    <td className="py-3 px-2">
                      <Button variant="ghost" size="sm" onClick={() => deleteRule.mutate(rule.name)}>Delete</Button>
                    </td>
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
