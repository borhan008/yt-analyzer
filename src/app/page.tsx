import Link from "next/link";
import { cookies } from "next/headers";
import {
  ArrowRight, BarChart3, CalendarDays, Flame, ImageIcon, KeyRound, Lightbulb, Lock, Megaphone, RefreshCw, Users,
} from "lucide-react";
import { Logo } from "@/components/logo";

const features = [
  { icon: BarChart3, title: "Channel analytics", text: "Views, upload rhythm, best posting day, shorts vs long-form and engagement for every tracked channel." },
  { icon: Flame, title: "Boom detection", text: "Spots outlier videos that beat a channel's normal views by 2x or more, so you can see what actually works in your niche." },
  { icon: Users, title: "Compare with competitors", text: "Put your channel next to the ones you follow and see the topic and format gaps." },
  { icon: Lightbulb, title: "AI video ideas", text: "Titles, hooks and thumbnail concepts based on real outliers, each with a boom score and the reason behind it." },
  { icon: CalendarDays, title: "Weekly plan", text: "A ready 7-video plan for the week. Swap any idea you don't like." },
  { icon: Megaphone, title: "Daily post + image", text: "A fresh community post and a matching image every day, made by free image models." },
];

const steps = [
  { n: "01", title: "Add your keys", text: "Paste free keys (YouTube, Gemini, Groq, OpenRouter). They're encrypted right away." },
  { n: "02", title: "Add channels", text: "Your channel plus the competitors you want to learn from." },
  { n: "03", title: "Grow", text: "Read the analysis, take the ideas, follow the weekly plan." },
];

