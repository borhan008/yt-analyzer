"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Crown, Flame, Info, Plus, RefreshCw, Search, Trash2, Tv } from "lucide-react";
import { api, type Channel } from "@/lib/api";
import { compact, timeAgo } from "@/lib/utils";
import { Alert, Badge, Button, Card, EmptyState, Input, PageHeader, Spinner } from "@/components/ui";
import { ChannelAvatar } from "@/components/channel-avatar";

export default function ChannelsPage() {
  const [channels, setChannels] = useState<Channel[] | null>(null);
  const [query, setQuery] = useState("");
  const [isMine, setIsMine] = useState(false);
  const [adding, setAdding] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState<number | null>(null);

  const load = useCallback(() => api<Channel[]>("/channels").then(setChannels), []);
  useEffect(() => { load(); }, [load]);

  const hasMine = channels?.some((c) => c.is_mine);

  async function add(e: FormEvent) {
    e.preventDefault();
    setAdding(true);
    setError("");
    try {
      await api("/channels", { method: "POST", json: { query, is_mine: isMine } });
      setQuery("");
      setIsMine(false);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add channel");
    } finally {
      setAdding(false);
    }
  }

  async function refresh(id: number) {
    setBusy(id);
    setError("");
    try {
      await api(`/channels/${id}/refresh`, { method: "POST" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Refresh failed");
    } finally {
      setBusy(null);
    }
  }

  async function setMine(c: Channel) {
    await api(`/channels/${c.id}`, { method: "PATCH", json: { is_mine: !c.is_mine } });
    await load();
  }

  async function remove(c: Channel) {
    if (!confirm(`Stop tracking ${c.title}? Its saved videos will be removed.`)) return;
    await api(`/channels/${c.id}`, { method: "DELETE" });
    await load();
  }

  return (
    <div>
      <PageHeader title="Channels" sub="Track your own channel and the competitors you want to learn from." />

      <Card className="mb-6">
        <form onSubmit={add} className="flex flex-col gap-3 md:flex-row md:items-center">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-subtle" />
            <Input value={query} onChange={(e) => setQuery(e.target.value)} required className="pl-9"
              placeholder="Channel URL, @handle or channel ID, e.g. https://youtube.com/@veritasium" />
          </div>
          <label className="flex cursor-pointer select-none items-center gap-2 text-sm text-muted">
            <input type="checkbox" checked={isMine} onChange={(e) => setIsMine(e.target.checked)} className="size-4 accent-[#ff3b4e]" />
            This is my channel
          </label>
          <Button type="submit" loading={adding}><Plus className="size-4" /> Add channel</Button>
        </form>
        {error && <div className="mt-3"><Alert>{error}</Alert></div>}
        <p className="mt-3 flex items-start gap-1.5 text-xs text-subtle">
          <Info className="mt-px size-3.5 shrink-0" />
          No YouTube API key needed. Without one, yt-analyzer reads YouTube&apos;s public feed (latest 15 videos).
          Add a free key on the API keys page for 50 videos, comments and video lengths.
        </p>
        {!hasMine && channels && channels.length > 0 && (
          <p className="mt-3 text-xs text-subtle">Tip: mark one channel as yours (crown icon) to unlock the comparison and personal suggestions.</p>
        )}
      </Card>

      {channels === null ? (
        <div className="grid place-items-center py-20"><Spinner /></div>
      ) : channels.length === 0 ? (
        <EmptyState icon={<Tv className="size-5" />} title="No channels yet"
          sub="Add your own channel first, then 3 to 5 competitors in your niche. Paste a channel URL or @handle above." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {channels.map((c) => (
            <Card key={c.id} className="group flex flex-col transition hover:border-line-strong">
              <div className="flex items-start gap-3">
                <ChannelAvatar src={c.thumbnail_url} title={c.title} />
                <div className="min-w-0 flex-1">
                  <Link href={`/channels/${c.id}`} className="block truncate font-semibold hover:text-brand">{c.title}</Link>
                  <div className="truncate text-xs text-subtle">{c.handle ?? c.youtube_id}</div>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {c.is_mine ? <Badge tone="brand"><Crown className="size-3" /> My channel</Badge> : <Badge>Competitor</Badge>}
                    {!!c.summary?.outlier_count && <Badge tone="warn"><Flame className="size-3" /> {c.summary.outlier_count} outliers</Badge>}
                    {c.data_source === "public" && <Badge title="Loaded without a YouTube API key: latest 15 videos, no comments or durations">Limited data</Badge>}
                  </div>
                </div>
              </div>
              <div className="mt-5 grid grid-cols-3 gap-2 text-center">
                {[["Subs", compact(c.subscribers)], ["Median views", compact(c.summary?.median_views)], ["Per week", c.summary?.uploads_per_week ?? "–"]].map(([l, v]) => (
                  <div key={l as string} className="rounded-lg bg-bg/60 py-2">
                    <div className="text-sm font-semibold tabular-nums">{v}</div>
                    <div className="text-[11px] text-subtle">{l}</div>
                  </div>
                ))}
              </div>
              <div className="mt-4 flex items-center justify-between border-t border-line pt-3">
                <span className="text-xs text-subtle">Synced {timeAgo(c.last_synced_at)}</span>
                <div className="flex gap-1">
                  <Button size="sm" variant="ghost" onClick={() => setMine(c)} title={c.is_mine ? "Unmark as my channel" : "Mark as my channel"}>
                    <Crown className={c.is_mine ? "size-3.5 text-brand" : "size-3.5"} />
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => refresh(c.id)} disabled={busy === c.id} title="Refresh data">
                    <RefreshCw className={busy === c.id ? "size-3.5 animate-spin" : "size-3.5"} />
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => remove(c)} title="Remove"><Trash2 className="size-3.5" /></Button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
