"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { CalendarClock, Clapperboard, GitCompareArrows, Lightbulb, RefreshCw, Shield, Sparkles, Zap } from "lucide-react";
import { api, type AiResult, type Channel } from "@/lib/api";
import { compact } from "@/lib/utils";
import { Button, Card, CardTitle, EmptyState, PageHeader, Spinner } from "@/components/ui";
import { AiError, ProviderNote } from "@/components/ai-bits";
import { ChannelAvatar } from "@/components/channel-avatar";

type CompareContent = {
  summary?: string;
  topic_gaps?: { topic: string; evidence: string; opportunity: string }[];
  format_insights?: string[];
  posting_insights?: string[];
  strengths?: string[];
  quick_wins?: string[];
};

function List({ items }: { items?: string[] }) {
  if (!items?.length) return <p className="text-sm text-subtle">Nothing here.</p>;
  return (
    <ul className="space-y-2">
      {items.map((t, i) => (
        <li key={i} className="flex gap-2 text-sm text-muted"><span className="mt-2 size-1.5 shrink-0 rounded-full bg-brand" />{t}</li>
      ))}
    </ul>
  );
}

export default function ComparePage() {
  const [channels, setChannels] = useState<Channel[] | null>(null);
  const [result, setResult] = useState<AiResult<CompareContent> | undefined>(undefined);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Channel[]>("/channels").then(setChannels);
    api<AiResult<CompareContent>>("/compare").then(setResult);
  }, []);

  async function run() {
    setRunning(true);
    setError("");
    try {
      setResult(await api<AiResult<CompareContent>>("/compare", { method: "POST" }));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Comparison failed");
    } finally {
      setRunning(false);
    }
  }

  if (channels === null || result === undefined) return <div className="grid place-items-center py-20"><Spinner /></div>;
  const mine = channels.find((c) => c.is_mine);
  const rivals = channels.filter((c) => !c.is_mine);
  const c = result?.content;

  if (!mine || rivals.length === 0) {
    return (
      <div>
        <PageHeader title="Compare" sub="Your channel next to your competitors." />
        <EmptyState icon={<GitCompareArrows className="size-5" />} title={!mine ? "Mark your channel first" : "Add a competitor"}
          sub={!mine ? "On the Channels page, use the crown icon to mark which channel is yours." : "Add at least one competitor channel to compare with."}
          action={<Link href="/channels"><Button>Go to channels</Button></Link>} />
      </div>
    );
  }

  return (
    <div>
      <PageHeader
        title="Compare"
        sub="AI comparison of your channel and your competitors, based on their real numbers."
        action={<Button onClick={run} loading={running}>{!running && (c ? <RefreshCw className="size-4" /> : <Sparkles className="size-4" />)} {c ? "Re-run analysis" : "Run AI comparison"}</Button>}
      />

      <Card className="mb-6 overflow-x-auto p-0">
        <table className="w-full min-w-[560px] text-sm">
          <thead className="text-left text-xs text-subtle">
            <tr className="border-b border-line">
              <th className="px-5 py-3 font-medium">Channel</th>
              <th className="px-3 py-3 text-right font-medium">Subscribers</th>
              <th className="px-3 py-3 text-right font-medium">Median views</th>
              <th className="px-3 py-3 text-right font-medium">Uploads / week</th>
              <th className="px-5 py-3 text-right font-medium">Engagement</th>
            </tr>
          </thead>
          <tbody>
            {[mine, ...rivals].map((ch) => (
              <tr key={ch.id} className={ch.is_mine ? "bg-brand/[0.06]" : "border-t border-line"}>
                <td className="px-5 py-3">
                  <Link href={`/channels/${ch.id}`} className="flex items-center gap-2.5 hover:text-brand">
                    <ChannelAvatar src={ch.thumbnail_url} title={ch.title} size={28} />
                    <span className="font-medium">{ch.title}</span>
                    {ch.is_mine && <span className="text-[11px] text-brand">you</span>}
                  </Link>
                </td>
                <td className="px-3 py-3 text-right tabular-nums">{compact(ch.subscribers)}</td>
                <td className="px-3 py-3 text-right tabular-nums">{compact(ch.summary?.median_views)}</td>
                <td className="px-3 py-3 text-right tabular-nums">{ch.summary?.uploads_per_week ?? "–"}</td>
                <td className="px-5 py-3 text-right tabular-nums">{ch.summary?.engagement_rate ?? "–"}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Card>

      {error && <div className="mb-4"><AiError message={error} /></div>}

      {!c ? (
        <EmptyState icon={<Sparkles className="size-5" />} title="No AI comparison yet"
          sub="Run the comparison to find topic gaps, format insights and quick wins. It uses one AI request and is saved."
          action={<Button onClick={run} loading={running}><Sparkles className="size-4" /> Run AI comparison</Button>} />
      ) : (
        <div className="space-y-4">
          <Card className="relative overflow-hidden">
            <div className="absolute -right-16 -top-16 size-48 rounded-full bg-brand/15 blur-3xl" />
            <p className="relative text-base leading-relaxed">{c.summary}</p>
            <div className="relative mt-3"><ProviderNote provider={result!.provider} at={result!.created_at} /></div>
          </Card>

          <Card>
            <CardTitle sub="Topics that work for competitors that you haven't covered">Topic gaps</CardTitle>
            <div className="grid gap-3 md:grid-cols-2">
              {(c.topic_gaps ?? []).map((g, i) => (
                <div key={i} className="rounded-xl border border-line bg-bg/50 p-4">
                  <div className="font-semibold">{g.topic}</div>
                  <div className="mt-1.5 text-xs text-subtle">Evidence: {g.evidence}</div>
                  <div className="mt-2 flex gap-2 text-sm text-muted"><Lightbulb className="mt-0.5 size-4 shrink-0 text-brand" />{g.opportunity}</div>
                </div>
              ))}
              {!c.topic_gaps?.length && <p className="text-sm text-subtle">No clear gaps found.</p>}
            </div>
          </Card>

          <div className="grid gap-4 md:grid-cols-2">
            <Card><CardTitle action={<Clapperboard className="size-4 text-subtle" />}>Formats</CardTitle><List items={c.format_insights} /></Card>
            <Card><CardTitle action={<CalendarClock className="size-4 text-subtle" />}>Posting</CardTitle><List items={c.posting_insights} /></Card>
            <Card><CardTitle action={<Shield className="size-4 text-subtle" />}>Your strengths</CardTitle><List items={c.strengths} /></Card>
            <Card className="border-brand/25">
              <CardTitle action={<Zap className="size-4 text-brand" />}>Quick wins this week</CardTitle>
              <List items={c.quick_wins} />
              <Link href="/weekly/new" className="mt-4 inline-block text-sm font-medium hover:text-brand">Plan this week →</Link>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}
