"use client";

import { useState } from "react";
import { cn } from "@/lib/utils/cn";

interface JsonViewerProps {
  data: unknown;
  className?: string;
  initialExpanded?: boolean;
}

export function JsonViewer({ data, className, initialExpanded = true }: JsonViewerProps) {
  return (
    <div className={cn("rounded-md bg-muted p-4 font-mono text-sm overflow-auto", className)}>
      <JsonNode data={data} depth={0} initialExpanded={initialExpanded} />
    </div>
  );
}

function JsonNode({ data, depth, initialExpanded }: { data: unknown; depth: number; initialExpanded: boolean }) {
  const [expanded, setExpanded] = useState(initialExpanded && depth < 2);

  if (data === null) return <span className="text-muted-foreground">null</span>;
  if (typeof data === "boolean") return <span className="text-trust-medium">{String(data)}</span>;
  if (typeof data === "number") return <span className="text-trust-high">{data}</span>;
  if (typeof data === "string") return <span className="text-blue-500">&quot;{data}&quot;</span>;

  if (Array.isArray(data)) {
    if (data.length === 0) return <span>[]</span>;
    return (
      <span>
        <button onClick={() => setExpanded(!expanded)} className="hover:text-foreground">
          {expanded ? "▼" : "▶"} [{data.length}]
        </button>
        {expanded && (
          <div className="ml-4 border-l border-border pl-2">
            {data.map((item, i) => (
              <div key={i}>
                <JsonNode data={item} depth={depth + 1} initialExpanded={initialExpanded} />
                {i < data.length - 1 && ","}
              </div>
            ))}
          </div>
        )}
      </span>
    );
  }

  if (typeof data === "object") {
    const entries = Object.entries(data as Record<string, unknown>);
    if (entries.length === 0) return <span>{"{}"}</span>;
    return (
      <span>
        <button onClick={() => setExpanded(!expanded)} className="hover:text-foreground">
          {expanded ? "▼" : "▶"} {"{"}
          {!expanded && `${entries.length} keys`}
          {!expanded && "}"}
        </button>
        {expanded && (
          <div className="ml-4 border-l border-border pl-2">
            {entries.map(([key, val], i) => (
              <div key={key}>
                <span className="text-foreground">{key}</span>:{" "}
                <JsonNode data={val} depth={depth + 1} initialExpanded={initialExpanded} />
                {i < entries.length - 1 && ","}
              </div>
            ))}
          </div>
        )}
        {expanded && "}"}
      </span>
    );
  }

  return <span>{String(data)}</span>;
}
