import type { LucideIcon } from "lucide-react";

export function ComingSoon({ title, text, icon: Icon }: { title: string; text: string; icon: LucideIcon }) {
  return (
    <div>
      <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
      <div className="mt-6 flex flex-col items-center rounded-2xl border border-dashed border-line-strong bg-surface/50 px-6 py-20 text-center">
        <div className="mb-4 grid size-14 place-items-center rounded-2xl bg-brand/10 text-brand"><Icon className="size-6" /></div>
        <span className="mb-3 rounded-full border border-line-strong px-2.5 py-0.5 text-xs text-muted">Coming in Day 2</span>
        <p className="max-w-md text-sm text-muted">{text}</p>
      </div>
    </div>
  );
}
