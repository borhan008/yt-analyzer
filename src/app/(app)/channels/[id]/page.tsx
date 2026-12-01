"use client";

import Link from "next/link";
import { use, useCallback, useEffect, useState } from "react";
import { ArrowLeft, CalendarClock, Crown, ExternalLink, Eye, Flame, Gauge, Info, RefreshCw, Users, Video } from "lucide-react";
import { api, type Analytics, type Channel } from "@/lib/api";
import { compact, timeAgo } from "@/lib/utils";
import { Alert, Badge, Button, Card, CardTitle, EmptyState, Spinner, Stat } from "@/components/ui";
import { ChannelAvatar } from "@/components/channel-avatar";
import { ViewsTimeline, WeekdayBars } from "@/components/charts";
import { VideoRow } from "@/components/video-row";
import { ChannelAiCard } from "@/components/channel-ai-card";

type Detail = Channel & { analytics: Analytics };

export default function ChannelDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [data, setData] = useState<Detail | null>(null);
  const [error, setError] = useState("");
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(() => api<Detail>(`/channels/${id}`).then(setData).catch((e) => setError(e.message)), [id]);
  useEffect(() => { load(); }, [load]);

  async function refresh() {
    setRefreshing(true);
    setError("");
    try {
      await api(`/channels/${id}/refresh`, { method: "POST" });
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Refresh failed");
    } finally {
      setRefreshing(false);
    }
  }

  if (error && !data) return <Alert>{error}</Alert>;
  if (!data) return <div className="grid place-items-center py-20"><Spinner /></div>;
  const a = data.analytics;

  return (
    <div>
      <Link href="/channels" className="mb-5 inline-flex items-center gap-1.5 text-sm text-muted hover:text-fg">
        <ArrowLeft className="size-4" /> Channels
      </Link>

      <div className="mb-8 flex flex-col gap-5 md:flex-row md:items-center">
        <ChannelAvatar src={data.thumbnail_url} title={data.title} size={72} />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl font-semibold tracking-tight">{data.title}</h1>
            {data.is_mine ? <Badge tone="brand"><Crown className="size-3" /> My channel</Badge> : <Badge>Competitor</Badge>}
          </div>
          <div className="mt-1 flex flex-wrap gap-x-4 text-sm text-subtle">
            <span>{data.handle}</span>
            {data.country && <span>{data.country}</span>}
            <span>Synced {timeAgo(data.last_synced_at)}</span>
          </div>
        </div>
        <div className="flex gap-2">
          <a href={data.url} target="_blank" rel="noreferrer">
            <Button variant="secondary"><ExternalLink className="size-4" /> YouTube</Button>
          </a>
          <Button variant="secondary" onClick={refresh} loading={refreshing}>{!refreshing && <RefreshCw className="size-4" />} Refresh</Button>
        </div>
      </div>

      {error && <div className="mb-4"><Alert>{error}</Alert></div>}

      {data.data_source === "public" && (
        <div className="mb-6 flex items-start gap-3 rounded-2xl border border-line-strong bg-surface p-4 text-sm">
          <Info className="mt-0.5 size-4 shrink-0 text-muted" />
          <p className="text-muted">
            <span className="font-medium text-fg">Limited data.</span> This channel was loaded without a YouTube API key, so only the
            latest 15 videos are analyzed, and comments, video lengths and total views aren&apos;t available.{" "}
            <Link href="/keys" className="font-medium text-fg underline-offset-2 hover:underline">Add a free YouTube key</Link> and press Refresh for full data.
          </p>
        </div>
      )}

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Stat label="Subscribers" value={compact(data.subscribers)} icon={<Users className="size-4" />} sub={data.total_views ? `${compact(data.total_views)} total views` : data.data_source === "public" ? "approximate" : undefined} />
        <Stat label="Median views" value={compact(a.median_views)} icon={<Eye className="size-4" />} sub={`avg ${compact(a.average_views)} · last ${a.video_count_analyzed} videos`} />
        <Stat label="Uploads / week" value={a.uploads_per_week ?? "–"} icon={<CalendarClock className="size-4" />} sub={a.best_weekday ? `Best day: ${a.best_weekday}` : "last 90 days"} />
        <Stat label="Engagement" value={a.has_data ? `${a.engagement_rate}%` : "–"} icon={<Gauge className="size-4" />} sub={data.data_source === "public" ? "likes / views" : "(likes + comments) / views"} />
      </div>

      {!a.has_data ? (
        <div className="mt-6"><EmptyState icon={<Video className="size-5" />} title="No videos yet" sub="This channel has no public videos, or it hasn't been synced. Try Refresh." /></div>
      ) : (
        <>
          <ChannelAiCard channelId={id} />

          <div className="mt-6 grid gap-4 lg:grid-cols-3">
            <Card className="lg:col-span-2">
              <CardTitle sub="Views of each recent video, in upload order. Spikes are outliers.">Views per video</CardTitle>
              <ViewsTimeline data={a.timeline} />
            </Card>
            <Card>
              <CardTitle sub="Median views by upload day">Best day to post</CardTitle>
              <WeekdayBars data={a.weekday_stats} best={a.best_weekday} />
            </Card>
          </div>

          <div className="mt-4 grid gap-4 lg:grid-cols-3">
            <Card className="lg:col-span-2">
              <CardTitle
                sub="Videos with at least 2x the channel's median views. These show what the audience really wants."
                action={<Badge tone="warn"><Flame className="size-3" /> {a.outliers.length}</Badge>}
              >
                Boom videos
              </CardTitle>
              {a.outliers.length === 0 ? (
                <p className="py-6 text-center text-sm text-subtle">No outliers yet: this channel performs very evenly.</p>
              ) : (
                <div className="-mx-2 space-y-1">{a.outliers.map((v) => <VideoRow key={v.id} v={v} />)}</div>
              )}
            </Card>
            <Card>
              <CardTitle sub="Median views by format">Shorts vs long-form</CardTitle>
              <div className="space-y-3">
                {[["Long-form", a.long_form], ["Shorts", a.shorts]].map(([label, s]) => {
                  const st = s as { count: number; median_views: number };
                  const max = Math.max(a.long_form.median_views, a.shorts.median_views, 1);
                  return (
                    <div key={label as string}>
                      <div className="mb-1 flex justify-between text-sm"><span>{label as string}</span><span className="tabular-nums text-muted">{compact(st.median_views)}</span></div>
                      <div className="h-2 overflow-hidden rounded-full bg-white/5">
                        <div className="h-full rounded-full bg-brand-gradient" style={{ width: `${(st.median_views / max) * 100}%` }} />
                      </div>
                      <div className="mt-1 text-xs text-subtle">{st.count} videos</div>
                    </div>
                  );
                })}
              </div>
              <div className="mt-6 border-t border-line pt-4">
                <h4 className="mb-2 text-xs font-medium uppercase tracking-wider text-subtle">About</h4>
                <p className="line-clamp-6 whitespace-pre-line text-sm text-muted">{data.description || "No description."}</p>
              </div>
            </Card>
          </div>

          <Card className="mt-4">
            <CardTitle sub="Most-viewed among the recently analyzed videos">Top videos</CardTitle>
            <div className="-mx-2 grid gap-1 md:grid-cols-2">{a.top_videos.map((v) => <VideoRow key={v.id} v={v} />)}</div>
          </Card>
        </>
      )}
    </div>
  );
}
