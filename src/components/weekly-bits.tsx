"use client";

import Link from "next/link";
import { Check, FileText, PenLine } from "lucide-react";
import type { WeeklyItem, WeeklyPlan } from "@/lib/api";
import { cn } from "@/lib/utils";
import { KindBadge } from "@/components/ai-bits";

export function fmtRange(p: Pick<WeeklyPlan, "week_start" | "week_end">) {
  const o: Intl.DateTimeFormatOptions = { month: "short", day: "numeric" };
  return `${new Date(p.week_start + "T00:00:00").toLocaleDateString("en", o)} – ${new Date(p.week_end + "T00:00:00").toLocaleDateString("en", o)}`;
}

export function ProgressBar({ percent, className }: { percent: number; className?: string }) {
  return (
    <div className={cn("h-2 overflow-hidden rounded-full bg-white/5", className)}>
      <div className="h-full rounded-full bg-brand-gradient transition-all duration-500" style={{ width: `${percent}%` }} />
    </div>
  );
}

export function ProgressRing({ percent, size = 88 }: { percent: number; size?: number }) {
  const r = (size - 10) / 2;
  const c = 2 * Math.PI * r;
  return (
    <div className="relative grid place-items-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} stroke="rgba(255,255,255,0.08)" strokeWidth="8" fill="none" />
        <circle cx={size / 2} cy={size / 2} r={r} stroke="url(#ringGrad)" strokeWidth="8" fill="none" strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c - (c * percent) / 100} className="transition-all duration-700" />
        <defs>
          <linearGradient id="ringGrad" x1="0" x2="1"><stop offset="0%" stopColor="#ff3b4e" /><stop offset="100%" stopColor="#ff8a3d" /></linearGradient>
        </defs>
      </svg>
      <span className="absolute text-lg font-semibold tabular-nums">{percent}%</span>
    </div>
  );
}

const statusStyle = {
  planned: "text-subtle",
  scripted: "text-sky-300",
  done: "text-good",
};

export function ItemRow({ item, onToggleDone, busy }: { item: WeeklyItem; onToggleDone: () => void; busy?: boolean }) {
  const done = item.status === "done";
  return (
    <div className={cn("flex items-center gap-3 rounded-xl border border-line bg-bg/40 p-3 transition", done && "opacity-70")}>
      <button
        onClick={onToggleDone}
        disabled={busy}
        aria-label={done ? "Mark as not done" : "Mark as done"}
        className={cn("grid size-6 shrink-0 place-items-center rounded-md border transition",
          done ? "border-good bg-good text-bg" : "border-line-strong hover:border-good")}
      >
        {done && <Check className="size-4" strokeWidth={3} />}
      </button>
      <div className="min-w-0 flex-1">
        <Link href={`/weekly/items/${item.id}`} className={cn("block truncate font-medium hover:text-brand", done && "line-through")}>{item.title}</Link>
        <div className="mt-1 flex flex-wrap items-center gap-2 text-xs">
          <KindBadge kind={item.kind} />
          <span className={statusStyle[item.status]}>{item.status === "planned" ? "No script yet" : item.status === "scripted" ? "Script ready" : "Done"}</span>
          {item.error && !item.has_script && <span className="text-bad">Script failed</span>}
        </div>
      </div>
      <Link href={`/weekly/items/${item.id}`}
        className="inline-flex shrink-0 items-center gap-1.5 rounded-md border border-line-strong bg-surface-2 px-2.5 py-1.5 text-xs text-muted hover:text-fg">
        {item.has_script ? <><FileText className="size-3.5" /> Script</> : <><PenLine className="size-3.5" /> Write</>}
      </Link>
    </div>
  );
}
