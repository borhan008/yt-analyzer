"use client";

import { useState } from "react";
import type { GeneratedImage } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Spinner } from "@/components/ui";

export function GeneratedImg({ img, className }: { img: GeneratedImage; className?: string }) {
  const [loaded, setLoaded] = useState(false);
  return (
    <div className={cn("relative overflow-hidden rounded-xl bg-surface-2", className)} style={{ aspectRatio: `${img.width} / ${img.height}` }}>
      {!loaded && <div className="absolute inset-0 grid place-items-center"><Spinner /></div>}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={img.src} alt={img.prompt} onLoad={() => setLoaded(true)} referrerPolicy="no-referrer"
        className={cn("size-full object-cover transition-opacity", loaded ? "opacity-100" : "opacity-0")} />
    </div>
  );
}
