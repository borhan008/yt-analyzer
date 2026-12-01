"use client";

import { useEffect, useState } from "react";
import { CalendarClock, Megaphone, RefreshCw, Sparkles } from "lucide-react";
import { api, type DailyPost } from "@/lib/api";
import { Badge, Button, Card, EmptyState, PageHeader, Spinner } from "@/components/ui";
import { AiError, CopyButton, ProviderNote } from "@/components/ai-bits";
import { GeneratedImg } from "@/components/generated-img";

function today() {
  return new Date().toISOString().slice(0, 10);
}

function fullText(p: DailyPost) {
  return p.hashtags.length ? `${p.text}\n\n${p.hashtags.map((h) => `#${h}`).join(" ")}` : p.text;
}

function PostCard({ post, big }: { post: DailyPost; big?: boolean }) {
  return (
    <Card className={big ? "" : "p-4"}>
      <div className={big ? "grid gap-5 md:grid-cols-2" : ""}>
        {post.image && <GeneratedImg img={post.image} className={big ? "" : "mb-3"} />}
        <div className="flex flex-col">
          <div className="mb-2 flex items-center gap-2 text-xs text-subtle">
            <CalendarClock className="size-3.5" />
            {new Date(post.date + "T00:00:00").toLocaleDateString("en", { weekday: "long", month: "short", day: "numeric" })}
            {post.image?.has_logo && <Badge tone="warn">image has logo</Badge>}
          </div>
          <p className={big ? "whitespace-pre-line text-lg leading-relaxed" : "line-clamp-4 whitespace-pre-line text-sm"}>{post.text}</p>
          {post.hashtags.length > 0 && (
            <p className="mt-2 text-sm text-brand">{post.hashtags.map((h) => `#${h}`).join(" ")}</p>
          )}
          <div className="mt-auto flex flex-wrap items-center gap-2 pt-4">
            <CopyButton text={fullText(post)} label="Copy post" />
            {post.image && (
              <a href={post.image.src} download={`post-${post.date}.jpg`} target="_blank" rel="noreferrer"
                className="rounded-md border border-line-strong bg-surface-2 px-2.5 py-1 text-xs text-muted hover:text-fg">Open image</a>
            )}
            {big && <span className="ml-auto"><ProviderNote provider={post.provider} /></span>}
          </div>
        </div>
      </div>
    </Card>
  );
}

export default function PostsPage() {
  const [posts, setPosts] = useState<DailyPost[] | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => { api<DailyPost[]>("/posts").then(setPosts); }, []);

  async function generate(replace: boolean) {
    setRunning(true);
    setError("");
    try {
      const p = await api<DailyPost>(`/posts/today${replace ? "?replace=true" : ""}`, { method: "POST" });
      setPosts((prev) => [p, ...(prev ?? []).filter((x) => x.id !== p.id && x.date !== p.date)]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not create today's post");
    } finally {
      setRunning(false);
    }
  }

  if (posts === null) return <div className="grid place-items-center py-20"><Spinner /></div>;
  const todays = posts.find((p) => p.date === today());
  const history = posts.filter((p) => p !== todays);

  return (
    <div>
      <PageHeader
        title="Daily posts"
        sub="A fresh community post with an image, every day. Created automatically each morning, or on demand."
        action={todays
          ? <Button variant="secondary" onClick={() => generate(true)} loading={running}>{!running && <RefreshCw className="size-4" />} Regenerate today</Button>
          : <Button onClick={() => generate(false)} loading={running}>{!running && <Sparkles className="size-4" />} Create today&apos;s post</Button>}
      />
      {error && <div className="mb-4"><AiError message={error} /></div>}

      {running && !todays ? (
        <Card className="grid place-items-center py-16 text-center">
          <Spinner className="size-6" /><p className="mt-3 text-sm text-muted">Writing the post and painting the image…</p>
        </Card>
      ) : todays ? (
        <PostCard post={todays} big />
      ) : (
        <EmptyState icon={<Megaphone className="size-5" />} title="No post for today yet"
          sub="One is created automatically every morning (06:00 UTC) when the app is deployed. You can also create it now."
          action={<Button onClick={() => generate(false)} loading={running}><Sparkles className="size-4" /> Create today&apos;s post</Button>} />
      )}

      {history.length > 0 && (
        <>
          <h2 className="mb-3 mt-8 text-sm font-semibold">Previous days</h2>
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {history.map((p) => <PostCard key={p.id} post={p} />)}
          </div>
        </>
      )}
    </div>
  );
}
