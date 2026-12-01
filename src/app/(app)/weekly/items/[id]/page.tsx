"use client";

import Link from "next/link";
import { use, useEffect, useState } from "react";
import { ArrowLeft, Check, Image as ImageIcon, RefreshCw, Sparkles, Tag } from "lucide-react";
import { api, type WeeklyItemFull, type WeeklyPlan } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Button, Card, CardTitle, Spinner } from "@/components/ui";
import { AiError, CopyButton, KindBadge, ProviderNote } from "@/components/ai-bits";
import { Markdown } from "@/components/markdown";

const lengthLabel: Record<string, string> = { short: "Short (≤60s)", "5": "~5 min", "10": "8–10 min", "15": "15+ min" };

export default function ScriptPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [item, setItem] = useState<WeeklyItemFull | null>(null);
  const [error, setError] = useState("");
  const [loadError, setLoadError] = useState("");
  const [running, setRunning] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => { api<WeeklyItemFull>(`/weekly/items/${id}`).then(setItem).catch((e) => setLoadError(e.message)); }, [id]);

  async function generate() {
    setRunning(true);
    setError("");
    try {
      setItem(await api<WeeklyItemFull>(`/weekly/items/${id}/generate`, { method: "POST" }));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Generation failed");
    } finally {
      setRunning(false);
    }
  }

  async function toggleDone() {
    if (!item) return;
    setSaving(true);
    const status = item.status === "done" ? (item.script ? "scripted" : "planned") : "done";
    try {
      const plan = await api<WeeklyPlan>(`/weekly/items/${id}`, { method: "PATCH", json: { status } });
      const updated = plan.items.find((i) => i.id === item.id);
      if (updated) setItem({ ...item, status: updated.status, done_at: updated.done_at });
    } finally {
      setSaving(false);
    }
  }

  if (loadError) return <AiError message={loadError} />;
  if (!item) return <div className="grid place-items-center py-20"><Spinner /></div>;
  const done = item.status === "done";

  return (
    <div className="mx-auto max-w-5xl">
      <Link href="/weekly" className="mb-5 inline-flex items-center gap-1.5 text-sm text-muted hover:text-fg"><ArrowLeft className="size-4" /> Weekly plan</Link>

      <div className="mb-6 flex flex-col gap-4 md:flex-row md:items-start">
        <div className="flex-1">
          <div className="mb-2 flex flex-wrap items-center gap-2 text-xs text-subtle">
            <KindBadge kind={item.kind} />
            <span>{lengthLabel[item.options?.length] ?? ""}</span>
            {item.options?.language && <span>· {item.options.language}</span>}
            {item.options?.tone && <span>· {item.options.tone}</span>}
          </div>
          <h1 className={cn("text-2xl font-semibold tracking-tight", done && "text-muted line-through")}>{item.title}</h1>
          {item.hook && <p className="mt-2 italic text-muted">&ldquo;{item.hook}&rdquo;</p>}
        </div>
        <div className="flex gap-2">
          {item.script && <Button variant="secondary" onClick={generate} loading={running}>{!running && <RefreshCw className="size-4" />} Regenerate</Button>}
          <Button variant={done ? "secondary" : "primary"} onClick={toggleDone} loading={saving}>
            {!saving && <Check className="size-4" />} {done ? "Done ✓" : "Mark as done"}
          </Button>
        </div>
      </div>

      {error && <div className="mb-4"><AiError message={error} /></div>}

      {!item.script ? (
        <Card className="flex flex-col items-center py-14 text-center">
          <Sparkles className="size-6 text-brand" />
          <h2 className="mt-3 font-semibold">No script yet</h2>
          <p className="mt-1 max-w-md text-sm text-muted">{item.error ? `Last attempt failed: ${item.error}` : "Generate a full, ready-to-record script for this video."}</p>
          <Button className="mt-5" onClick={generate} loading={running}>{!running && <Sparkles className="size-4" />} Write the script</Button>
          {running && <p className="mt-3 text-xs text-subtle">This takes 10–30 seconds…</p>}
        </Card>
      ) : (
        <div className="grid gap-4 lg:grid-cols-3">
          <Card className="lg:col-span-2">
            <CardTitle action={<CopyButton text={item.script} label="Copy script" />}>Script</CardTitle>
            <Markdown text={item.script} />
            <div className="mt-6 border-t border-line pt-3"><ProviderNote provider={item.provider} /></div>
          </Card>
          <div className="space-y-4">
            {item.title_options.length > 0 && (
              <Card>
                <CardTitle>Title options</CardTitle>
                <ul className="space-y-2">
                  {item.title_options.map((t) => (
                    <li key={t} className="flex items-start justify-between gap-2 text-sm"><span>{t}</span><CopyButton text={t} label="" className="px-1.5" /></li>
                  ))}
                </ul>
              </Card>
            )}
            {item.thumbnail_concept && (
              <Card>
                <CardTitle action={<ImageIcon className="size-4 text-subtle" />}>Thumbnail idea</CardTitle>
                <p className="text-sm text-muted">{item.thumbnail_concept}</p>
                <Link href={`/images?prompt=${encodeURIComponent(item.thumbnail_concept)}`} className="mt-3 inline-block text-sm font-medium hover:text-brand">
                  Generate in Image studio →
                </Link>
              </Card>
            )}
            {item.description && (
              <Card>
                <CardTitle action={<CopyButton text={item.description} />}>Description</CardTitle>
                <p className="whitespace-pre-line text-sm text-muted">{item.description}</p>
              </Card>
            )}
            {item.tags.length > 0 && (
              <Card>
                <CardTitle action={<CopyButton text={item.tags.join(", ")} />}><span className="inline-flex items-center gap-1.5"><Tag className="size-4" /> Tags</span></CardTitle>
                <div className="flex flex-wrap gap-1.5">{item.tags.map((t) => <span key={t} className="rounded-md bg-white/5 px-2 py-0.5 text-xs text-muted">{t}</span>)}</div>
              </Card>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
