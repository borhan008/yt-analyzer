import Link from "next/link";
import { cn } from "@/lib/utils";

export function Logo({ className, href = "/" }: { className?: string; href?: string }) {
  return (
    <Link href={href} className={cn("flex items-center gap-2.5 font-semibold tracking-tight", className)}>
      <span className="grid size-8 place-items-center rounded-lg bg-brand-gradient shadow-lg shadow-brand/30">
        <svg viewBox="0 0 24 24" className="size-4 fill-white" aria-hidden>
          <path d="M8 5.5v13l10.5-6.5L8 5.5z" />
        </svg>
      </span>
      <span>
        yt<span className="text-gradient">-analyzer</span>
      </span>
    </Link>
  );
}
