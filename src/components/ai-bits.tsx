"use client";

import Link from "next/link";
import { useState } from "react";
import { Check, Copy, Flame, Sparkles, Target } from "lucide-react";
import type { IdeaKind } from "@/lib/api";
import { cn } from "@/lib/utils";

/** Error box for AI calls: turns "no key" errors into a helpful link. */
export function AiError({ message }: { message: string }) {
  const noKey = /no usable text api key/i.test(message);
  return (
    <div className="rounded-lg border border-bad/30 bg-bad/10 px-3 py-2 text-sm text-bad">
      {noKey ? (
        <>You need an AI key for this. <Link href="/keys" className="font-medium underline underline-offset-2">Add a free Gemini or Groq key</Link>.</>
      ) : message}
    </div>
  );
}

export const kindMeta: Record<IdeaKind, { label: string; icon: typeof Flame; cls: string }> = {
  booming: { label: "Booming", icon: Flame, cls: "border-brand/25 bg-brand/10 text-brand" },
  new: { label: "Something new", icon: Sparkles, cls: "border-sky-400/25 bg-sky-400/10 text-sky-300" },
  for_you: { label: "For your channel", icon: Target, cls: "border-good/25 bg-good/10 text-good" },
};

export function KindBadge({ kind }: { kind: IdeaKind }) {
  const m = kindMeta[kind] ?? kindMeta.new;
  const Icon = m.icon;
  return (
    <span className={cn("inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-medium", m.cls)}>
      <Icon className="size-3" /> {m.label}
    </span>
  );
}

export function ScoreMeter({ score }: { score: number }) {
  return (
    <div className="flex items-center gap-2" title="Predicted breakout potential (AI estimate, 0-10)">
      <div className="h-1.5 w-16 overflow-hidden rounded-full bg-white/5">
        <div className="h-full rounded-full bg-brand-gradient" style={{ width: `${Math.min(100, score * 10)}%` }} />
      </div>
      <span className="font-mono text-xs tabular-nums text-muted">{score.toFixed(1)}</span>
    </div>
  );
}

export function CopyButton({ text, label = "Copy", className }: { text: string; label?: string; className?: string }) {
  const [done, setDone] = useState(false);
  return (
    <button
      type="button"
      onClick={async () => {
        try { await navigator.clipboard.writeText(text); setDone(true); setTimeout(() => setDone(false), 1500); } catch { /* ignore */ }
      }}
      className={cn("inline-flex items-center gap-1.5 rounded-md border border-line-strong bg-surface-2 px-2.5 py-1 text-xs text-muted transition hover:text-fg", className)}
    >
      {done ? <Check className="size-3.5 text-good" /> : <Copy className="size-3.5" />} {done ? "Copied" : label}
    </button>
  );
}

export function ProviderNote({ provider, at }: { provider: string | null; at?: string }) {
  if (!provider) return null;
  return (
    <span className="text-[11px] text-subtle">
      Generated with {provider}{at ? ` · ${new Date(at).toLocaleString()}` : ""}
    </span>
  );
}
