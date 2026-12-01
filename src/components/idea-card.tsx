"use client";

import { Bookmark, BookmarkCheck, Image as ImageIcon, X } from "lucide-react";
import type { Idea } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Badge, Button, Card } from "@/components/ui";
import { KindBadge, ScoreMeter } from "@/components/ai-bits";

export function IdeaCard({ idea, onStatus, selected, onSelect }: {
  idea: Idea;
  onStatus?: (status: Idea["status"]) => void;
  selected?: boolean;
  onSelect?: () => void;
}) {
  return (
    <Card className={cn("flex flex-col transition", onSelect && "cursor-pointer hover:border-line-strong",
      selected && "border-brand/60 bg-brand/[0.05] ring-1 ring-brand/40")}>
      <div onClick={onSelect} className="flex flex-1 flex-col">
        <div className="mb-3 flex items-center justify-between gap-2">
          <div className="flex items-center gap-1.5">
            <KindBadge kind={idea.kind} />
            {idea.format === "short" && <Badge>Short</Badge>}
          </div>
          {onSelect ? (
            <span className={cn("grid size-5 place-items-center rounded-md border text-[11px]",
              selected ? "border-brand bg-brand text-white" : "border-line-strong")}>{selected ? "✓" : ""}</span>
          ) : <ScoreMeter score={idea.boom_score} />}
        </div>
        <h3 className="font-semibold leading-snug">{idea.title}</h3>
        {idea.hook && <p className="mt-2 text-sm italic text-muted">&ldquo;{idea.hook}&rdquo;</p>}
        {idea.reason && <p className="mt-3 text-sm text-muted"><span className="text-subtle">Why: </span>{idea.reason}</p>}
        {idea.source_video && <p className="mt-2 truncate text-xs text-subtle" title={idea.source_video}>Inspired by: {idea.source_video}</p>}
        {idea.thumbnail_concept && (
          <p className="mt-2 flex gap-1.5 text-xs text-subtle"><ImageIcon className="mt-px size-3.5 shrink-0" />{idea.thumbnail_concept}</p>
        )}
        {onSelect && <div className="mt-3"><ScoreMeter score={idea.boom_score} /></div>}
      </div>
      {onStatus && (
        <div className="mt-4 flex items-center gap-1 border-t border-line pt-3">
          <Button size="sm" variant="ghost" onClick={() => onStatus(idea.status === "saved" ? "new" : "saved")}>
            {idea.status === "saved" ? <BookmarkCheck className="size-3.5 text-brand" /> : <Bookmark className="size-3.5" />}
            {idea.status === "saved" ? "Saved" : "Save"}
          </Button>
          <Button size="sm" variant="ghost" onClick={() => onStatus("dismissed")}><X className="size-3.5" /> Dismiss</Button>
          {idea.status === "used" && <span className="ml-auto text-xs text-subtle">In a weekly plan</span>}
        </div>
      )}
    </Card>
  );
}