export default async function Landing() {
  // Logged-in visitors see "Dashboard" instead of "Log in / Get started". (Same cookie the middleware checks.)
  const loggedIn = Boolean((await cookies()).get("yta_session")?.value);
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-30 border-b border-line bg-bg/70 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Logo />
          <nav className="flex items-center gap-2">
            {loggedIn ? (
              <Link href="/dashboard" className="inline-flex items-center gap-1.5 rounded-lg bg-brand-gradient px-4 py-2 text-sm font-medium text-white shadow-lg shadow-brand/25 hover:brightness-110">
                Dashboard <ArrowRight className="size-3.5" />
              </Link>
            ) : (
              <>
                <Link href="/login" className="rounded-lg px-3 py-2 text-sm text-muted hover:text-fg">Log in</Link>
                <Link href="/register" className="rounded-lg bg-brand-gradient px-4 py-2 text-sm font-medium text-white shadow-lg shadow-brand/25 hover:brightness-110">
                  Get started
                </Link>
              </>
            )}
          </nav>
        </div>
      </header>

      <section className="grid-glow relative overflow-hidden">
        <div className="mx-auto max-w-6xl px-4 pb-20 pt-20 text-center sm:px-6 sm:pt-28">
          <div className="mx-auto mb-6 inline-flex items-center gap-2 rounded-full border border-line-strong bg-surface/80 px-3 py-1 text-xs text-muted">
            <span className="size-1.5 rounded-full bg-good" /> Free to run on your own API keys
          </div>
          <h1 className="mx-auto max-w-3xl text-4xl font-semibold tracking-tight sm:text-6xl">
            Know what will <span className="text-gradient">boom</span> before you film it.
          </h1>
          <p className="mx-auto mt-5 max-w-2xl text-base text-muted sm:text-lg">
            yt-analyzer studies your channel and your competitors, finds the videos that broke out, and turns them into
            video ideas, a weekly plan and a daily post.
          </p>
          <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
            {loggedIn ? (
              <Link href="/dashboard" className="inline-flex h-12 items-center gap-2 rounded-xl bg-brand-gradient px-6 font-medium text-white shadow-xl shadow-brand/30 hover:brightness-110">
                Go to dashboard <ArrowRight className="size-4" />
              </Link>
            ) : (
              <>
                <Link href="/register" className="inline-flex h-12 items-center gap-2 rounded-xl bg-brand-gradient px-6 font-medium text-white shadow-xl shadow-brand/30 hover:brightness-110">
                  Start analyzing <ArrowRight className="size-4" />
                </Link>
                <Link href="/login" className="inline-flex h-12 items-center rounded-xl border border-line-strong bg-surface px-6 font-medium hover:bg-surface-2">
                  I have an account
                </Link>
              </>
            )}
          </div>

          {/* Product preview */}
          <div className="mx-auto mt-16 max-w-4xl rounded-2xl border border-line-strong bg-surface/80 p-2 shadow-2xl shadow-black/50 backdrop-blur">
            <div className="rounded-xl border border-line bg-bg p-5 text-left">
              <div className="mb-4 flex items-center gap-2">
                <span className="size-2.5 rounded-full bg-bad/70" /><span className="size-2.5 rounded-full bg-warn/70" /><span className="size-2.5 rounded-full bg-good/70" />
                <span className="ml-3 text-xs text-subtle">dashboard</span>
              </div>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                {[["Subscribers", "128K"], ["Median views", "24.3K"], ["Uploads / week", "2.5"], ["Outliers", "7"]].map(([l, v]) => (
                  <div key={l} className="rounded-lg border border-line bg-surface p-3">
                    <div className="text-[11px] text-subtle">{l}</div>
                    <div className="mt-1 text-lg font-semibold">{v}</div>
                  </div>
                ))}
              </div>
              <div className="mt-3 flex h-28 items-end gap-1.5 rounded-lg border border-line bg-surface p-3">
                {[30, 45, 28, 60, 38, 52, 95, 40, 48, 35, 70, 44, 58, 100, 42, 50].map((h, i) => (
                  <div key={i} className={`flex-1 rounded-t ${h > 80 ? "bg-brand-gradient" : "bg-white/10"}`} style={{ height: `${h}%` }} />
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-20 sm:px-6">
        <div className="mb-12 max-w-2xl">
          <h2 className="text-3xl font-semibold tracking-tight">Everything a growing channel needs</h2>
          <p className="mt-3 text-muted">From raw numbers to the next video you should make.</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {features.map(({ icon: Icon, title, text }) => (
            <div key={title} className="group rounded-2xl border border-line bg-surface p-6 transition hover:border-line-strong hover:bg-surface-2">
              <div className="mb-4 grid size-10 place-items-center rounded-lg bg-brand/10 text-brand transition group-hover:scale-110"><Icon className="size-5" /></div>
              <h3 className="font-semibold">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted">{text}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="border-y border-line bg-surface/40">
        <div className="mx-auto grid max-w-6xl gap-10 px-4 py-20 sm:px-6 lg:grid-cols-2">
          <div>
            <h2 className="text-3xl font-semibold tracking-tight">Your keys. Locked. Always working.</h2>
            <p className="mt-3 text-muted">Bring free API keys from several providers. yt-analyzer encrypts each one and switches to the next key automatically when one hits its limit.</p>
            <ul className="mt-8 space-y-4">
              {[
                [Lock, "Encrypted per user", "Each key is encrypted with a key unique to your account. Nobody can read it from the site or the database, and it's never shown again."],
                [RefreshCw, "Automatic fallback", "Rate-limited, out of quota or invalid? The next key takes over without you noticing."],
                [KeyRound, "Your own limits", "Set a daily limit and a priority for each key, and see its usage live."],
                [ImageIcon, "Free image models", "Thumbnails and post images from free models: clean with a free key, and still working without one."],
              ].map(([Icon, t, d]) => {
                const I = Icon as typeof Lock;
                return (
                  <li key={t as string} className="flex gap-3">
                    <I className="mt-0.5 size-5 shrink-0 text-brand" />
                    <div><div className="font-medium">{t as string}</div><div className="text-sm text-muted">{d as string}</div></div>
                  </li>
                );
              })}
            </ul>
          </div>
          <div className="grid content-center gap-3">
            {steps.map((s) => (
              <div key={s.n} className="flex items-start gap-4 rounded-2xl border border-line bg-surface p-5">
                <span className="font-mono text-sm text-gradient">{s.n}</span>
                <div><div className="font-semibold">{s.title}</div><div className="text-sm text-muted">{s.text}</div></div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-6xl px-4 py-20 text-center sm:px-6">
        <h2 className="text-3xl font-semibold tracking-tight">Ready to find your next hit?</h2>
        <Link href={loggedIn ? "/dashboard" : "/register"} className="mt-6 inline-flex h-12 items-center gap-2 rounded-xl bg-brand-gradient px-6 font-medium text-white shadow-xl shadow-brand/30 hover:brightness-110">
          {loggedIn ? "Open your dashboard" : "Create free account"} <ArrowRight className="size-4" />
        </Link>
      </section>

      <footer className="border-t border-line">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-3 px-4 py-8 text-sm text-subtle sm:flex-row sm:px-6">
          <Logo />
          <span>Built for the AI Engineering course · {new Date().getFullYear()}</span>
        </div>
      </footer>
    </div>
  );
}
