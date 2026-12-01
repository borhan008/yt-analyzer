"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ArrowLeft, ArrowRight, Check, Gauge, Loader2, RefreshCw, Sparkles, X } from "lucide-react";
import { api, type Idea, type IdeaKind, type ScriptOptions, type WeeklyPlan } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Button, Card, Input, Label, Select } from "@/components/ui";
import { AiError, kindMeta } from "@/components/ai-bits";
import { IdeaCard } from "@/components/idea-card";
import { ProgressBar } from "@/components/weekly-bits";

const steps = ["How many", "Pick ideas", "Script options", "Generate"];

const lengths: { id: ScriptOptions["length"]; label: string; sub: string; words: number; light: boolean }[] = [
  { id: "short", label: "Short", sub: "≤ 60 sec", words: 150, light: true },
  { id: "5", label: "5 min", sub: "quick video", words: 750, light: true },
  { id: "10", label: "8–10 min", sub: "standard", words: 1400, light: false },
  { id: "15", label: "15+ min", sub: "deep dive", words: 2400, light: false },
];

// Free AI tiers limit tokens per minute and per day. Roughly how much a plan asks for:
const FREE_MAX_VIDEOS = 3;
const HEAVY_WORDS = 4000;

function FreeKeyTip({ children, warn }: { children: React.ReactNode; warn?: boolean }) {
  return (
    <div className={cn("mt-4 flex items-start gap-2 rounded-xl border px-3 py-2.5 text-left text-xs",
      warn ? "border-warn/30 bg-warn/5 text-warn" : "border-line bg-white/[0.02] text-muted")}>
      <Gauge className="mt-0.5 size-3.5 shrink-0" />
      <div>{children}</div>
    </div>
  );
}
const tones = ["engaging and clear", "educational", "storytelling", "funny", "calm and relaxing", "energetic", "documentary"];

type GenState = { id: number; title: string; state: "waiting" | "working" | "done" | "error"; error?: string };

function Stepper({ step }: { step: number }) {
  return (
    <ol className="mb-8 flex items-center gap-2">
      {steps.map((s, i) => (
        <li key={s} className="flex flex-1 items-center gap-2">
          <span className={cn("grid size-7 shrink-0 place-items-center rounded-full border text-xs font-medium",
            i < step ? "border-brand bg-brand text-white" : i === step ? "border-brand text-brand" : "border-line-strong text-subtle")}>
            {i < step ? <Check className="size-3.5" /> : i + 1}
          </span>
          <span className={cn("hidden text-sm sm:inline", i === step ? "text-fg" : "text-subtle")}>{s}</span>
          {i < steps.length - 1 && <span className="h-px flex-1 bg-line-strong" />}
        </li>
      ))}
    </ol>
  );
}

