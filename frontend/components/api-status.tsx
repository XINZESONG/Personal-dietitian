"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function ApiStatus() {
  const [status, setStatus] = useState<"idle" | "loading" | "ok" | "error">("idle");
  const [data, setData] = useState<{ message?: string; docs?: string } | null>(null);
  const [error, setError] = useState<string | null>(null);

  const fetchApi = async () => {
    setStatus("loading");
    setError(null);
    try {
      const res = await fetch(API_URL);
      const json = await res.json();
      setData(json);
      setStatus("ok");
    } catch (e) {
      setError(e instanceof Error ? e.message : "请求失败");
      setStatus("error");
    }
  };

  return (
    <div className="rounded-lg border border-border bg-card p-4">
      <p className="mb-2 text-sm text-muted-foreground">
        后端 FastAPI：<code className="rounded bg-muted px-1">{API_URL}</code>
      </p>
      <Button variant="outline" size="sm" onClick={fetchApi} disabled={status === "loading"}>
        {status === "loading" ? "连接中…" : "检测连接"}
      </Button>
      {status === "ok" && data && (
        <pre className="mt-3 overflow-auto rounded bg-muted p-2 text-xs">
          {JSON.stringify(data, null, 2)}
        </pre>
      )}
      {status === "error" && error && (
        <p className="mt-2 text-sm text-destructive">{error}</p>
      )}
    </div>
  );
}
