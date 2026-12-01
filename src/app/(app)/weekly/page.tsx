"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { CalendarDays, CalendarPlus, ChevronDown, Trash2 } from "lucide-react";
import { api, type WeeklyItem, type WeeklyPlan } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Button, Card, EmptyState, PageHeader, Spinner } from "@/components/ui";
import { ItemRow, ProgressBar, ProgressRing, fmtRange } from "@/components/weekly-bits";

export default function WeeklyPage() {
  const [plans, setPlans] = useState<WeeklyPlan[] | null>(null);
  const [busy, setBusy] = useState<number | null>(null);
  const [open, setOpen] = useState<number | null>(null);

  useEffect(() => { api<WeeklyPlan[]>("/weekly").then(setPlans); }, []);

  async function toggle(item: WeeklyItem) {
    setBusy(item.id);
    const status = item.status === "done" ? (item.has_script ? "scripted" : "planned") : "done";
    try {
      const updated = await api<WeeklyPlan>(`/weekly/items/${item.id}`, { method: "PATCH", json: { status } });
      setPlans((prev) => (prev ?? []).map((p) => (p.id === updated.id ? updated : p)));
    } finally {
      setBusy(null);
    }
  }

  async function remove(p: WeeklyPlan) {
    if (!confirm(`Delete the plan for ${fmtRange(p)} and its scripts?`)) return;
    await api(`/weekly/${p.id}`, { method: "DELETE" });
    setPlans((prev) => (prev ?? []).filter((x) => x.id !== p.id));
  }

  if (plans === null) return <div className="grid place-items-center py-20"><Spinner /></div>;
  const current = plans.filter((p) => p.is_current);
  const past = plans.filter((p) => !p.is_current);
  const totalDone = plans.reduce((n, p) => n + p.progress.done, 0);
  const totalVideos = plans.reduce((n, p) => n + p.progress.total, 0);

  return (
    <div>
      <PageHeader
        title="Weekly plan"
        sub="Pick how many videos to make, choose from AI ideas, get full scripts and tick them off."
        action={<Link href="/weekly/new"><Button><CalendarPlus className="size-4" /> {current.length ? "Add another plan" : "Plan this week"}</Button></Link>}
      />

      {plans.length === 0 ? (
        <EmptyState icon={<CalendarDays className="size-5" />} title="No weekly plan yet"
          sub="Choose how many videos you want this week. AI suggests booming, new and for-you ideas, you pick, and it writes the scripts."
          action={<Link href="/weekly/new"><Button><CalendarPlus className="size-4" /> Plan this week</Button></Link>} />
      ) : (
        <div className="space-y-6">
          {current.map((p) => (
            <Card key={p.id} className="relative overflow-hidden">
              <div className="absolute -right-20 -top-20 size-56 rounded-full bg-brand/10 blur-3xl" />
              <div className="relative flex flex-col gap-5 sm:flex-row sm:items-center">
                <ProgressRing percent={p.progress.percent} />
                <div className="flex-1">
                  <div className="text-xs font-medium uppercase tracking-wider text-brand">This week</div>
                  <h2 className="mt-0.5 text-xl font-semibold">{fmtRange(p)}</h2>
                  <p className="mt-1 text-sm text-muted">
                    {p.progress.done} of {p.progress.total} videos done · {p.progress.scripted} scripts ready
                  </p>
                </div>
                <Button size="sm" variant="ghost" onClick={() => remove(p)} aria-label="Delete plan"><Trash2 className="size-4" /></Button>
              </div>
              <div className="relative mt-5 space-y-2">
                {p.items.map((i) => <ItemRow key={i.id} item={i} busy={busy === i.id} onToggleDone={() => toggle(i)} />)}
              </div>
            </Card>
          ))}

          {current.length === 0 && (
            <Card className="flex flex-col items-center gap-3 py-8 text-center sm:flex-row sm:text-left">
              <CalendarPlus className="size-6 text-brand" />
              <div className="flex-1"><div className="font-medium">No plan for this week yet</div><div className="text-sm text-muted">Keep the streak going.</div></div>
              <Link href="/weekly/new"><Button>Plan this week</Button></Link>
            </Card>
          )}

          {past.length > 0 && (
            <div>
              <div className="mb-3 flex items-baseline justify-between">
                <h2 className="text-sm font-semibold">Past weeks</h2>
                <span className="text-xs text-subtle">{totalDone} of {totalVideos} videos done overall</span>
              </div>
              <div className="space-y-2">
                {past.map((p) => (
                  <Card key={p.id} className="p-0">
                    <button onClick={() => setOpen(open === p.id ? null : p.id)} className="flex w-full items-center gap-4 px-5 py-4 text-left">
                      <div className="w-32 shrink-0 text-sm font-medium">{fmtRange(p)}</div>
                      <ProgressBar percent={p.progress.percent} className="flex-1" />
                      <span className="w-16 text-right text-xs tabular-nums text-muted">{p.progress.done}/{p.progress.total}</span>
                      <ChevronDown className={cn("size-4 text-subtle transition", open === p.id && "rotate-180")} />
                    </button>
                    {open === p.id && (
                      <div className="space-y-2 border-t border-line px-5 py-4">
                        {p.items.map((i) => <ItemRow key={i.id} item={i} busy={busy === i.id} onToggleDone={() => toggle(i)} />)}
                        <div className="flex justify-end"><Button size="sm" variant="ghost" onClick={() => remove(p)}><Trash2 className="size-3.5" /> Delete</Button></div>
                      </div>
                    )}
                  </Card>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