export default function NewWeeklyPlanPage() {
  const router = useRouter();
  const [step, setStep] = useState(0);
  const [count, setCount] = useState(3);
  const [ideas, setIdeas] = useState<Idea[]>([]);
  const [saved, setSaved] = useState<Idea[]>([]);
  const [selected, setSelected] = useState<number[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [opts, setOpts] = useState<ScriptOptions>({
    length: "5", tone: "engaging and clear", language: "English", audience: "", hook: true, broll: true, cta: true, notes: "",
  });
  const [gen, setGen] = useState<GenState[]>([]);
  const [planId, setPlanId] = useState<number | null>(null);

  useEffect(() => { api<Idea[]>("/ideas?status=saved").then(setSaved).catch(() => {}); }, []);

  async function suggest() {
    setLoading(true);
    setError("");
    try {
      const fresh = await api<Idea[]>("/weekly/suggestions", { method: "POST", json: { count } });
      setIdeas(fresh);
      setSelected([]);
      setStep(1);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not get suggestions");
    } finally {
      setLoading(false);
    }
  }

  function toggle(id: number) {
    setSelected((s) => (s.includes(id) ? s.filter((x) => x !== id) : s.length < count ? [...s, id] : s));
  }

  async function generate() {
    setStep(3);
    setError("");
    let plan: WeeklyPlan;
    try {
      plan = await api<WeeklyPlan>("/weekly", { method: "POST", json: { count, idea_ids: selected, options: opts } });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not create the plan");
      setStep(2);
      return;
    }
    setPlanId(plan.id);
    const states: GenState[] = plan.items.map((i) => ({ id: i.id, title: i.title, state: "waiting" }));
    setGen(states);
    // One script per request keeps each call short, and lets us show progress.
    for (let n = 0; n < states.length; n++) {
      setGen((g) => g.map((x, i) => (i === n ? { ...x, state: "working" } : x)));
      try {
        await api(`/weekly/items/${states[n].id}/generate`, { method: "POST" });
        setGen((g) => g.map((x, i) => (i === n ? { ...x, state: "done" } : x)));
      } catch (e) {
        setGen((g) => g.map((x, i) => (i === n ? { ...x, state: "error", error: e instanceof Error ? e.message : "Failed" } : x)));
      }
    }
  }

  const pool = [...ideas, ...saved.filter((s) => !ideas.some((i) => i.id === s.id))];
  const grouped = (["booming", "new", "for_you"] as IdeaKind[]).map((k) => ({ kind: k, items: ideas.filter((i) => i.kind === k) }))
    .filter((g) => g.items.length);
  const doneCount = gen.filter((g) => g.state === "done" || g.state === "error").length;
  const finished = gen.length > 0 && doneCount === gen.length;
  const lengthMeta = lengths.find((l) => l.id === opts.length) ?? lengths[1];
  const plannedVideos = step >= 2 ? selected.length : count;
  const totalWords = plannedVideos * lengthMeta.words;
  const heavy = totalWords > HEAVY_WORDS;

  return (
    <div className="mx-auto max-w-5xl">
      <Link href="/weekly" className="mb-5 inline-flex items-center gap-1.5 text-sm text-muted hover:text-fg"><ArrowLeft className="size-4" /> Weekly plan</Link>
      <h1 className="mb-6 text-2xl font-semibold tracking-tight">Plan this week</h1>
      <Stepper step={step} />
      {error && <div className="mb-4"><AiError message={error} /></div>}

      {step === 0 && (
        <Card className="mx-auto max-w-xl text-center">
          <h2 className="text-lg font-semibold">How many videos do you want to make this week?</h2>
          <p className="mt-1 text-sm text-muted">Be realistic. Finishing 2 beats planning 7.</p>
          <div className="mt-6 flex flex-wrap justify-center gap-2">
            {[1, 2, 3, 4, 5, 6, 7].map((n) => (
              <button key={n} onClick={() => setCount(n)} title={n <= FREE_MAX_VIDEOS ? "Works well on free AI keys" : "May hit free-key limits"} className={cn(
                "relative size-12 rounded-xl border text-lg font-semibold transition",
                count === n ? "border-brand bg-brand/15 text-fg ring-1 ring-brand/50" : "border-line-strong text-muted hover:border-white/30 hover:text-fg",
              )}>
                {n}
                {n <= FREE_MAX_VIDEOS && <span className="absolute -top-1 -right-1 size-2 rounded-full bg-good" />}
              </button>
            ))}
          </div>
          <p className="mt-2 text-xs text-subtle"><span className="mr-1 inline-block size-2 rounded-full bg-good" />Recommended on free AI keys</p>
          {count > FREE_MAX_VIDEOS ? (
            <FreeKeyTip warn>
              <b>{count} scripts is a lot for free API keys.</b> Free tiers limit requests per minute and per day, so some
              scripts may fail with a rate limit. Pick {FREE_MAX_VIDEOS} or fewer, or add a backup model / second key on the API keys page.
            </FreeKeyTip>
          ) : (
            <FreeKeyTip>On free API keys, 1–{FREE_MAX_VIDEOS} videos with Short or 5-minute scripts work best. You can always plan more next week.</FreeKeyTip>
          )}
          <p className="mt-4 text-xs text-subtle">AI will suggest {Math.min(count + 3, 10)} ideas so you have room to choose.</p>
          <Button className="mt-6" size="lg" onClick={suggest} loading={loading}>{!loading && <Sparkles className="size-4" />} Suggest ideas</Button>
        </Card>
      )}

      {step === 1 && (
        <div>
          <div className="sticky top-14 z-20 -mx-4 mb-5 flex flex-wrap items-center gap-3 border-b border-line bg-bg/85 px-4 py-3 backdrop-blur lg:top-0">
            <span className="text-sm"><span className="font-semibold text-fg">{selected.length}</span><span className="text-muted"> / {count} selected</span></span>
            <div className="ml-auto flex gap-2">
              <Button variant="secondary" size="sm" onClick={suggest} loading={loading}>{!loading && <RefreshCw className="size-3.5" />} New suggestions</Button>
              <Button size="sm" disabled={selected.length === 0} onClick={() => setStep(2)}>Next <ArrowRight className="size-3.5" /></Button>
            </div>
          </div>
          {grouped.map((g) => (
            <section key={g.kind} className="mb-6">
              <h3 className="mb-3 text-sm font-semibold">{kindMeta[g.kind].label}</h3>
              <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
                {g.items.map((i) => <IdeaCard key={i.id} idea={i} selected={selected.includes(i.id)} onSelect={() => toggle(i.id)} />)}
              </div>
            </section>
          ))}
          {saved.filter((s) => !ideas.some((i) => i.id === s.id)).length > 0 && (
            <section className="mb-6">
              <h3 className="mb-3 text-sm font-semibold">Your saved ideas</h3>
              <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
                {saved.filter((s) => !ideas.some((i) => i.id === s.id)).map((i) => (
                  <IdeaCard key={i.id} idea={i} selected={selected.includes(i.id)} onSelect={() => toggle(i.id)} />
                ))}
              </div>
            </section>
          )}
        </div>
      )}

      {step === 2 && (
        <div className="grid gap-4 lg:grid-cols-3">
          <Card className="lg:col-span-2">
            <h2 className="font-semibold">Script options</h2>
            <p className="mt-1 text-sm text-muted">These apply to all {selected.length} scripts. You can regenerate any script later.</p>
            <div className="mt-5">
              <Label>Video length</Label>
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                {lengths.map((l) => (
                  <button key={l.id} onClick={() => setOpts({ ...opts, length: l.id })} className={cn(
                    "rounded-xl border p-3 text-left transition",
                    opts.length === l.id ? "border-brand bg-brand/10 ring-1 ring-brand/40" : "border-line-strong hover:border-white/30",
                  )}>
                    <div className="flex items-center gap-1.5 font-medium">{l.label}
                      {l.light && <span className="rounded bg-good/15 px-1 text-[10px] font-medium text-good">free-key friendly</span>}</div>
                    <div className="text-xs text-subtle">{l.sub}</div>
                  </button>
                ))}
              </div>
              <FreeKeyTip warn={heavy}>
                About <b>{totalWords.toLocaleString()} words</b> to generate ({selected.length} × {lengthMeta.label}).{" "}
                {heavy
                  ? "That's heavy for free API keys and may hit a rate limit. Choose Short or 5 min, or fewer videos."
                  : "This should fit comfortably in a free API key's limits."}
              </FreeKeyTip>
            </div>
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <div>
                <Label htmlFor="tone">Tone</Label>
                <Select id="tone" value={opts.tone} onChange={(e) => setOpts({ ...opts, tone: e.target.value })}>
                  {tones.map((t) => <option key={t} value={t}>{t[0].toUpperCase() + t.slice(1)}</option>)}
                </Select>
              </div>
              <div>
                <Label htmlFor="lang">Language</Label>
                <Input id="lang" value={opts.language} onChange={(e) => setOpts({ ...opts, language: e.target.value })} placeholder="English, Bangla, Hindi…" />
              </div>
              <div className="sm:col-span-2">
                <Label htmlFor="aud">Target audience (optional)</Label>
                <Input id="aud" value={opts.audience} onChange={(e) => setOpts({ ...opts, audience: e.target.value })} placeholder="e.g. university students new to programming" />
              </div>
              <div className="sm:col-span-2">
                <Label htmlFor="notes">Anything else? (optional)</Label>
                <textarea id="notes" rows={3} value={opts.notes} maxLength={500} onChange={(e) => setOpts({ ...opts, notes: e.target.value })}
                  placeholder="e.g. mention my free course, avoid slang, I film at my desk"
                  className="w-full rounded-lg border border-line-strong bg-bg px-3 py-2 text-sm outline-none placeholder:text-subtle focus:border-brand/60 focus:ring-2 focus:ring-brand/20" />
              </div>
            </div>
            <div className="mt-4 flex flex-wrap gap-4">
              {([["hook", "Strong opening hook"], ["broll", "B-roll / visual notes"], ["cta", "Call to action at the end"]] as const).map(([k, label]) => (
                <label key={k} className="flex cursor-pointer items-center gap-2 text-sm text-muted">
                  <input type="checkbox" checked={opts[k]} onChange={(e) => setOpts({ ...opts, [k]: e.target.checked })} className="size-4 accent-[#ff3b4e]" />
                  {label}
                </label>
              ))}
            </div>
            <div className="mt-6 flex gap-2">
              <Button variant="ghost" onClick={() => setStep(1)}><ArrowLeft className="size-4" /> Back</Button>
              <Button onClick={generate}><Sparkles className="size-4" /> Generate {selected.length} script{selected.length > 1 ? "s" : ""}</Button>
            </div>
          </Card>
          <Card>
            <h3 className="mb-3 text-sm font-semibold">Your week</h3>
            <ol className="space-y-2">
              {selected.map((id, n) => {
                const i = pool.find((x) => x.id === id);
                return i ? (
                  <li key={id} className="flex gap-2 text-sm">
                    <span className="font-mono text-xs text-subtle">{n + 1}.</span>
                    <span className="flex-1">{i.title}</span>
                    <button onClick={() => toggle(id)} aria-label="Remove" className="text-subtle hover:text-fg"><X className="size-3.5" /></button>
                  </li>
                ) : null;
              })}
            </ol>
          </Card>
        </div>
      )}

      {step === 3 && (
        <Card className="mx-auto max-w-2xl">
          <h2 className="text-lg font-semibold">{finished ? "Your week is ready" : "Writing your scripts…"}</h2>
          <p className="mt-1 text-sm text-muted">{finished ? "All scripts are saved. You can open them any time from the weekly plan." : "Each script takes 10–30 seconds. Keep this tab open."}</p>
          <ProgressBar percent={gen.length ? Math.round((doneCount / gen.length) * 100) : 5} className="mt-5" />
          <ul className="mt-5 space-y-2">
            {gen.map((g) => (
              <li key={g.id} className="flex items-start gap-3 rounded-lg border border-line bg-bg/40 p-3 text-sm">
                <span className="mt-0.5">
                  {g.state === "working" ? <Loader2 className="size-4 animate-spin text-brand" />
                    : g.state === "done" ? <Check className="size-4 text-good" />
                    : g.state === "error" ? <X className="size-4 text-bad" />
                    : <span className="block size-4 rounded-full border border-line-strong" />}
                </span>
                <div className="flex-1">
                  <div>{g.title}</div>
                  {g.error && <div className="mt-1 text-xs text-bad">{g.error}. You can retry from the script page.</div>}
                </div>
              </li>
            ))}
          </ul>
          {finished && (
            <div className="mt-6 flex gap-2">
              <Button onClick={() => router.push("/weekly")}>Go to weekly plan <ArrowRight className="size-4" /></Button>
              {planId && gen[0] && <Link href={`/weekly/items/${gen[0].id}`}><Button variant="secondary">Read first script</Button></Link>}
            </div>
          )}
        </Card>
      )}
    </div>
  );
}
