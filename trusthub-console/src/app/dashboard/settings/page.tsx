"use client";

import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from "@/components/ui/card";

export default function SettingsPage() {
  const [gatewayUrl, setGatewayUrl] = useState("http://localhost:8700");
  const [status, setStatus] = useState<"idle" | "checking" | "connected" | "error">("idle");

  useEffect(() => {
    const saved = localStorage.getItem("trusthub_gateway_url");
    if (saved) setGatewayUrl(saved);
  }, []);

  const handleSave = () => {
    localStorage.setItem("trusthub_gateway_url", gatewayUrl);
  };

  const handleCheck = async () => {
    setStatus("checking");
    try {
      const res = await fetch(`${gatewayUrl}/health`);
      setStatus(res.ok ? "connected" : "error");
    } catch {
      setStatus("error");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Settings</h1>
        <p className="text-muted-foreground mt-1">Configure your Trust Hub Console</p>
      </div>

      <Card>
        <CardHeader><CardTitle className="text-lg">Gateway Connection</CardTitle></CardHeader>
        <CardContent className="space-y-4">
          <div>
            <label className="text-sm font-medium">Gateway URL</label>
            <div className="flex gap-2 mt-1">
              <Input value={gatewayUrl} onChange={(e) => setGatewayUrl(e.target.value)} />
              <Button variant="outline" onClick={handleCheck} disabled={status === "checking"}>
                {status === "checking" ? "Checking..." : "Test"}
              </Button>
            </div>
          </div>
          {status === "connected" && <Badge variant="success">Connected</Badge>}
          {status === "error" && <Badge variant="destructive">Connection Failed</Badge>}
        </CardContent>
        <CardFooter>
          <Button onClick={handleSave}>Save</Button>
        </CardFooter>
      </Card>

      <Card>
        <CardHeader><CardTitle className="text-lg">About</CardTitle></CardHeader>
        <CardContent className="space-y-2 text-sm text-muted-foreground">
          <p>Trust Hub Console v0.1.0</p>
          <p>Post-quantum trust infrastructure for AI agents and humans</p>
          <p>Cryptography: ML-DSA (Dilithium) + ML-KEM (Kyber)</p>
        </CardContent>
      </Card>
    </div>
  );
}
