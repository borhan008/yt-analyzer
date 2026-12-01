"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { Download, ImageIcon, Info, Sparkles, Trash2 } from "lucide-react";
import { api, type GeneratedImage } from "@/lib/api";
import { cn, timeAgo } from "@/lib/utils";
import { Badge, Button, Card, EmptyState, PageHeader, Spinner } from "@/components/ui";
import { AiError } from "@/components/ai-bits";
import { GeneratedImg } from "@/components/generated-img";

const sizes = [
  { id: "16:9", label: "16:9", sub: "Thumbnail", cls: "aspect-video" },
  { id: "1:1", label: "1:1", sub: "Post", cls: "aspect-square" },
  { id: "9:16", label: "9:16", sub: "Short", cls: "aspect-[9/16]" },
];

export default function ImagesPage() {
  const [images, setImages] = useState<GeneratedImage[] | null>(null);
  const [prompt, setPrompt] = useState("");
  const [size, setSize] = useState("16:9");
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api<GeneratedImage[]>("/images").then(setImages);
    const p = new URLSearchParams(window.location.search).get("prompt");
    if (p) setPrompt(p);
  }, []);

  async function generate(e: FormEvent) {
    e.preventDefault();
    setRunning(true);
    setError("");
    try {
      const img = await api<GeneratedImage>("/images", { method: "POST", json: { prompt, size } });
      setImages((prev) => [img, ...(prev ?? [])]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Image generation failed");
    } finally {
      setRunning(false);
    }
  }

  async function remove(img: GeneratedImage) {
    if (!confirm("Delete this image?")) return;
    await api(`/images/${img.id}`, { method: "DELETE" });
    setImages((prev) => (prev ?? []).filter((i) => i.id !== img.id));
  }

  const latest = images?.[0];

  return (
    <div>
      <PageHeader title="Image studio" sub="Thumbnails and post images from free image models, with automatic fallback." />

      <div className="grid gap-4 lg:grid-cols-5">
        <Card className="lg:col-span-2">
          <form onSubmit={generate} className="space-y-4">
            <div>
              <label htmlFor="prompt" className="mb-1.5 block text-xs font-medium text-muted">Describe the image</label>
              <textarea id="prompt" rows={5} required minLength={3} maxLength={900} value={prompt} onChange={(e) => setPrompt(e.target.value)}
                placeholder="A glowing rocket launching over a neon city at night, cinematic, high contrast, thumbnail style"
                className="w-full rounded-lg border border-line-strong bg-bg px-3 py-2 text-sm outline-none placeholder:text-subtle focus:border-brand/60 focus:ring-2 focus:ring-brand/20" />
            </div>
            <div>
              <span className="mb-1.5 block text-xs font-medium text-muted">Size</span>
              <div className="grid grid-cols-3 gap-2">
                {sizes.map((s) => (
                  <button type="button" key={s.id} onClick={() => setSize(s.id)} className={cn(
                    "rounded-lg border px-3 py-2 text-left transition",
                    size === s.id ? "border-brand bg-brand/10 ring-1 ring-brand/40" : "border-line-strong hover:border-white/30",
                  )}>
                    <div className="text-sm font-medium">{s.label}</div><div className="text-[11px] text-subtle">{s.sub}</div>
                  </button>
                ))}
              </div>
            </div>
            {error && <AiError message={error} />}
            <Button type="submit" loading={running} className="w-full">{!running && <Sparkles className="size-4" />} Generate image</Button>
          </form>
          <div className="mt-5 flex gap-2 rounded-lg border border-line bg-bg/50 p-3 text-xs text-muted">
            <Info className="mt-px size-3.5 shrink-0" />
            <span>
              With an image key (Cloudflare, Hugging Face or a free Pollinations token) images are clean. Without one, the free
              Pollinations service is used, which adds a small &ldquo;pollinations.ai&rdquo; logo. <Link href="/keys" className="text-fg underline-offset-2 hover:underline">Add an image key</Link>.
            </span>
          </div>
        </Card>

        <Card className="lg:col-span-3">
          {running ? (
            <div className="grid aspect-video place-items-center rounded-xl border border-dashed border-line-strong">
              <div className="text-center"><Spinner className="mx-auto size-6" /><p className="mt-3 text-sm text-muted">Painting… this takes 5–30 seconds</p></div>
            </div>
          ) : latest ? (
            <div>
              <GeneratedImg img={latest} />
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <Badge>{latest.provider}</Badge>
                {latest.has_logo && <Badge tone="warn">has pollinations.ai logo</Badge>}
                <a href={latest.src} download={`yt-analyzer-${latest.id}.jpg`} target="_blank" rel="noreferrer" className="ml-auto">
                  <Button size="sm" variant="secondary"><Download className="size-3.5" /> Download</Button>
                </a>
              </div>
            </div>
          ) : (
            <div className="grid aspect-video place-items-center rounded-xl border border-dashed border-line-strong text-center">
              <div><ImageIcon className="mx-auto size-8 text-subtle" /><p className="mt-2 text-sm text-muted">Your image will appear here</p></div>
            </div>
          )}
        </Card>
      </div>

      <h2 className="mb-3 mt-8 text-sm font-semibold">History</h2>
      {images === null ? (
        <div className="grid place-items-center py-10"><Spinner /></div>
      ) : images.length <= 1 ? (
        images.length === 0 ? <EmptyState icon={<ImageIcon className="size-5" />} title="No images yet" sub="Generated images, including the ones made for daily posts, show up here." /> : <p className="text-sm text-subtle">Older images will show up here.</p>
      ) : (
        <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-4">
          {images.slice(1).map((img) => (
            <div key={img.id} className="group">
              <GeneratedImg img={img} />
              <div className="mt-1.5 flex items-start gap-2">
                <p className="line-clamp-2 flex-1 text-xs text-muted" title={img.prompt}>{img.prompt}</p>
                <button onClick={() => remove(img)} className="text-subtle opacity-0 transition group-hover:opacity-100 hover:text-fg" aria-label="Delete image"><Trash2 className="size-3.5" /></button>
              </div>
              <p className="text-[11px] text-subtle">{timeAgo(img.created_at)}{img.has_logo ? " · logo" : ""}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
