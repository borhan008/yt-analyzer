"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { CalendarPlus, Lightbulb, Sparkles } from "lucide-react";
import { api, type Idea, type IdeaKind } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Button, EmptyState, PageHeader, Select, Spinner } from "@/components/ui";
import { AiError } from "@/components/ai-bits";
import { IdeaCard } from "@/components/idea-card";

const tabs: { id: "all" | IdeaKind | "saved"; label: string }[] = [
  { id: "all", label: "All" },
  { id: "booming", label: "🔥 Booming" },
  { id: "new", label: "✨ New" },
  { id: "for_you", label: "🎯 For you" },
  { id: "saved", label: "Saved" },
];

export default function IdeasPage() {
  const [ideas, setIdeas] = useState<Idea[] | null>(null);
  const [tab, setTab] = useState<(typeof tabs)[number]["id"]>("all");
  const [count, setCount] = useState("9");
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => { api<Idea[]>("/ideas").then(setIdeas); }, []);

  async function generate() {
    setRunning(true);
    setError("");
    try {
      const fresh = await api<Idea[]>("/ideas/generate", { method: "POST", json: { count: Number(count) } });
      setIdeas((prev) => [...fresh, ...(prev ?? [])]);
      setTab("all");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not generate ideas");
    } finally {
      setRunning(false);
    }
  }

  async function setStatus(idea: Idea, status: Idea["status"]) {
    const updated = await api<Idea>(`/ideas/${idea.id}`, { method: "PATCH", json: { status } });
    setIdeas((prev) => (prev ?? []).filter((i) => status !== "dismissed" || i.id !== idea.id).map((i) => (i.id === idea.id ? updated : i)));
  }

  const shown = (ideas ?? []).filter((i) => tab === "all" || (tab === "saved" ? i.status === "saved" : i.kind === tab));

  return (
    <div>
      <PageHeader
        title="Video ideas"
        sub="AI ideas built from the real outlier videos in your niche."
        action={
          <div className="flex gap-2">
            <Select value={count} onChange={(e) => setCount(e.target.value)} className="w-28" aria-label="How many ideas">
              {[3, 6, 9, 12].map((n) => <option key={n} value={n}>{n} ideas</option>)}
            </Select>
            <Button onClick={generate} loading={running}>{!running && <Sparkles className="size-4" />} Generate</Button>
          </div>
        }
      />
      {error && <div className="mb-4"><AiError message={error} /></div>}

      <div className="mb-5 flex flex-wrap items-center gap-1.5">
        {tabs.map((t) => (
          <button key={t.id} onClick={() => setTab(t.id)} className={cn(
            "rounded-full border px-3 py-1 text-sm transition",
            tab === t.id ? "border-line-strong bg-white/10 text-fg" : "border-transparent text-muted hover:text-fg",
          )}>{t.label}</button>
        ))}
        <Link href="/weekly/new" className="ml-auto inline-flex items-center gap-1.5 text-sm text-muted hover:text-fg">
          <CalendarPlus className="size-4" /> Plan this week
        </Link>
      </div>

      {ideas === null ? (
        <div className="grid place-items-center py-20"><Spinner /></div>
      ) : shown.length === 0 ? (
        <EmptyState icon={<Lightbulb className="size-5" />} title={ideas.length ? "Nothing in this tab" : "No ideas yet"}
          sub="Generate ideas: booming angles on proven topics, something new for your niche, and ideas tailored to your channel."
          action={<Button onClick={generate} loading={running}><Sparkles className="size-4" /> Generate ideas</Button>} />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {shown.map((i) => <IdeaCard key={i.id} idea={i} onStatus={(s) => setStatus(i, s)} />)}
        </div>
      )}
    </div>
  );
}
