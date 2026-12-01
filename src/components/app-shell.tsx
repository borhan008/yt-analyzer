"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import {
  CalendarDays, GitCompareArrows, ImageIcon, KeyRound, LayoutDashboard, Lightbulb, LogOut, Megaphone, Menu, Tv, X,
} from "lucide-react";
import { api, ApiError, type User } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Logo } from "@/components/logo";
import { Button, Spinner } from "@/components/ui";

const nav = [
  { section: "Analyze", items: [
    { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
    { href: "/channels", label: "Channels", icon: Tv },
    { href: "/compare", label: "Compare", icon: GitCompareArrows },
  ]},
  { section: "Create", items: [
    { href: "/ideas", label: "Video ideas", icon: Lightbulb },
    { href: "/weekly", label: "Weekly plan", icon: CalendarDays },
    { href: "/posts", label: "Daily posts", icon: Megaphone },
    { href: "/images", label: "Image studio", icon: ImageIcon },
  ]},
  { section: "Settings", items: [
    { href: "/keys", label: "API keys", icon: KeyRound },
  ]},
];

const UserContext = createContext<User | null>(null);
export const useUser = () => useContext(UserContext);

export function AppShell({ children }: { children: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const [user, setUser] = useState<User | null>(null);
  const [loadError, setLoadError] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    setLoadError("");
    api<User>("/auth/me").then(setUser).catch((err) => {
      if (err instanceof ApiError && err.status === 401) {
        // Session is gone or invalid. The API already deleted the cookie, so /login won't bounce back here.
        const next = window.location.pathname + window.location.search;
        router.replace(`/login?next=${encodeURIComponent(next)}`);
      } else {
        // Network or server problem: don't log the user out (that would loop with the middleware); offer a retry.
        setLoadError(err instanceof Error ? err.message : "Couldn't reach the server");
      }
    });
  }, [router, attempt]);

  useEffect(() => setOpen(false), [pathname]);

  async function logout() {
    await api("/auth/logout", { method: "POST" }).catch(() => {});
    router.replace("/login");
    router.refresh();
  }

  if (!user) {
    if (loadError) {
      return (
        <div className="grid min-h-screen place-items-center px-4">
          <div className="max-w-sm text-center">
            <p className="font-medium">Couldn&apos;t load your account</p>
            <p className="mt-1 text-sm text-muted">{loadError}</p>
            <Button className="mt-4" onClick={() => setAttempt((n) => n + 1)}>Try again</Button>
          </div>
        </div>
      );
    }
    return <div className="grid min-h-screen place-items-center"><Spinner className="size-6" /></div>;
  }

  const sidebar = (
    <div className="flex h-full flex-col">
      <div className="flex h-16 items-center justify-between px-5">
        <Logo href="/dashboard" />
        <button className="text-muted lg:hidden" onClick={() => setOpen(false)} aria-label="Close menu"><X className="size-5" /></button>
      </div>
      <nav className="flex-1 space-y-6 overflow-y-auto px-3 py-4">
        {nav.map((group) => (
          <div key={group.section}>
            <div className="px-3 pb-2 text-[11px] font-medium uppercase tracking-wider text-subtle">{group.section}</div>
            <ul className="space-y-0.5">
              {group.items.map(({ href, label, icon: Icon }) => {
                const active = pathname === href || pathname.startsWith(href + "/");
                return (
                  <li key={href}>
                    <Link href={href} className={cn(
                      "group flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition",
                      active ? "bg-white/[0.07] text-fg" : "text-muted hover:bg-white/[0.04] hover:text-fg",
                    )}>
                      <Icon className={cn("size-4", active ? "text-brand" : "text-subtle group-hover:text-muted")} />
                      <span className="flex-1">{label}</span>
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>
      <div className="border-t border-line p-3">
        <div className="flex items-center gap-3 rounded-lg px-2 py-2">
          <div className="grid size-8 place-items-center rounded-full bg-brand-gradient text-sm font-semibold text-white">
            {user.name.charAt(0).toUpperCase()}
          </div>
          <div className="min-w-0 flex-1">
            <div className="truncate text-sm font-medium">{user.name}</div>
            <div className="truncate text-xs text-subtle">{user.email}</div>
          </div>
          <button onClick={logout} className="rounded-md p-1.5 text-subtle hover:bg-white/5 hover:text-fg" aria-label="Log out" title="Log out">
            <LogOut className="size-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <UserContext.Provider value={user}>
      <div className="min-h-screen lg:pl-64">
        <aside className="fixed inset-y-0 left-0 z-40 hidden w-64 border-r border-line bg-surface/60 backdrop-blur-xl lg:block">{sidebar}</aside>
        {open && (
          <div className="fixed inset-0 z-50 lg:hidden">
            <div className="absolute inset-0 bg-black/60" onClick={() => setOpen(false)} />
            <aside className="absolute inset-y-0 left-0 w-72 border-r border-line bg-surface">{sidebar}</aside>
          </div>
        )}
        <header className="sticky top-0 z-30 flex h-14 items-center gap-3 border-b border-line bg-bg/80 px-4 backdrop-blur-xl lg:hidden">
          <button onClick={() => setOpen(true)} className="text-muted" aria-label="Open menu"><Menu className="size-5" /></button>
          <Logo href="/dashboard" />
        </header>
        <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-10">{children}</main>
      </div>
    </UserContext.Provider>
  );
}
