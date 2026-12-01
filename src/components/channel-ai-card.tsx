"use client";

import { useEffect, useState } from "react";
import { RefreshCw, Sparkles } from "lucide-react";
import { api, type AiResult } from "@/lib/api";
import { Button, Card, CardTitle, Spinner } from "@/components/ui";
import { AiError, ProviderNote } from "@/components/ai-bits";

type Analysis = {
  summary?: string;
  content_pillars?: string[];
  title_patterns?: string[];
  what_works?: string[];
  what_to_avoid?: string[];
  opportunities?: string[];
};

const sections: [keyof Analysis, string][] = [
  ["content_pillars", "Content pillars"],
  ["title_patterns", "Title patterns that work"],
  ["what_works", "What drives the outliers"],
  ["what_to_avoid", "What underperforms"],
  ["opportunities", "Opportunities"],
];

export function ChannelAiCard({ channelId }: { channelId: string | number }) {
  const [result, setResult] = useState<AiResult<Analysis> | undefined>(undefined);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => { api<AiResult<Analysis>>(`/channels/${channelId}/ai`).then(setResult).catch(() => setResult(null)); }, [channelId]);

  async function run() {
    setRunning(true);
    setError("");
    try {
      setResult(await api<AiResult<Analysis>>(`/channels/${channelId}/ai`, { method: "POST" }));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Analysis failed");
    } finally {
      setRunning(false);
    }
  }

  const a = result?.content;
  return (
    <Card className="mt-4">
      <CardTitle
        sub="What this channel does well, written by AI from the numbers above"
        action={a && <Button size="sm" variant="secondary" onClick={run} loading={running}>{!running && <RefreshCw className="size-3.5" />} Re-run</Button>}
      >
        <span className="inline-flex items-center gap-1.5"><Sparkles className="size-4 text-brand" /> AI analysis</span>
      </CardTitle>
      {error && <div className="mb-3"><AiError message={error} /></div>}
      {result === undefined ? (
        <div className="grid place-items-center py-6"><Spinner /></div>
      ) : !a ? (
        <div className="flex flex-col items-center py-6 text-center">
          <p className="max-w-md text-sm text-muted">Get content pillars, winning title patterns and opportunities for this channel. One AI request, saved for later.</p>
          <Button className="mt-4" onClick={run} loading={running}>{!running && <Sparkles className="size-4" />} Analyze with AI</Button>
        </div>
      ) : (
        <div>
          <p className="leading-relaxed">{a.summary}</p>
          <div className="mt-5 grid gap-5 md:grid-cols-2 xl:grid-cols-3">
            {sections.map(([key, label]) => {
              const items = a[key] as string[] | undefined;
              if (!items?.length) return null;
              return (
                <div key={key}>
                  <h4 className="mb-2 text-xs font-medium uppercase tracking-wider text-subtle">{label}</h4>
                  <ul className="space-y-1.5">
                    {items.map((t, i) => <li key={i} className="flex gap-2 text-sm text-muted"><span className="mt-2 size-1 shrink-0 rounded-full bg-brand" />{t}</li>)}
                  </ul>
                </div>
              );
            })}
          </div>
          <div className="mt-4"><ProviderNote provider={result!.provider} at={result!.created_at} /></div>
        </div>
      )}
    </Card>
  );
}
