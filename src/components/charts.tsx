"use client";

import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { compact } from "@/lib/utils";

const axis = { stroke: "#71717a", fontSize: 11, tickLine: false, axisLine: false } as const;

function TooltipBox({ title, lines }: { title: string; lines: string[] }) {
  return (
    <div className="max-w-64 rounded-lg border border-line-strong bg-surface-2 px-3 py-2 text-xs shadow-xl">
      <div className="mb-1 line-clamp-2 font-medium text-fg">{title}</div>
      {lines.map((l) => <div key={l} className="text-muted">{l}</div>)}
    </div>
  );
}

type Point = { date: string | null; views: number; title: string; boom_score: number };

export function ViewsTimeline({ data }: { data: Point[] }) {
  const rows = data.map((d) => ({ ...d, label: d.date ? new Date(d.date).toLocaleDateString("en", { month: "short", day: "numeric" }) : "" }));
  return (
    <ResponsiveContainer width="100%" height={260}>
      <AreaChart data={rows} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
        <defs>
          <linearGradient id="viewsFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#ff3b4e" stopOpacity={0.35} />
            <stop offset="100%" stopColor="#ff3b4e" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="rgba(255,255,255,0.05)" vertical={false} />
        <XAxis dataKey="label" {...axis} minTickGap={24} />
        <YAxis {...axis} tickFormatter={(v) => compact(v)} width={56} />
        <Tooltip
          cursor={{ stroke: "rgba(255,255,255,0.15)" }}
          content={({ active, payload }) => {
            if (!active || !payload?.length) return null;
            const p = payload[0].payload as Point & { label: string };
            return <TooltipBox title={p.title} lines={[`${compact(p.views)} views · ${p.label}`, `Boom score ${p.boom_score}x`]} />;
          }}
        />
        <Area type="monotone" dataKey="views" stroke="#ff3b4e" strokeWidth={2} fill="url(#viewsFill)" />
      </AreaChart>
    </ResponsiveContainer>
  );
}

export function WeekdayBars({ data, best }: { data: { day: string; videos: number; median_views: number }[]; best: string | null }) {
  return (
    <ResponsiveContainer width="100%" height={220}>
      <BarChart data={data} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
        <CartesianGrid stroke="rgba(255,255,255,0.05)" vertical={false} />
        <XAxis dataKey="day" {...axis} />
        <YAxis {...axis} tickFormatter={(v) => compact(v)} width={56} />
        <Tooltip
          cursor={{ fill: "rgba(255,255,255,0.04)" }}
          content={({ active, payload }) => {
            if (!active || !payload?.length) return null;
            const p = payload[0].payload as { day: string; videos: number; median_views: number };
            return <TooltipBox title={p.day} lines={[`Median ${compact(p.median_views)} views`, `${p.videos} videos`]} />;
          }}
        />
        <Bar dataKey="median_views" radius={[6, 6, 0, 0]}>
          {data.map((d) => <Cell key={d.day} fill={d.day === best ? "#ff3b4e" : "rgba(255,255,255,0.14)"} />)}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

export function CompareBars({ data }: { data: { title: string; median_views: number; is_mine: boolean }[] }) {
  return (
    <ResponsiveContainer width="100%" height={Math.max(160, data.length * 44)}>
      <BarChart data={data} layout="vertical" margin={{ top: 0, right: 16, left: 0, bottom: 0 }}>
        <XAxis type="number" hide />
        <YAxis type="category" dataKey="title" {...axis} width={130} tickFormatter={(t: string) => (t.length > 18 ? t.slice(0, 17) + "…" : t)} />
        <Tooltip
          cursor={{ fill: "rgba(255,255,255,0.04)" }}
          content={({ active, payload }) => {
            if (!active || !payload?.length) return null;
            const p = payload[0].payload as { title: string; median_views: number };
            return <TooltipBox title={p.title} lines={[`Median ${compact(p.median_views)} views per video`]} />;
          }}
        />
        <Bar dataKey="median_views" radius={[0, 6, 6, 0]} barSize={18}>
          {data.map((d) => <Cell key={d.title} fill={d.is_mine ? "#ff3b4e" : "rgba(255,255,255,0.18)"} />)}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
