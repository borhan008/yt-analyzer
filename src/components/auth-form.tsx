"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import { Logo } from "@/components/logo";
import { Alert, Button, Input, Label } from "@/components/ui";

/** Where to go after logging in: the page the user was sent away from, if it's a path on this site. */
function safeNext(): string {
  const next = new URLSearchParams(window.location.search).get("next") ?? "";
  // Only same-site paths: "/weekly" is fine; "//evil.com" or "https://…" would be an open redirect.
  return /^\/(?![/\\])/.test(next) ? next : "/dashboard";
}

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const router = useRouter();
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const isRegister = mode === "register";

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await api(`/auth/${mode}`, {
        method: "POST",
        json: isRegister ? form : { email: form.email, password: form.password },
      });
      router.replace(safeNext());
      router.refresh(); // re-run the middleware/landing with the new session cookie
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
      setLoading(false);
    }
  }

  return (
    <div className="grid-glow flex min-h-screen items-center justify-center px-4 py-12">
      <div className="w-full max-w-sm">
        <div className="mb-8 flex justify-center"><Logo /></div>
        <div className="rounded-2xl border border-line-strong bg-surface/90 p-6 shadow-2xl shadow-black/40 backdrop-blur">
          <h1 className="text-xl font-semibold">{isRegister ? "Create your account" : "Welcome back"}</h1>
          <p className="mt-1 text-sm text-muted">
            {isRegister ? "Start analyzing channels in a minute." : "Log in to your growth studio."}
          </p>
          <form onSubmit={submit} className="mt-6 space-y-4">
            {isRegister && (
              <div>
                <Label htmlFor="name">Name</Label>
                <Input id="name" required autoComplete="name" value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })} placeholder="Your name" />
              </div>
            )}
            <div>
              <Label htmlFor="email">Email</Label>
              <Input id="email" type="email" required autoComplete="email" value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="you@example.com" />
            </div>
            <div>
              <Label htmlFor="password">Password</Label>
              <Input id="password" type="password" required minLength={isRegister ? 8 : undefined}
                autoComplete={isRegister ? "new-password" : "current-password"} value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                placeholder={isRegister ? "At least 8 characters" : "••••••••"} />
            </div>
            {error && <Alert>{error}</Alert>}
            <Button type="submit" loading={loading} className="w-full">
              {isRegister ? "Create account" : "Log in"}
            </Button>
          </form>
        </div>
        <p className="mt-6 text-center text-sm text-muted">
          {isRegister ? "Already have an account? " : "New here? "}
          <Link href={isRegister ? "/login" : "/register"} className="font-medium text-fg hover:text-brand">
            {isRegister ? "Log in" : "Create an account"}
          </Link>
        </p>
      </div>
    </div>
  );
}
