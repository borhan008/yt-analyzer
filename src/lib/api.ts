// Small fetch wrapper for our FastAPI backend (same origin, cookie session).

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

function errorMessage(data: unknown, fallback: string): string {
  if (data && typeof data === "object" && "detail" in data) {
    const detail = (data as { detail: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail[0]?.msg) {
      return detail.map((d: { msg: string }) => d.msg.replace(/^Value error, /, "")).join(", ");
    }
  }
  return fallback;
}

export async function api<T = unknown>(path: string, init: RequestInit & { json?: unknown } = {}): Promise<T> {
  const { json, headers, ...rest } = init;
  const res = await fetch(`/api${path}`, {
    credentials: "include",
    headers: { ...(json !== undefined ? { "Content-Type": "application/json" } : {}), ...headers },
    body: json !== undefined ? JSON.stringify(json) : init.body,
    ...rest,
  });
  const text = await res.text();
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      // Got HTML/plain text instead of JSON: the request never reached FastAPI
      // (backend not running, function crashed, or the /api route isn't wired up).
      throw new ApiError(res.status, serverDownMessage(res.status, text));
    }
  }
  if (!res.ok) throw new ApiError(res.status, errorMessage(data, `Request failed (${res.status})`));
  return data as T;
}

function serverDownMessage(status: number, body: string): string {
  if (/vercel\.com\/sso|Authentication Required/i.test(body)) {
    return "This deployment is protected by Vercel Authentication. Turn off Deployment Protection in Vercel or use the production URL.";
  }
  if (status === 404) return "The API wasn't found (404). The backend route isn't set up on this deployment.";
  if (status >= 500 || status === 0) {
    return `The API server isn't responding (${status}). If you're running locally, start the backend: uvicorn backend.main:app --port 8000. On Vercel, check the function logs and environment variables.`;
  }
  return `The server sent an unexpected response (${status}) instead of JSON.`;
}

// ---- Types shared by pages ------------------------------------------------

export type User = { id: number; name: string; email: string; created_at: string };

export type KeyField = { name: string; label: string; secret: boolean; placeholder: string; help: string };
export type Provider = { id: string; label: string; category: string; docs: string; hint: string; fields?: KeyField[] };

export type ApiKey = {
  id: number;
  provider: string;
  provider_label: string;
  category: string;
  label: string;
  hint: string;
  priority: number;
  enabled: boolean;
  status: "active" | "rate_limited" | "invalid" | "error" | "untested";
  available: boolean;
  unavailable_reason: string | null;
  daily_limit: number | null;
  usage_today: number;
  total_usage: number;
  last_error: string | null;
  last_used_at: string | null;
  /** Models tried in order on this key (text keys only). Empty = provider default. */
  models: string[] | null;
  default_model: string | null;
  last_model: string | null;
  /** Cloudflare only: the (non-secret) Account ID part of the key. */
  account_id: string | null;
};

export type ModelTest = { model: string; ok: boolean; error?: string };

export type VideoStat = {
  id: number;
  youtube_id: string;
  title: string;
  thumbnail_url: string | null;
  published_at: string | null;
  duration_seconds: number;
  is_short: boolean;
  views: number;
  likes: number;
  comments: number;
  engagement_rate: number;
  boom_score: number;
  url: string;
  channel_title?: string;
  channel_id?: number;
};

export type ChannelSummary = {
  has_data: boolean;
  median_views: number;
  average_views: number;
  uploads_per_week: number;
  best_weekday: string | null;
  engagement_rate: number;
  outlier_count: number;
};

export type Channel = {
  id: number;
  youtube_id: string;
  is_mine: boolean;
  title: string;
  handle: string | null;
  description: string;
  thumbnail_url: string | null;
  country: string | null;
  subscribers: number;
  total_views: number;
  video_count: number;
  last_synced_at: string | null;
  data_source: "api" | "public";
  url: string;
  summary?: ChannelSummary;
};

export type Analytics = {
  has_data: boolean;
  video_count_analyzed: number;
  median_views: number;
  average_views: number;
  uploads_per_week: number;
  best_weekday: string | null;
  engagement_rate: number;
  shorts: { count: number; median_views: number };
  long_form: { count: number; median_views: number };
  weekday_stats: { day: string; videos: number; median_views: number }[];
  outliers: VideoStat[];
  timeline: { date: string | null; views: number; title: string; boom_score: number }[];
  top_videos: VideoStat[];
};

// ---- Day 2: AI features ----------------------------------------------------

export type AiResult<T> = { content: T; provider: string | null; created_at: string } | null;

export type IdeaKind = "booming" | "new" | "for_you";

export type Idea = {
  id: number;
  kind: IdeaKind;
  title: string;
  hook: string;
  reason: string;
  thumbnail_concept: string;
  format: "long" | "short";
  boom_score: number;
  source_video: string | null;
  status: "new" | "saved" | "dismissed" | "used";
  provider: string | null;
  created_at: string;
};

export type ItemStatus = "planned" | "scripted" | "done";

export type WeeklyItem = {
  id: number;
  plan_id: number;
  position: number;
  kind: IdeaKind;
  title: string;
  hook: string;
  status: ItemStatus;
  has_script: boolean;
  error: string | null;
  done_at: string | null;
};

export type WeeklyItemFull = WeeklyItem & {
  reason: string;
  script: string;
  title_options: string[];
  thumbnail_concept: string;
  description: string;
  tags: string[];
  provider: string | null;
  options: ScriptOptions;
  week_start: string;
};

export type ScriptOptions = {
  length: "short" | "5" | "10" | "15";
  tone: string;
  language: string;
  audience: string;
  hook: boolean;
  broll: boolean;
  cta: boolean;
  notes: string;
};

export type WeeklyPlan = {
  id: number;
  week_start: string;
  week_end: string;
  target_count: number;
  options: ScriptOptions;
  is_current: boolean;
  progress: { done: number; scripted: number; total: number; percent: number };
  items: WeeklyItem[];
};

export type GeneratedImage = {
  id: number;
  prompt: string;
  src: string;
  provider: string;
  has_logo: boolean;
  width: number;
  height: number;
  created_at: string;
};

export type DailyPost = {
  id: number;
  date: string;
  text: string;
  hashtags: string[];
  image_prompt: string;
  image: GeneratedImage | null;
  provider: string | null;
  created_at: string;
};
