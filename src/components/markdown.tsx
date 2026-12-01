import { Fragment, type ReactNode } from "react";

// Minimal, safe Markdown renderer for AI scripts: headings, lists, bold/italic and [B-ROLL: ...] notes.
// Renders React elements only (no dangerouslySetInnerHTML), so model output can't inject HTML.

function inline(text: string): ReactNode[] {
  const parts = text.split(/(\*\*[^*]+\*\*|\*[^*]+\*|\[(?:B-ROLL|BROLL|VISUAL|SFX|CUT)[^\]]*\])/gi);
  return parts.map((p, i) => {
    if (/^\*\*[^*]+\*\*$/.test(p)) return <strong key={i} className="font-semibold text-fg">{p.slice(2, -2)}</strong>;
    if (/^\*[^*]+\*$/.test(p)) return <em key={i}>{p.slice(1, -1)}</em>;
    if (/^\[(B-ROLL|BROLL|VISUAL|SFX|CUT)/i.test(p)) {
      return (
        <span key={i} className="mx-0.5 inline-block rounded-md border border-brand-2/25 bg-brand-2/10 px-1.5 py-0.5 font-mono text-[11px] text-brand-2">
          {p.slice(1, -1)}
        </span>
      );
    }
    return <Fragment key={i}>{p}</Fragment>;
  });
}

export function Markdown({ text }: { text: string }) {
  const lines = text.replace(/\r/g, "").split("\n");
  const out: ReactNode[] = [];
  let list: string[] = [];
  const flush = () => {
    if (list.length) {
      out.push(
        <ul key={`ul${out.length}`} className="my-2 list-disc space-y-1 pl-5 text-muted">
          {list.map((l, i) => <li key={i}>{inline(l)}</li>)}
        </ul>,
      );
      list = [];
    }
  };
  lines.forEach((raw, idx) => {
    const line = raw.trimEnd();
    const li = line.match(/^\s*(?:[-*•]|\d+\.)\s+(.*)/);
    if (li) { list.push(li[1]); return; }
    flush();
    if (!line.trim()) return;
    const h = line.match(/^(#{1,4})\s+(.*)/);
    if (h) {
      out.push(
        <h3 key={idx} className={h[1].length <= 2
          ? "mb-2 mt-6 border-b border-line pb-1.5 text-sm font-semibold uppercase tracking-wider text-brand first:mt-0"
          : "mb-1 mt-4 font-semibold"}>
          {inline(h[2])}
        </h3>,
      );
      return;
    }
    out.push(<p key={idx} className="my-2 leading-relaxed text-fg/90">{inline(line)}</p>);
  });
  flush();
  return <div className="text-[15px]">{out}</div>;
}
