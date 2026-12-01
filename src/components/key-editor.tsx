"use client";

import { useState, type FormEvent, type KeyboardEvent } from "react";
import { ArrowDown, ArrowUp, Download, Lock, Plus, X } from "lucide-react";
import { api, type ApiKey, type Provider } from "@/lib/api";
import { Alert, Button, Input, Label } from "@/components/ui";

const MAX_MODELS = 10;

/** Inline editor for one key: label, priority, daily limit and (for AI text keys) an ordered model list. */
export function KeyEditor({ k, provider, onSaved, onCancel }: { k: ApiKey; provider?: Provider; onSaved: () => void; onCancel: () => void }) {
  const isText = k.category === "text";
  const twoPart = Boolean(provider?.fields);
  const [newKey, setNewKey] = useState("");
  const [accountId, setAccountId] = useState(k.account_id ?? "");
  const [newToken, setNewToken] = useState("");
  const [label, setLabel] = useState(k.label ?? "");
  const [priority, setPriority] = useState(String(k.priority));
  const [limit, setLimit] = useState(k.daily_limit ? String(k.daily_limit) : "");
  const [models, setModels] = useState<string[]>(k.models ?? []);
  const [draft, setDraft] = useState("");
  const [available, setAvailable] = useState<string[] | null>(null);
  const [loadingList, setLoadingList] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  function addModel(name: string) {
    const m = name.trim();
    if (!m) return;
    if (models.includes(m)) return setError(`${m} is already in the list.`);
    if (models.length >= MAX_MODELS) return setError(`Up to ${MAX_MODELS} models per key.`);
    if (!/^[\w.\-:/@]{1,120}$/.test(m)) return setError("Model names can't contain spaces or special characters.");
    setError("");
    setModels([...models, m]);
    setDraft("");
  }

  function move(i: number, dir: -1 | 1) {
    const next = [...models];
    [next[i], next[i + dir]] = [next[i + dir], next[i]];
    setModels(next);
  }

  async function loadList() {
    setLoadingList(true);
    setError("");
    try {
      const r = await api<{ models: string[] }>(`/keys/${k.id}/models`);
      setAvailable(r.models);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't load models");
    } finally {
      setLoadingList(false);
    }
  }

  async function save(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError("");
    // A model typed but not added yet still counts.
    const finalModels = draft.trim() && !models.includes(draft.trim()) ? [...models, draft.trim()] : models;
    try {
      await api(`/keys/${k.id}`, {
        method: "PATCH",
        json: {
          label,
          priority: Number(priority) || 0,
          ...(limit ? { daily_limit: Number(limit) } : { clear_daily_limit: true }),
          ...(isText ? { models: finalModels } : {}),
          // Secrets: only sent when the user typed a new one (blank = keep the current key).
          ...(twoPart
            ? { ...(accountId.trim() && accountId.trim() !== k.account_id ? { account_id: accountId.trim() } : {}),
                ...(newToken.trim() ? { token: newToken.trim() } : {}) }
            : newKey.trim() ? { key: newKey.trim() } : {}),
        },
      });
      onSaved();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Couldn't save");
    } finally {
      setSaving(false);
    }
  }

  const onDraftKey = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") {
      e.preventDefault();
      addModel(draft);
    }
  };

  const suggestions = (available ?? []).filter((m) => !models.includes(m) && m.toLowerCase().includes(draft.trim().toLowerCase()));

  return (
    <form onSubmit={save} className="mt-3 grid gap-4 rounded-xl border border-line bg-white/[0.02] p-4 md:grid-cols-3">
      {twoPart ? (
        <>
          <div className="md:col-span-1">
            <Label htmlFor={`acc-${k.id}`}>Account ID</Label>
            <Input id={`acc-${k.id}`} value={accountId} onChange={(e) => setAccountId(e.target.value)} spellCheck={false}
              autoComplete="off" className="font-mono" placeholder="32-character Account ID" />
          </div>
          <div className="md:col-span-2">
            <Label htmlFor={`tok-${k.id}`}>New API token</Label>
            <div className="relative">
              <Lock className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-subtle" />
              <Input id={`tok-${k.id}`} type="password" value={newToken} onChange={(e) => setNewToken(e.target.value)}
                autoComplete="new-password" className="pl-9 font-mono" placeholder="Leave blank to keep the current token" />
            </div>
          </div>
        </>
      ) : (
        <div className="md:col-span-3">
          <Label htmlFor={`key-${k.id}`}>New API key</Label>
          <div className="relative">
            <Lock className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-subtle" />
            <Input id={`key-${k.id}`} type="password" value={newKey} onChange={(e) => setNewKey(e.target.value)}
              autoComplete="new-password" className="pl-9 font-mono" placeholder={`Leave blank to keep the current key (${k.hint})`} />
          </div>
        </div>
      )}
      <p className="-mt-2 text-xs text-subtle md:col-span-3">
        For safety the saved key is never shown. A new key is encrypted before it&apos;s stored, and the key&apos;s status resets until you test it.
      </p>
      <div>
        <Label htmlFor={`label-${k.id}`}>Label</Label>
        <Input id={`label-${k.id}`} value={label} maxLength={80} onChange={(e) => setLabel(e.target.value)} placeholder="e.g. Personal project" />
      </div>
      <div>
        <Label htmlFor={`prio-${k.id}`}>Priority (lower first)</Label>
        <Input id={`prio-${k.id}`} type="number" min={0} value={priority} onChange={(e) => setPriority(e.target.value)} />
      </div>
      <div>
        <Label htmlFor={`limit-${k.id}`}>Daily limit</Label>
        <Input id={`limit-${k.id}`} type="number" min={1} value={limit} onChange={(e) => setLimit(e.target.value)} placeholder="No limit" />
      </div>

      {isText && (
        <div className="md:col-span-3">
          <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
            <Label htmlFor={`model-${k.id}`}>Models on this key (tried top to bottom)</Label>
            <Button type="button" size="sm" variant="ghost" loading={loadingList} onClick={loadList}>
              <Download className="size-3.5" /> Load available models
            </Button>
          </div>

          {models.length === 0 ? (
            <p className="mb-2 rounded-lg border border-dashed border-line px-3 py-2 text-xs text-subtle">
              No models set, so the default <span className="font-mono text-muted">{k.default_model}</span> is used.
              Add several to fall back between models on the same key (e.g. a strong model first, a fast one after).
            </p>
          ) : (
            <ol className="mb-2 space-y-1.5">
              {models.map((m, i) => (
                <li key={m} className="flex items-center gap-2 rounded-lg border border-line bg-white/[0.03] px-3 py-1.5">
                  <span className="w-5 font-mono text-xs text-subtle">{i + 1}</span>
                  <span className="min-w-0 flex-1 truncate font-mono text-sm">{m}</span>
                  <button type="button" aria-label={`Move ${m} up`} disabled={i === 0} onClick={() => move(i, -1)}
                    className="rounded p-1 text-subtle hover:bg-white/5 hover:text-fg disabled:opacity-30">
                    <ArrowUp className="size-3.5" />
                  </button>
                  <button type="button" aria-label={`Move ${m} down`} disabled={i === models.length - 1} onClick={() => move(i, 1)}
                    className="rounded p-1 text-subtle hover:bg-white/5 hover:text-fg disabled:opacity-30">
                    <ArrowDown className="size-3.5" />
                  </button>
                  <button type="button" aria-label={`Remove ${m}`} onClick={() => setModels(models.filter((x) => x !== m))}
                    className="rounded p-1 text-subtle hover:bg-bad/10 hover:text-bad">
                    <X className="size-3.5" />
                  </button>
                </li>
              ))}
            </ol>
          )}

          <div className="flex gap-2">
            <Input id={`model-${k.id}`} value={draft} onChange={(e) => setDraft(e.target.value)} onKeyDown={onDraftKey}
              placeholder={available ? "Search or type a model name" : "Type a model name, e.g. gemini-2.5-flash"} className="font-mono" />
            <Button type="button" variant="secondary" onClick={() => addModel(draft)} disabled={!draft.trim()}>
              <Plus className="size-4" /> Add
            </Button>
          </div>

          {available && (
            <div className="mt-2 max-h-40 overflow-y-auto rounded-lg border border-line p-1">
              {suggestions.length === 0 ? (
                <p className="px-2 py-1.5 text-xs text-subtle">No more models match.</p>
              ) : suggestions.slice(0, 50).map((m) => (
                <button key={m} type="button" onClick={() => addModel(m)}
                  className="flex w-full items-center gap-2 rounded px-2 py-1 text-left font-mono text-xs text-muted hover:bg-white/5 hover:text-fg">
                  <Plus className="size-3 shrink-0" /> {m}
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {error && <div className="md:col-span-3"><Alert>{error}</Alert></div>}
      <div className="flex gap-2 md:col-span-3">
        <Button type="submit" loading={saving}>Save changes</Button>
        <Button type="button" variant="ghost" onClick={onCancel}>Cancel</Button>
      </div>
    </form>
  );
}
