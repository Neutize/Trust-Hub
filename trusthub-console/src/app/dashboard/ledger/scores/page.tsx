"use client";

import { useState } from "react";
import { useTrustScore } from "@/lib/hooks/use-ledger";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle, CardContent } from "@/components/ui/card";
import { formatScore, trustColor, trustBgColor } from "@/lib/utils/format";

export default function TrustScoresPage() {
  const [did, setDid] = useState("");
  const [queryDid, setQueryDid] = useState("");
  const { data, isLoading, error } = useTrustScore(queryDid);

  const handleLookup = () => {
    if (did.trim()) setQueryDid(did.trim());
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Trust Scores</h1>
        <p className="text-muted-foreground mt-1">Compute and view weighted trust scores for any DID</p>
      </div>

      <div className="flex gap-2">
        <Input
          placeholder="Enter DID to compute score..."
          value={did}
          onChange={(e) => setDid(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleLookup()}
          className="max-w-lg"
        />
        <Button onClick={handleLookup} disabled={isLoading}>
          {isLoading ? "Computing..." : "Compute Score"}
        </Button>
      </div>

      {error && <p className="text-destructive text-sm">{error.message}</p>}

      {data && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Overall Score</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="flex items-center justify-center py-8">
                <div className="relative w-40 h-40">
                  <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90">
                    <circle cx="50" cy="50" r="42" fill="none" stroke="currentColor" strokeWidth="8" className="text-muted" />
                    <circle
                      cx="50" cy="50" r="42" fill="none" strokeWidth="8"
                      className={trustBgColor(data.score).replace("bg-", "text-")}
                      strokeDasharray={`${data.score * 264} 264`}
                      strokeLinecap="round"
                    />
                  </svg>
                  <div className="absolute inset-0 flex flex-col items-center justify-center">
                    <span className={`text-3xl font-bold ${trustColor(data.score)}`}>
                      {formatScore(data.score)}
                    </span>
                    <span className="text-xs text-muted-foreground">Trust Score</span>
                  </div>
                </div>
              </div>
              <div className="text-center">
                <Badge variant={data.score >= 0.7 ? "success" : data.score >= 0.4 ? "warning" : "destructive"}>
                  {data.score >= 0.7 ? "High Trust" : data.score >= 0.4 ? "Medium Trust" : "Low Trust"}
                </Badge>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Score Components</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              {Object.entries(data.components).map(([key, value]) => (
                <div key={key}>
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-sm font-medium capitalize">{key.replace("_", " ")}</span>
                    <span className="text-sm text-muted-foreground">{formatScore(value)}</span>
                  </div>
                  <div className="w-full bg-muted rounded-full h-2">
                    <div
                      className={`h-2 rounded-full ${key === "revocation_penalty" ? "bg-destructive" : "bg-primary"}`}
                      style={{ width: `${Math.min(value * 100, 100)}%` }}
                    />
                  </div>
                </div>
              ))}
              <div className="pt-4 border-t border-border text-sm text-muted-foreground">
                <p>Based on {data.computed_from.length} ledger entries</p>
                <p>Computed at: {new Date(data.computed_at).toLocaleString()}</p>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
