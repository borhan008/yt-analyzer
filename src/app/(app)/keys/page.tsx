"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Check, Cpu, ExternalLink, FlaskConical, KeyRound, Lock, Pencil, Plus, ShieldCheck, Trash2, X } from "lucide-react";
import { api, type ApiKey, type ModelTest, type Provider } from "@/lib/api";
import { cn, timeAgo } from "@/lib/utils";
import { KeyEditor } from "@/components/key-editor";
import { Alert, Badge, Button, Card, CardTitle, EmptyState, Input, Label, PageHeader, Select, Spinner } from "@/components/ui";

const statusTone = { active: "good", rate_limited: "warn", invalid: "bad", error: "warn", untested: "neutral" } as const;
const statusLabel = { active: "Active", rate_limited: "Rate limited", invalid: "Invalid", error: "Error", untested: "Untested" };

export default function KeysPage() {
  const [keys, setKeys] = useState<ApiKey[] | null>(null);
  const [providers, setProviders] = useState<Provider[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ provider: "youtube", key: "", label: "", priority: "100", daily_limit: "" });
  const [parts, setParts] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState<number | null>(null);
  const [flash, setFlash] = useState<{ tone: "good" | "bad"; text: string } | null>(null);
  const [editing, setEditing] = useState<number | null>(null);
  const [modelTests, setModelTests] = useState<Record<number, ModelTest[]>>({});

  const load = useCallback(() => api<ApiKey[]>("/keys").then(setKeys), []);

  useEffect(() => {
    load();
    api<Provider[]>("/keys/providers").then(setProviders);
  }, [load]);

  async function addKey(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError("");
    // Providers like Cloudflare take two fields (Account ID + token); the backend stores them as "a:b".
    const key = selected?.fields ? selected.fields.map((f) => (parts[f.name] ?? "").trim()).join(":") : form.key;
    try {
      await api("/keys", {
        method: "POST",
        json: {
          provider: form.provider, key, label: form.label,
          priority: Number(form.priority) || 100,
          daily_limit: form.daily_limit ? Number(form.daily_limit) : null,
        },
      });
      setForm({ ...form, key: "", label: "", daily_limit: "" });
      setParts({});
      setShowForm(false);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save key");
    } finally {
      setSaving(false);
    }
  }

  async function testKey(id: number) {
    setBusy(id);
    setFlash(null);
    try {
      const r = await api<{ ok: boolean; error?: string; models?: ModelTest[] }>(`/keys/${id}/test`, { method: "POST" });
      if (r.models) setModelTests((t) => ({ ...t, [id]: r.models! }));
      const okCount = r.models?.filter((m) => m.ok).length ?? 0;
      const text = r.models && r.models.length > 1
        ? `${okCount} of ${r.models.length} models work.`
        : r.ok ? "Key works." : r.error ?? "Key failed";
      setFlash({ tone: r.ok ? "good" : "bad", text });
      await load();
    } finally {
      setBusy(null);
    }
  }

  async function toggle(k: ApiKey) {
    await api(`/keys/${k.id}`, { method: "PATCH", json: { enabled: !k.enabled } });
    await load();
  }

  async function remove(k: ApiKey) {
    if (!confirm(`Delete the ${k.provider_label} key ${k.hint}? This can't be undone.`)) return;
    await api(`/keys/${k.id}`, { method: "DELETE" });
    await load();
  }

  const selected = providers.find((p) => p.id === form.provider);
  const groups = [
    { title: "YouTube data (optional)", sub: "Without a key, channels load from YouTube's public feed (latest 15 videos). A key gives 50 videos, comments and video lengths.", items: keys?.filter((k) => k.category === "youtube") ?? [] },
    { title: "AI text models", sub: "Used for analysis, ideas, scripts and posts. Tried top to bottom.", items: keys?.filter((k) => k.category === "text") ?? [] },
    { title: "Image models (optional)", sub: "Used for thumbnails and post images. Without a key, free Pollinations is used (adds a small logo).", items: keys?.filter((k) => k.category === "image") ?? [] },
  ];

  return (
    <div>
      <PageHeader
        title="API keys"
        sub="Add as many keys as you like. When one hits a limit, the next one is used automatically."
        action={<Button onClick={() => setShowForm((s) => !s)}><Plus className="size-4" /> Add key</Button>}
      />

      <div className="mb-6 flex items-start gap-3 rounded-2xl border border-good/20 bg-good/5 p-4">
        <ShieldCheck className="mt-0.5 size-5 shrink-0 text-good" />
        <div className="text-sm">
          <div className="font-medium text-fg">Your keys are encrypted</div>
          <p className="mt-0.5 text-muted">
            Each key is encrypted with a key unique to your account before it is saved. The full key is never shown again,
            not to you, not to other users, and not in the database. Only the masked hint (like <code className="font-mono">AIza••••9Q2x</code>) is visible.
          </p>
        </div>
      </div>

      {showForm && (
        <Card className="mb-6">
          <CardTitle sub="Paste a key. It is encrypted on the server before it is stored.">New API key</CardTitle>
          <form onSubmit={addKey} className="grid gap-4 md:grid-cols-2">
            <div>
              <Label htmlFor="provider">Provider</Label>
              <Select id="provider" value={form.provider} onChange={(e) => setForm({ ...form, provider: e.target.value })}>
                {providers.map((p) => <option key={p.id} value={p.id}>{p.label}</option>)}
              </Select>
              {selected && (
                <p className="mt-1.5 text-xs text-subtle">
                  {selected.hint}{" "}
                  <a href={selected.docs} target="_blank" rel="noreferrer" className="inline-flex items-center gap-0.5 text-muted underline-offset-2 hover:text-fg hover:underline">
                    Get a key <ExternalLink className="size-3" />
                  </a>
                </p>
              )}
            </div>
            <div>
              <Label htmlFor="label">Label (optional)</Label>
              <Input id="label" value={form.label} onChange={(e) => setForm({ ...form, label: e.target.value })} placeholder="e.g. Personal project" />
            </div>
            {selected?.fields ? selected.fields.map((f) => (
              <div key={f.name}>
                <Label htmlFor={`field-${f.name}`}>{f.label}</Label>
                <div className="relative">
                  {f.secret && <Lock className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-subtle" />}
                  <Input id={`field-${f.name}`} type={f.secret ? "password" : "text"} required autoComplete="off" spellCheck={false}
                    value={parts[f.name] ?? ""} onChange={(e) => setParts({ ...parts, [f.name]: e.target.value })}
                    placeholder={f.placeholder} className={cn("font-mono", f.secret && "pl-9")} />
                </div>
                <p className="mt-1.5 text-xs text-subtle">{f.help}</p>
              </div>
            )) : (
              <div className="md:col-span-2">
                <Label htmlFor="key">API key</Label>
                <div className="relative">
                  <Lock className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-subtle" />
                  <Input id="key" type="password" required autoComplete="off" value={form.key}
                    onChange={(e) => setForm({ ...form, key: e.target.value })} placeholder="Paste your key" className="pl-9 font-mono" />
                </div>
              </div>
            )}
            <div>
              <Label htmlFor="priority">Priority (lower is tried first)</Label>
              <Input id="priority" type="number" min={0} value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })} />
            </div>
            <div>
              <Label htmlFor="limit">Daily request limit (optional)</Label>
              <Input id="limit" type="number" min={1} value={form.daily_limit} onChange={(e) => setForm({ ...form, daily_limit: e.target.value })} placeholder="No limit" />
            </div>
            {error && <div className="md:col-span-2"><Alert>{error}</Alert></div>}
            <div className="flex gap-2 md:col-span-2">
              <Button type="submit" loading={saving}>Save encrypted key</Button>
              <Button type="button" variant="ghost" onClick={() => setShowForm(false)}>Cancel</Button>
            </div>
          </form>
        </Card>
      )}

      {flash && <div className="mb-4"><Alert tone={flash.tone}>{flash.text}</Alert></div>}

      {keys === null ? (
        <div className="grid place-items-center py-20"><Spinner /></div>
      ) : keys.length === 0 ? (
        <EmptyState
          icon={<KeyRound className="size-5" />}
          title="No keys yet"
          sub="Add a Gemini or Groq key for the AI features. A YouTube Data API key is optional; it unlocks fuller channel data."
          action={<Button onClick={() => setShowForm(true)}><Plus className="size-4" /> Add your first key</Button>}
        />
      ) : (
        <div className="space-y-6">
          {groups.map((g) => (
            <Card key={g.title} className="p-0">
              <div className="border-b border-line px-5 py-4">
                <h3 className="text-sm font-semibold">{g.title}</h3>
                <p className="text-xs text-subtle">{g.sub}</p>
              </div>
              {g.items.length === 0 ? (
                <p className="px-5 py-6 text-sm text-subtle">No keys in this group yet.</p>
              ) : (
                <ul className="divide-y divide-line">
                  {g.items.map((k, i) => (
                    <li key={k.id} className={cn("px-5 py-4", !k.enabled && "opacity-50")}>
                    <div className="flex flex-col gap-3 md:flex-row md:items-center">
                      <div className="flex min-w-0 flex-1 items-center gap-3">
                        <span className="grid size-7 shrink-0 place-items-center rounded-md bg-white/5 font-mono text-xs text-muted">{i + 1}</span>
                        <div className="min-w-0">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="font-medium">{k.provider_label}</span>
                            {k.label && <span className="text-sm text-subtle">· {k.label}</span>}
                            <Badge tone={statusTone[k.status]}>{statusLabel[k.status]}</Badge>
                            {!k.available && k.enabled && k.unavailable_reason && <Badge tone="warn">{k.unavailable_reason}</Badge>}
                          </div>
                          <div className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-subtle">
                            <span className="font-mono">{k.hint}</span>
                            <span>Today: {k.usage_today}{k.daily_limit ? ` / ${k.daily_limit}` : ""}</span>
                            <span>Total: {k.total_usage}</span>
                            <span>Used {timeAgo(k.last_used_at)}</span>
                          </div>
                          {k.category === "text" && (
                            <div className="mt-1.5 flex flex-wrap items-center gap-1.5 text-xs">
                              <Cpu className="size-3.5 text-subtle" />
                              {(k.models?.length ? k.models : [k.default_model ?? "default"]).map((m) => {
                                const t = modelTests[k.id]?.find((x) => x.model === m);
                                return (
                                  <span key={m} title={t?.error ?? (m === k.last_model ? "Last used" : undefined)}
                                    className={cn("inline-flex items-center gap-1 rounded-md border px-1.5 py-0.5 font-mono",
                                      t ? (t.ok ? "border-good/30 text-good" : "border-bad/30 text-bad") : "border-line text-muted",
                                      m === k.last_model && !t && "border-brand/40 text-fg")}>
                                    {t && (t.ok ? <Check className="size-3" /> : <X className="size-3" />)}
                                    {m}
                                  </span>
                                );
                              })}
                              {!k.models?.length && <span className="text-subtle">(default)</span>}
                            </div>
                          )}
                          {k.last_error && <div className="mt-1 truncate text-xs text-bad/80" title={k.last_error}>{k.last_error}</div>}
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Button size="sm" variant="secondary" loading={busy === k.id} onClick={() => testKey(k.id)}>
                          <FlaskConical className="size-3.5" /> Test
                        </Button>
                        <Button size="sm" variant="ghost" onClick={() => setEditing(editing === k.id ? null : k.id)}>
                          <Pencil className="size-3.5" /> Edit
                        </Button>
                        <Button size="sm" variant="ghost" onClick={() => toggle(k)}>{k.enabled ? "Disable" : "Enable"}</Button>
                        <Button size="sm" variant="ghost" onClick={() => remove(k)} aria-label="Delete key"><Trash2 className="size-3.5" /></Button>
                      </div>
                    </div>
                    {editing === k.id && (
                      <KeyEditor k={k} provider={providers.find((p) => p.id === k.provider)} onCancel={() => setEditing(null)}
                        onSaved={async () => { setEditing(null); setModelTests((t) => ({ ...t, [k.id]: [] })); await load(); }} />
                    )}
                    </li>
                  ))}
                </ul>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
