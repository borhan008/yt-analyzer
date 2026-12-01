# yt-analyzer

**An AI growth studio for YouTube creators.** Track your channel and your competitors, find the videos that *boom*,
and turn them into video ideas, a weekly plan and a daily post, all on your own free AI keys with automatic fallback.

![CI/CD](https://github.com/borhan008/yt-analyzer/actions/workflows/ci-cd.yml/badge.svg)

> Course project for **AI Engineering**. AI tools were used during development; see [AI-USAGE.md](AI-USAGE.md).

| | |
|---|---|
| **Student** | _Your name / ID_ |
| **Course** | AI Engineering · _section / semester_ |
| **Live demo** | _https://your-project.vercel.app_ |
| **Repository** | https://github.com/borhan008/yt-analyzer |

---

## Table of contents
1. [The problem](#the-problem)
2. [Features](#features)
3. [How it works](#how-it-works)
4. [Tech stack](#tech-stack)
5. [Security: how API keys are protected](#security-how-api-keys-are-protected)
6. [YouTube data: with or without a key](#youtube-data-with-or-without-a-key)
7. [Auto-fallback between API keys](#auto-fallback-between-api-keys)
8. [Run it locally](#run-it-locally)
9. [Environment variables](#environment-variables)
10. [CI/CD and deployment](#cicd-and-deployment)
11. [API reference](#api-reference)
12. [Project structure](#project-structure)
13. [Roadmap](#roadmap)
14. [Limitations](#limitations)

---

## The problem
Small creators guess. They don't know which topics work in their niche, when to post, or what to make next.
Big creators have analysts; small ones have nothing. Free AI APIs exist, but each has tight rate limits,
so one key alone isn't reliable.

**yt-analyzer** studies real channel data, finds *outlier* videos (the ones that got far more views than the
channel's usual), and uses AI to turn those patterns into concrete next steps. It spreads AI work across several
free keys so the app keeps working when one hits its limit.

## Features

| Status | Feature | Description |
|:---:|---|---|
| ✅ | **Login & registration** | Email + password (bcrypt), HTTP-only session cookie. |
| ✅ | **Encrypted API key vault** | Add YouTube / Gemini / Groq / OpenRouter / OpenAI keys. Encrypted per user; only a masked hint is ever shown. |
| ✅ | **Auto-fallback router** | Keys are tried in priority order; rate-limited, out-of-quota or invalid keys are skipped automatically. Per-key daily limits and usage tracking. Each AI key can hold **several models** (e.g. a strong one, then a fast one), tried in order before moving to the next key. |
| ✅ | **Channel tracking** | Add channels by URL, `@handle` or ID. Mark one as *my channel*. |
| ✅ | **No YouTube key needed** | Without a key (or when all keys fail), channels load from YouTube's public RSS feed and channel page, marked as *Limited data*. A free key unlocks full data. |
| ✅ | **Channel analytics** | Median/average views, upload frequency, best weekday, engagement, shorts vs long-form. |
| ✅ | **Boom detection** | Outlier videos with a *boom score* (views ÷ channel median). |
| ✅ | **Dashboard** | Your stats, niche-wide top outliers, you-vs-competitors chart, setup checklist. |
| ✅ | **AI channel analysis** | Content pillars, winning title patterns, what drives outliers, opportunities. Cached. |
| ✅ | **Compare** | You vs competitors table + AI topic gaps (with evidence), format and posting insights, quick wins. |
| ✅ | **Video ideas** | 🔥 *Booming* (built on real outliers), ✨ *Something new*, 🎯 *For your channel*: title, hook, reason, thumbnail concept, predicted boom score. Save / dismiss. |
| ✅ | **Weekly plan** | Choose how many videos (1–7) → AI suggests ideas → pick → set length, tone, language, audience, hook/B-roll/CTA → full scripts are generated and **saved** → mark videos done → weekly progress ring + history. |
| ✅ | **Daily post** | Community post + matching image, created every morning by Vercel Cron (or on demand), with history. |
| ✅ | **Image studio** | 16:9 / 1:1 / 9:16 images with fallback: Cloudflare FLUX → Hugging Face FLUX → Pollinations, keyless fallback. |

> Built in two days; see [docs/PLAN.md](docs/PLAN.md) for the breakdown.

<!-- Add screenshots after deploying:
![Dashboard](docs/screenshots/dashboard.png)
![Channel](docs/screenshots/channel.png)
![API keys](docs/screenshots/keys.png)
-->

## How it works

```mermaid
flowchart LR
  U[Browser<br/>Next.js UI] -->|/api/* + session cookie| A[FastAPI<br/>Vercel Python function]
  A --> DB[(Postgres<br/>Neon)]
  A --> R{Fallback router}
  R -->|key 1 → 2| YT[YouTube Data API]
  R -.no key / all failed.-> RSS[Public RSS feed<br/>+ channel page]
  R -->|key 1 → 2 → 3| AI[Gemini / Groq / OpenRouter / OpenAI]
  R -->|key 1 → 2 → keyless| IMG[Cloudflare / Hugging Face / Pollinations]
  C[Vercel Cron<br/>daily 06:00 UTC] -->|daily post| A
```

1. The user adds API keys (optional for YouTube, needed for AI). The backend encrypts them and stores only ciphertext.
2. The user adds channels. The backend pulls channel stats and recent videos: from the YouTube Data API if the user
   has a working key (50 videos), otherwise from YouTube's public feed (15 videos). See [YouTube data: with or without a key](#youtube-data-with-or-without-a-key).
3. Analytics (median, outliers, best day, and so on) are computed in Python, so no AI cost there.
4. AI features send a compact summary of those numbers (medians, outlier titles + views, recent titles) to an LLM
   through the fallback router and ask for **JSON**. If a model returns invalid JSON, the router tries the next
   provider, so one flaky model doesn't break the feature.
5. Results are saved: AI analyses are cached, ideas, scripts, posts and images are stored, so nothing is lost and
   quota isn't spent twice.

**Boom score** = `video views / channel median views`. A score ≥ 2 marks an outlier: proof the topic or format
resonated beyond the channel's normal audience.

## Tech stack

| Layer | Choice | Why |
|---|---|---|
| Frontend | Next.js 15 (App Router), React 19, Tailwind CSS 4, Recharts, lucide icons | Fast, modern, first-class on Vercel |
| Backend | FastAPI (Python 3.12) as a Vercel serverless function | Typed, fast, easy AI/HTTP code |
| Database | PostgreSQL (Neon free tier) via SQLAlchemy 2; SQLite locally | Free, serverless-friendly |
| Auth | bcrypt + JWT in an HTTP-only cookie | No third-party auth needed |
| Crypto | `cryptography` Fernet + HKDF per-user keys | Standard, audited library |
| AI | Gemini, Groq, OpenRouter, OpenAI (user's own keys) | Free tiers + fallback |
| CI/CD | GitHub Actions → Vercel CLI | Tests gate every deploy |

## Security: how API keys are protected

- **Encrypted at rest.** Keys are encrypted with Fernet (AES-128-CBC + HMAC-SHA256) before they're saved.
- **A different key for every user.** The encryption key is derived with HKDF from a server master key (`ENCRYPTION_KEY`)
  and the user's ID, so one user's ciphertext can't be decrypted with another user's key.
- **Never sent back.** The API never returns the plain key or the ciphertext, only a hint like `AIza••••9Q2x`.
  Not even the owner can view it again; to change a key, delete it and add a new one.
- **Isolation.** Every key and channel query is filtered by the logged-in user; tests check users can't read or
  edit each other's keys.
- **Passwords** are hashed with bcrypt. Sessions are signed JWTs in `HttpOnly`, `SameSite=Lax`, `Secure` (production) cookies.

**Honest limitation:** the server must decrypt a key to call the AI provider (that's what makes the scheduled daily
post possible). Someone who has *both* the database and the `ENCRYPTION_KEY` env var could decrypt keys. Keep
`ENCRYPTION_KEY` only in Vercel's encrypted environment variables. Never commit it.

## YouTube data: with or without a key

A YouTube Data API key is **optional**. yt-analyzer tries sources in this order:

1. **The user's YouTube API keys**, with the usual auto-fallback between keys.
2. **Keyless fallback**, if there are no keys or every key failed (quota, invalid, down):
   - the channel page (`youtube.com/@handle`) gives the channel ID (from the canonical link), name, avatar, description and subscriber count;
   - the public RSS feed (`youtube.com/feeds/videos.xml?channel_id=…`) gives the 15 latest videos with views, likes and a `/shorts/` link for Shorts.

| | With a YouTube key | Without a key |
|---|---|---|
| Videos analyzed | 50 | 15 |
| Views, likes | ✅ | ✅ |
| Comments | ✅ | ❌ |
| Video length | ✅ | ❌ (Shorts still detected from the link) |
| Subscribers | exact | rounded (e.g. 21.5M) |
| Reliability | official API | YouTube may block cloud servers |

Channels loaded without a key show a **Limited data** badge. Add a key and press *Refresh* to upgrade them.
Code: [`backend/services/youtube_public.py`](backend/services/youtube_public.py) · Tests: [`tests/test_youtube_public.py`](tests/test_youtube_public.py)

## AI features

| Feature | Prompt grounded in | Output (JSON) | Saved as |
|---|---|---|---|
| Channel analysis | one channel's stats, outliers, recent titles | summary, pillars, title patterns, what works / avoid, opportunities | `AiResult` (cached) |
| Compare | my channel + up to 8 competitors | summary, topic gaps with evidence, format/posting insights, strengths, quick wins | `AiResult` (cached) |
| Video ideas | niche context + titles to avoid repeating | ideas split into booming / new / for_you, with a 0–10 boom score | `Idea` |
| Weekly scripts | the picked idea + script options | 3 titles, Markdown script with `[B-ROLL]` notes, thumbnail, description, tags | `WeeklyItem` |
| Daily post | niche context + last 7 posts | post text, hashtags, image prompt | `Post` + `Image` |

Prompts: [`backend/services/ai.py`](backend/services/ai.py). Scripts are generated **one video per request**, so each call
stays inside Vercel's 60 s limit and the UI shows progress as each script finishes.

### Images and watermarks
| Provider | Key | Watermark |
|---|---|---|
| Cloudflare Workers AI (FLUX schnell) | `ACCOUNT_ID:API_TOKEN` | none |
| Hugging Face (FLUX schnell) | HF token | none |
| Pollinations (with free token) | token from auth.pollinations.ai | none (provider's own `nologo` option for registered users) |
| Pollinations (no key) | none | small *pollinations.ai* logo, labelled in the UI |

Keys are tried in priority order; if none work, the keyless option is used, so images always work.
yt-analyzer never removes watermarks itself.

## Auto-fallback between API keys

```
for key in user's keys (by priority):
    skip if disabled, invalid, cooling down, or over its daily limit
    for model in key's models (or the provider default):
      try the request   (invalid key → skip this key's other models)
      ✓ success      → count usage, return result
      ✗ rate limit   → cool down 2 min, try next key
      ✗ quota used   → cool down until midnight UTC, try next key
      ✗ invalid key  → mark invalid, try next key
      ✗ provider down→ cool down 30 s, try next key
all failed → clear error listing what happened with each key
```
Code: [`backend/services/router.py`](backend/services/router.py) · Tests: [`tests/test_router.py`](tests/test_router.py), [`tests/test_models_per_key.py`](tests/test_models_per_key.py)

**Models per key.** On the API keys page, click **Models** on an AI key to add, remove and reorder models
(up to 10). **Load available models** asks the provider which models the key can use (for OpenRouter only the
free `:free` models). **Test** checks every model and marks each one ✓ or ✗. The last model that answered is
highlighted, and AI results show which `provider · model` produced them.

## Run it locally

**Requirements:** Node 20+, Python 3.12+.

```bash
git clone https://github.com/borhan008/yt-analyzer.git
cd yt-analyzer

# Backend
python -m venv .venv
# Windows: .venv\Scripts\activate   ·   macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn backend.main:app --reload --port 8000

# Frontend (second terminal)
npm install
npm run dev
```
Open http://localhost:3000. In development, Next.js proxies `/api/*` to FastAPI on port 8000.
API docs: http://localhost:8000/api/docs. With no `DATABASE_URL`, a local SQLite file (`local.db`) is used.

**Tests:** `pytest -q` (backend) · `npm run lint && npm run build` (frontend).

## Environment variables

| Name | Required | Description |
|---|---|---|
| `APP_ENV` | prod | `production` on Vercel: requires real secrets and enables secure cookies. |
| `DATABASE_URL` | prod | Postgres URL (Neon pooled connection string). Empty → SQLite locally. |
| `JWT_SECRET` | prod | Random string for signing sessions: `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `ENCRYPTION_KEY` | prod | Master key for API-key encryption: `python -c "import secrets,base64; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"`. **Never change it after users add keys.** |
| `CRON_SECRET` | prod | Random string. Vercel Cron sends it as `Authorization: Bearer …` to `/api/cron/daily-post` (schedule in `vercel.json`, 06:00 UTC daily). |
| `GEMINI_MODEL`, `GROQ_MODEL`, `OPENROUTER_MODEL`, `OPENAI_MODEL` | no | Override default models. |

## CI/CD and deployment

Every push and pull request runs [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml):

| Job | When | What |
|---|---|---|
| Backend | always | `ruff` lint + `pytest` |
| Frontend | always | ESLint, TypeScript check, `next build` |
| Deploy · preview | pull requests | Builds and deploys a preview URL (shown in the run summary) |
| Deploy · production | push to `main` | Deploys to production, **only if both test jobs pass** |

Vercel's own Git auto-deploy is turned off in `vercel.json` (`"git": {"deploymentEnabled": false}`), so GitHub
Actions is the only thing that deploys, and broken code never goes live.

### One-time setup
1. **Database:** create a free project on [neon.tech](https://neon.tech) and copy the *pooled* connection string.
2. **Vercel project:** on [vercel.com](https://vercel.com) → *Add New → Project* → import `borhan008/yt-analyzer`
   (framework: Next.js). Add the environment variables above (`APP_ENV=production`, `DATABASE_URL`, `JWT_SECRET`, `ENCRYPTION_KEY`).
3. **IDs:** locally run `npx vercel link`, then open `.vercel/project.json` and copy `orgId` and `projectId`.
4. **Token:** Vercel → *Account Settings → Tokens* → create a token.
5. **GitHub secrets:** repo → *Settings → Secrets and variables → Actions* → add
   `VERCEL_TOKEN`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID`.
6. Push to `main`. The workflow tests, builds and deploys automatically.

Until the secrets are added, the deploy jobs are skipped with a warning; tests still run.

## API reference
Interactive docs at `/api/docs`. Main endpoints:

| Method | Path | Description |
|---|---|---|
| POST | `/api/auth/register` · `/api/auth/login` · `/api/auth/logout` | Account & session |
| GET | `/api/auth/me` | Current user |
| GET / POST | `/api/keys` | List (masked) / add encrypted key |
| PATCH / DELETE | `/api/keys/{id}` | Update label, priority, limit, enabled / delete |
| POST | `/api/keys/{id}/test` | Make one small real call to check the key |
| GET / POST | `/api/channels` | List / add channel (`{query, is_mine}`) |
| GET / PATCH / DELETE | `/api/channels/{id}` | Channel + analytics / set "mine" / remove |
| POST | `/api/channels/{id}/refresh` | Re-sync stats and videos |
| GET | `/api/dashboard` | Overview numbers |
| GET / POST | `/api/channels/{id}/ai` | Cached / new AI channel analysis |
| GET / POST | `/api/compare` | Cached / new AI comparison |
| GET · POST · PATCH | `/api/ideas` · `/api/ideas/generate` · `/api/ideas/{id}` | List / generate (`{count}`) / save-dismiss |
| POST | `/api/weekly/suggestions` | `{count}` → count + 3 grouped ideas |
| GET / POST | `/api/weekly` | List plans with progress / create (`{count, idea_ids, options}`) |
| GET / DELETE | `/api/weekly/{id}` | One plan / delete |
| GET · POST · PATCH | `/api/weekly/items/{id}` · `…/generate` · `…` | Script / (re)generate / set status `planned·scripted·done` |
| GET / POST / DELETE | `/api/images` · `/api/images/{id}` | History / generate (`{prompt, size}`) / delete |
| GET / POST | `/api/posts` · `/api/posts/today?replace=` | History / today's post |
| GET | `/api/cron/daily-post` | Daily job (needs `CRON_SECRET`) |

## Project structure
```
api/index.py              Vercel entry point → backend.main:app
backend/
  main.py                 FastAPI app
  config.py, db.py        settings, database
  models.py               User, ApiKey, Channel, Video, Idea, WeeklyPlan/Item, Post, Image, AiResult
  security.py             bcrypt, JWT, per-user encryption
  routers/                auth, keys, channels, dashboard, ai (analysis/compare/ideas), weekly, content (images/posts/cron)
  services/
    router.py             auto-fallback between keys
    providers.py          Gemini / Groq / OpenRouter / OpenAI
    youtube.py            YouTube Data API client
    youtube_public.py     keyless fallback (RSS feed + channel page)
    analytics.py          medians, outliers, boom score
    ai.py                 grounded prompts + JSON parsing
    images.py             image providers + fallback
src/
  app/                    Next.js pages (landing, auth, (app)/dashboard, channels, keys …)
  components/             UI kit, app shell, charts
  lib/                    API client, helpers
tests/                    pytest suite
.github/workflows/        CI/CD
docs/PLAN.md              product plan & task breakdown
```

## Roadmap
Both days are done; see [docs/PLAN.md](docs/PLAN.md). Ideas for later: streaming script generation, publishing
posts to Telegram, per-video performance tracking after upload, team accounts.

## Limitations
- The YouTube Data API free quota is 10,000 units/day per key; one channel sync costs about 3 units.
- Only the latest 50 videos per channel are analyzed (15 without a key).
- Keyless mode reads public YouTube pages, which can change or be blocked from cloud IPs (e.g. Vercel). It's a fallback, not a replacement for a key.
- With an API key, "Shorts" are detected as videos ≤ 60 s (the API doesn't flag Shorts directly); without a key, from the feed's `/shorts/` link.
- Boom score is a heuristic: it shows what *already* worked, not a guarantee.
- Vercel Hobby cron runs at most once per day, which is enough for the daily post. One cron run handles up to 20 users.
- AI quality depends on the model behind the user's keys; the boom score on ideas is the model's estimate, not a prediction.
- Images from keyed providers are stored in the database as data URLs. Fine for a course project; object storage would be better at scale.
