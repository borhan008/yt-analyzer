"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowRight, CalendarClock, Check, Eye, Flame, Gauge, KeyRound, Lightbulb, Tv, Users } from "lucide-react";
import { api, type VideoStat } from "@/lib/api";
import { cn, compact } from "@/lib/utils";
import { Card, CardTitle, Spinner, Stat } from "@/components/ui";
import { ChannelAvatar } from "@/components/channel-avatar";
import { CompareBars, ViewsTimeline } from "@/components/charts";
import { VideoRow } from "@/components/video-row";
import { useUser } from "@/components/app-shell";

type Overview = {
  my_channel: null | {
    id: number; title: string; thumbnail_url: string | null; subscribers: number; total_views: number; video_count: number;
    median_views: number; uploads_per_week: number; engagement_rate: number; best_weekday: string | null;
    timeline: { date: string | null; views: number; title: string; boom_score: number }[];
  };
  channel_count: number;
  competitor_count: number;
  keys: { total: number; available: number; youtube: number; ai: number };
  top_outliers: VideoStat[];
  comparison: { id: number; title: string; is_mine: boolean; subscribers: number; median_views: number; uploads_per_week: number; engagement_rate: number }[];
};

function Onboarding({ o }: { o: Overview }) {
  const steps = [
    { done: !!o.my_channel, title: "Add your channel", text: "Mark it as \"This is my channel\".", href: "/channels" },
    { done: o.competitor_count >= 2, title: "Add 2+ competitors", text: "Channels in your niche to learn from.", href: "/channels" },
    { done: o.keys.ai > 0, title: "Add an AI key (Gemini / Groq)", text: "Powers ideas, the weekly plan and posts.", href: "/keys" },
    { done: o.keys.youtube > 0, optional: true, title: "YouTube API key", text: "Optional: 50 videos, comments and lengths instead of 15.", href: "/keys" },
  ];
  const required = steps.filter((s) => !s.optional);
  const done = required.filter((s) => s.done).length;
  if (done === required.length) return null;
  return (
    <Card className="mb-6 overflow-hidden p-0">
      <div className="flex items-center justify-between border-b border-line px-5 py-4">
        <div>
          <h3 className="text-sm font-semibold">Get set up</h3>
          <p className="text-xs text-subtle">{done} of {required.length} done</p>
        </div>
        <div className="h-1.5 w-32 overflow-hidden rounded-full bg-white/5">
          <div className="h-full bg-brand-gradient transition-all" style={{ width: `${(done / required.length) * 100}%` }} />
        </div>
      </div>
      <div className="grid sm:grid-cols-2 lg:grid-cols-4">
        {steps.map((s, i) => (
          <Link key={s.title} href={s.href} className={cn("group flex gap-3 border-line p-5 transition hover:bg-white/[0.03]", i > 0 && "border-t sm:border-t-0 sm:border-l")}>
            <span className={cn("grid size-6 shrink-0 place-items-center rounded-full border text-xs", s.done ? "border-good/40 bg-good/15 text-good" : "border-line-strong text-subtle")}>
              {s.done ? <Check className="size-3.5" /> : i + 1}
            </span>
            <div>
              <div className={cn("text-sm font-medium", s.done && "text-muted line-through")}>
                {s.title}
                {s.optional && <span className="ml-1.5 rounded bg-white/5 px-1.5 py-0.5 text-[10px] font-normal text-subtle">Optional</span>}
              </div>
              <div className="text-xs text-subtle">{s.text}</div>
            </div>
          </Link>
        ))}
      </div>
    </Card>
  );
}

