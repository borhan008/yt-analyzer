import { Flame } from "lucide-react";
import type { VideoStat } from "@/lib/api";
import { cn, compact, duration, timeAgo } from "@/lib/utils";

export function BoomBadge({ score }: { score: number }) {
  const hot = score >= 2;
  return (
    <span className={cn(
      "inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 font-mono text-[11px] font-semibold tabular-nums",
      score >= 5 ? "bg-brand-gradient text-white" : hot ? "bg-brand/15 text-brand" : "bg-white/5 text-muted",
    )}>
      {hot && <Flame className="size-3" />}{score.toFixed(1)}x
    </span>
  );
}

export function VideoRow({ v, showChannel }: { v: VideoStat; showChannel?: boolean }) {
  return (
    <a href={v.url} target="_blank" rel="noreferrer" className="group flex items-center gap-3 rounded-xl p-2 transition hover:bg-white/[0.04]">
      <div className="relative aspect-video w-32 shrink-0 overflow-hidden rounded-lg bg-surface-2">
        {v.thumbnail_url && (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={v.thumbnail_url} alt="" className="size-full object-cover transition group-hover:scale-105" referrerPolicy="no-referrer" />
        )}
        {(v.is_short || v.duration_seconds > 0) && (
          <span className="absolute bottom-1 right-1 rounded bg-black/80 px-1 font-mono text-[10px] text-white">
            {v.is_short ? "SHORT" : duration(v.duration_seconds)}
          </span>
        )}
      </div>
      <div className="min-w-0 flex-1">
        <div className="line-clamp-2 text-sm font-medium leading-snug group-hover:text-fg">{v.title}</div>
        <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-subtle">
          {showChannel && v.channel_title && <span className="text-muted">{v.channel_title}</span>}
          <span>{compact(v.views)} views</span>
          <span>{v.engagement_rate}% eng.</span>
          <span>{timeAgo(v.published_at)}</span>
        </div>
      </div>
      <BoomBadge score={v.boom_score} />
    </a>
  );
}