export default function DashboardPage() {
  const user = useUser();
  const [o, setO] = useState<Overview | null>(null);

  useEffect(() => { api<Overview>("/dashboard").then(setO); }, []);

  if (!o) return <div className="grid place-items-center py-20"><Spinner /></div>;
  const m = o.my_channel;
  const hour = new Date().getHours();
  const greeting = hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening";

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-2xl font-semibold tracking-tight">{greeting}, {user?.name.split(" ")[0]}</h1>
        <p className="mt-1 text-sm text-muted">Here&apos;s how your channel and your niche are doing.</p>
      </div>

      <Onboarding o={o} />

      {m ? (
        <>
          <div className="mb-4 flex items-center gap-3">
            <ChannelAvatar src={m.thumbnail_url} title={m.title} size={36} />
            <Link href={`/channels/${m.id}`} className="font-semibold hover:text-brand">{m.title}</Link>
          </div>
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <Stat label="Subscribers" value={compact(m.subscribers)} icon={<Users className="size-4" />} sub={m.total_views ? `${compact(m.total_views)} lifetime views` : undefined} />
            <Stat label="Median views" value={compact(m.median_views)} icon={<Eye className="size-4" />} sub="per recent video" />
            <Stat label="Uploads / week" value={m.uploads_per_week} icon={<CalendarClock className="size-4" />} sub={m.best_weekday ? `Best day: ${m.best_weekday}` : "last 90 days"} />
            <Stat label="Engagement" value={`${m.engagement_rate}%`} icon={<Gauge className="size-4" />} sub="likes + comments / views" />
          </div>
          {m.timeline.length > 0 && (
            <Card className="mt-4">
              <CardTitle sub="Your last 30 uploads">Views per video</CardTitle>
              <ViewsTimeline data={m.timeline} />
            </Card>
          )}
        </>
      ) : (
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          <Stat label="Channels tracked" value={o.channel_count} icon={<Tv className="size-4" />} />
          <Stat label="Competitors" value={o.competitor_count} icon={<Users className="size-4" />} />
          <Stat label="API keys" value={`${o.keys.available}/${o.keys.total}`} icon={<KeyRound className="size-4" />} sub="available now" />
          <Stat label="Boom videos found" value={o.top_outliers.length} icon={<Flame className="size-4" />} />
        </div>
      )}

      <div className="mt-4 grid gap-4 lg:grid-cols-5">
        <Card className="lg:col-span-3">
          <CardTitle sub="Biggest outliers across every channel you track" action={<Flame className="size-4 text-brand" />}>
            What&apos;s booming in your niche
          </CardTitle>
          {o.top_outliers.length === 0 ? (
            <p className="py-8 text-center text-sm text-subtle">Add channels to discover breakout videos.</p>
          ) : (
            <div className="-mx-2 space-y-1">{o.top_outliers.map((v) => <VideoRow key={`${v.channel_id}-${v.id}`} v={v} showChannel />)}</div>
          )}
        </Card>
        <div className="space-y-4 lg:col-span-2">
          <Card>
            <CardTitle sub="Median views per video">You vs competitors</CardTitle>
            {o.comparison.length === 0 ? (
              <p className="py-6 text-center text-sm text-subtle">No channels yet.</p>
            ) : (
              <CompareBars data={[...o.comparison].sort((a, b) => b.median_views - a.median_views)} />
            )}
          </Card>
          <Card className="relative overflow-hidden">
            <div className="absolute -right-10 -top-10 size-40 rounded-full bg-brand/20 blur-3xl" />
            <Lightbulb className="relative size-5 text-brand" />
            <h3 className="relative mt-3 font-semibold">Turn these outliers into your week</h3>
            <p className="relative mt-1 text-sm text-muted">Pick how many videos, choose AI ideas, and get ready-to-record scripts.</p>
            <div className="relative mt-4 flex flex-wrap gap-4">
              <Link href="/weekly/new" className="inline-flex items-center gap-1 text-sm font-medium text-fg hover:text-brand">
                Plan this week <ArrowRight className="size-4" />
              </Link>
              <Link href="/ideas" className="inline-flex items-center gap-1 text-sm text-muted hover:text-fg">Video ideas</Link>
              <Link href="/posts" className="inline-flex items-center gap-1 text-sm text-muted hover:text-fg">Today&apos;s post</Link>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
