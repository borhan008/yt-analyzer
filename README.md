# yt-analyzer

**An AI growth studio for YouTube creators.** Track your channel and your competitors, find the videos that *boom*,
and turn them into video ideas, a weekly plan and a daily post, all on your own free AI keys with automatic fallback.

[![Live demo](https://img.shields.io/badge/Live_demo-yt--analyzer--five.vercel.app-ff3b4e?style=for-the-badge&logo=vercel&logoColor=white)](https://yt-analyzer-five.vercel.app)
![CI/CD](https://github.com/borhan008/yt-analyzer/actions/workflows/ci-cd.yml/badge.svg)

### 🔗 [View the live app → yt-analyzer-five.vercel.app](https://yt-analyzer-five.vercel.app)
Create a free account, add a free AI key (Groq, Gemini or Cloudflare) and a few channels, and try it.

> Built by **brhn**. AI tools were used during development; see [AI-USAGE.md](AI-USAGE.md).

| | |
|---|---|
| **Built by** | brhn |
| **Live app** | [yt-analyzer-five.vercel.app](https://yt-analyzer-five.vercel.app) |
| **Repository** | https://github.com/borhan008/yt-analyzer |

### 📄 Project documents

| Document | What's inside |
|---|---|
| [**Project Proposal** (PDF, 2 pages)](docs/Project-Proposal.pdf) | Problem statement, proposed solution, AI approach, tech stack |
| [**Final Report** (PDF, 4 pages)](docs/Final-Report.pdf) | Problem solved, design decisions, AI workflow, results, conclusions |
| [**Development plan**](docs/PLAN.md) | The two-day task breakdown, data model and risks, written before coding |
| [**AI usage log**](AI-USAGE.md) | How AI was used, prompt by prompt |

---

## Demo

<p align="center">
  <img src="docs/demo/yt-analyzer-demo.gif" alt="yt-analyzer demo: landing, dashboard, channel AI analysis, compare, video ideas, weekly plan with a generated script, daily post, API keys with multiple models" width="100%">
</p>

<p align="center">
  🎬 <a href="docs/demo/yt-analyzer-demo.mp4"><b>Watch the full-quality demo video (MP4, 1 min)</b></a>
  &nbsp;·&nbsp;
  🔗 <a href="https://yt-analyzer-five.vercel.app"><b>Try the live app</b></a>
</p>

Everything in the demo is real output from the running app: a real channel and a competitor, analyzed with a free
Groq key (`openai/gpt-oss-120b`, with `gpt-oss-20b` as the backup model on the same key).

| Dashboard | AI channel analysis | Compare with competitors |
|---|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Channel](docs/screenshots/channel.png) | ![Compare](docs/screenshots/compare.png) |
| **Video ideas** | **Weekly plan** | **Generated script** |
| ![Ideas](docs/screenshots/ideas.png) | ![Weekly plan](docs/screenshots/weekly.png) | ![Script](docs/screenshots/script.png) |
| **Daily post + image** | **Encrypted keys, several models per key** | **Landing page** |
| ![Daily post](docs/screenshots/daily-post.png) | ![API keys](docs/screenshots/keys.png) | ![Landing](docs/screenshots/landing.png) |

---

## Table of contents
1. [The problem](#the-problem)
2. [How yt-analyzer solves it](#how-yt-analyzer-solves-it)
3. [How it works](#how-it-works)
4. [How it makes creators faster](#how-it-makes-creators-faster)
5. [Why it's better than the alternatives](#why-its-better-than-the-alternatives)
6. [Features](#features)
7. [How I built it](#how-i-built-it)
8. [How we tackled the problems](#how-we-tackled-the-problems)
9. [How AI was used](#how-ai-was-used)
10. [Tech stack: what we used](#tech-stack-what-we-used)
11. [Security: how API keys are protected](#security-how-api-keys-are-protected)
12. [YouTube data: with or without a key](#youtube-data-with-or-without-a-key)
13. [AI features](#ai-features)
14. [Auto-fallback between API keys](#auto-fallback-between-api-keys)
15. [Run it locally](#run-it-locally)
16. [Environment variables](#environment-variables)
17. [CI/CD and deployment](#cicd-and-deployment)
18. [API reference](#api-reference)
19. [Project structure](#project-structure)
20. [Future roadmap](#future-roadmap)
21. [Limitations](#limitations)

---

## The problem
Small YouTube creators mostly **guess**:

- **What should I make next?** They don't know which topics are working in their niche right now.
- **Why did that one video blow up?** One video gets 20× the usual views, but nothing tells them why or how to repeat it.
- **What are competitors doing better?** Checking 5 channels by hand, video by video, takes hours.
- **Planning and writing are slow.** Turning a vague idea into a script, titles, a thumbnail idea and a description
  takes a whole evening per video.
- **Staying active is tiring.** A community post every day is one more thing to write.
- **AI tools are expensive or unreliable.** Paid tools cost a monthly fee, free AI keys hit rate limits quickly, and
  a generic chatbot knows nothing about *your* channel.

Big creators have analysts and writers. Small creators have none of that.

## How yt-analyzer solves it

| Problem | What yt-analyzer does |
|---|---|
| "What should I make next?" | **Video ideas** in 3 groups: 🔥 *booming* (built on real outlier videos), ✨ *something new*, 🎯 *for your channel*. Each comes with a hook, a reason and a boom score |
| "Why did that video blow up?" | **Boom detection** finds outliers (views ÷ channel median). **AI channel analysis** explains the content pillars, title patterns and what drives the outliers |
| "What are competitors doing better?" | **Compare** puts you next to every competitor and lists topic gaps, each backed by a real competitor video and its views |
| Planning and writing are slow | **Weekly plan**: pick how many videos, choose from AI suggestions, set length / tone / language, and get full saved scripts with titles, B-roll notes, a thumbnail idea and a description. Tick videos off as you publish |
| Staying active is tiring | **Daily post**: a community post and a matching image, created automatically every morning |
| AI is expensive or unreliable | Bring your **own free keys** (Gemini, Groq, OpenRouter, Cloudflare Workers AI…). You can add several keys and **several models per key**, with **automatic fallback** when one hits a limit. Keys are **encrypted** per user |
| No YouTube API key | Works **without one**, using YouTube's public feed (limited data). A free key unlocks full data |

## How it works

### Architecture

```mermaid
flowchart LR
  U["Browser<br/>Next.js 15 UI"] -->|"/api/* + session cookie"| A["FastAPI<br/>Vercel Python function"]
  A --> DB[("Postgres (Neon)<br/>SQLite locally")]
  A --> AN["Analytics engine<br/>medians, outliers, boom score<br/>pure Python, no AI cost"]
  A --> R{"Fallback router"}
  R -->|"key 1 → key 2"| YT["YouTube Data API"]
  R -.->|"no key / all failed"| RSS["Public RSS feed<br/>+ channel page"]
  R -->|"key → model → next key"| AI["Gemini · Groq · OpenRouter · Cloudflare · OpenAI"]
  R -->|"key → keyless"| IMG["Cloudflare · Hugging Face · Pollinations"]
  C["Vercel Cron<br/>daily 06:00 UTC"] -->|"daily post"| A
  GH["GitHub Actions<br/>lint + tests + build"] -->|"deploy when green"| V["Vercel"]
```

### What the user does

```mermaid
flowchart TD
  A["Register / log in"] --> B["Add free API keys<br/>encrypted"]
  B --> C["Add my channel + competitors"]
  C --> D["Dashboard & boom detection<br/>instant, computed in Python"]
  D --> E["AI channel analysis"]
  D --> F["Compare with competitors"]
  D --> G["Video ideas"]
  G --> H["Weekly plan:<br/>choose count → pick ideas → script options"]
  H --> I["Full scripts generated & saved"]
  I --> J["Record, publish, mark done → progress"]
  D --> K["Daily post + image<br/>automatic every morning"]
```

### What happens on one AI request

```mermaid
sequenceDiagram
  participant UI as Next.js UI
  participant API as FastAPI
  participant AN as Analytics
  participant R as Fallback router
  participant LLM as AI provider
  participant DB as Database
  UI->>API: POST /api/ideas/generate {count: 9}
  API->>DB: load my channel, competitors, videos
  API->>AN: medians, outliers, best day, shorts vs long
  AN-->>API: compact facts (real titles + numbers)
  API->>R: grounded prompt, ask for JSON
  loop each key by priority, each model on the key
    R->>LLM: request
    alt 429 / quota / down / invalid JSON
      LLM-->>R: error, so cool down and try the next model or key
    else success
      LLM-->>R: JSON
    end
  end
  R-->>API: parsed JSON + "groq · gpt-oss-120b"
  API->>DB: save ideas (never pay twice for the same answer)
  API-->>UI: ideas
```

### Auto-fallback: why it never gets stuck

```mermaid
flowchart TD
  S["AI request"] --> K{"Next usable key?<br/>enabled, not cooling down,<br/>under daily limit"}
  K -->|"none left"| X["Clear error listing what<br/>happened with each key"]
  K -->|"yes"| M{"Next model<br/>on this key?"}
  M -->|"no more models"| K
  M -->|"yes"| T["Call provider"]
  T -->|"✓ valid JSON"| OK["Save result, count usage,<br/>remember the model"]
  T -->|"429 rate limit"| M
  T -->|"quota used up"| M
  T -->|"invalid JSON"| M
  T -->|"invalid key"| K
```

### Weekly plan flow

```mermaid
flowchart LR
  A["How many videos<br/>this week? 1–7"] --> B["AI suggests more than needed:<br/>🔥 booming · ✨ new · 🎯 for you"]
  B --> C["User marks the ones they want"]
  C --> D["Script options:<br/>length · tone · language ·<br/>audience · hook · B-roll · CTA"]
  D --> E["One script per request<br/>fits the serverless 60 s limit"]
  E --> F["Saved: titles, script,<br/>thumbnail idea, description, tags"]
  F --> G["planned → scripted → done"]
  G --> H["Weekly progress ring + history"]
```

**Boom score** = `video views / channel median views`. A score of 2 or more marks an outlier: proof the topic or
format reached beyond the channel's normal audience.

**Grounding.** The AI never sees raw data dumps. Python computes the numbers first and sends a compact summary
(medians, outlier titles with views, recent titles). Prompts stay small and fast, and answers quote real data instead
of inventing it.

## How it makes creators faster

| Task | By hand | With yt-analyzer |
|---|---|---|
| Check 5 competitors' recent videos and spot what broke out | ~1–2 hours of scrolling | Instant: boom detection on the dashboard |
| Work out what a channel does well | ~1 hour of watching and notes | ~3 s: AI channel analysis, saved |
| Find topic gaps vs competitors | ~1–2 hours | ~4 s: Compare, with evidence for each gap |
| Come up with grounded video ideas | ~1 hour of brainstorming | ~6 s for 6–9 ideas |
| Write a 5-minute script with titles and a description | ~2–3 hours | ~5 s for a first draft (811 words in our test) |
| Write a daily community post with an image | ~15 min a day | Automatic every morning |

The "by hand" times are rough estimates. The yt-analyzer times were measured in the real-key test (Groq,
`gpt-oss-120b`).

**Why it's fast under the hood**
- **Numbers without AI.** Analytics run in Python in milliseconds; AI is only used where it adds judgment.
- **Small prompts.** Only compact facts are sent, so models answer in seconds.
- **Everything is cached.** Analyses, ideas, scripts, posts and images are saved, so reopening them costs nothing.
- **No waiting on limits.** When a key or model hits a limit, the next one answers right away instead of failing.
- **One script per request.** Each call stays well inside serverless time limits, and the UI shows progress as each script finishes.
- **Cheap YouTube sync.** About 3 API quota units per channel, or zero with the keyless feed.

## Why it's better than the alternatives

| | Generic AI chatbot | Paid creator tools (extensions / SaaS) | **yt-analyzer** |
|---|---|---|---|
| Knows your channel's real numbers | ❌ you paste data by hand | ✅ | ✅ |
| Learns from competitors' outliers | ❌ | partly | ✅ boom score + AI explanation |
| Ideas → weekly plan → saved scripts in one flow | ❌ | rarely | ✅ |
| Automatic daily post + image | ❌ | ❌ | ✅ |
| Cost | subscription for the best models | monthly subscription for full features | **free**, on your own free keys |
| Survives rate limits | ❌ | n/a | ✅ several keys, several models per key, auto-fallback |
| Your keys stay private | n/a | n/a | ✅ encrypted per user, never shown again |
| Open source, self-hostable | ❌ | ❌ | ✅ |

This compares the general approaches, not every feature of any one product.

## Features

| Status | Feature | Description |
|:---:|---|---|
| ✅ | **Login & registration** | Email + password (bcrypt), HTTP-only session cookie. |
| ✅ | **Encrypted API key vault** | Add YouTube / Gemini / Groq / OpenRouter / Cloudflare Workers AI (text + images) / OpenAI keys. Encrypted per user; only a masked hint is ever shown. **Edit** any key: replace it (the old one is never shown), fix a Cloudflare Account ID, or change label, priority, limit and models. |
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

## How I built it

yt-analyzer is built by **brhn**. I used AI as a pair programmer and as a "senior product manager",
but I made the product decisions, tested everything, and committed each feature separately. The full log is in
[AI-USAGE.md](AI-USAGE.md).

1. **Idea → product.** I started from a real problem (small creators guessing what to make) and described the product
   I wanted: channel tracking, competitor analysis, "what can boom", video ideas, a weekly plan, a daily post with an
   image, encrypted API keys with auto-fallback, login, and a professional UI.
2. **Plan first, no code.** I asked the AI to act as a senior PM and split the work into **Day 1 (foundation)** and
   **Day 2 (AI features)**, with a task table, data model, risks and a "done when" for each part
   ([docs/PLAN.md](docs/PLAN.md)).
3. **CI/CD from day one.** GitHub Actions runs lint, tests and the build on every push; only green builds deploy to Vercel.
4. **Day 1:** auth, encrypted key vault, fallback router, YouTube client, analytics, dashboard and channel pages.
   When I asked whether a YouTube API key was really needed, we made it **optional**, with a keyless fallback.
5. **My weekly-plan spec.** I described exactly how the weekly plan should work: choose the count, the AI suggests
   booming / new / for-you ideas, I mark the ones I want, set script options such as length, generate and save,
   mark done, and see progress. It went into the plan and was built as specified.
6. **Day 2:** AI analysis, compare, ideas, weekly plan, image providers, daily post with cron.
7. **Testing with my real key.** After adding a Groq key I asked for **several models per key**, editable in the UI.
   The real-key run then found two bugs (a rate-limit cooldown issue and speech models in the model list), which were fixed.
8. **Honesty checks.** When the AI claimed free Pollinations images had no watermark, a real test showed a logo.
   The code, UI and docs were corrected.

9. **Going live.** On Vercel the API first crashed with a blank HTML 500 page. We made the backend explain
   missing settings in JSON, and switched deployment to Vercel's GitHub integration, so every push to `main` goes live.
10. **More providers, easier keys.** I asked for Cloudflare Workers AI as a text provider, separate Account ID / token
    fields, an **Edit** button on every key, and free-key tips in the weekly plan. A real Cloudflare key then took
    several rounds of debugging (see below).

**In numbers:** 96 backend tests · one commit per feature · a two-day plan with both days done · live on Vercel.

## How we tackled the problems

Every row is a real problem we hit while building or testing, how we found it, and how it's solved in the code.

| # | Problem | How we found it | How we solved it | Proof |
|---|---|---|---|---|
| 1 | **Free AI keys hit rate limits** | Real test: Groq returned `429` on `gpt-oss-120b` mid-way through a weekly plan | Fallback router: several keys, **several models per key**, cooldowns per error type (2 min for 429, until midnight for quota). Changing a key's models clears its cooldown so the new model is tried at once | [`router.py`](backend/services/router.py), [`test_router.py`](tests/test_router.py), [`test_models_per_key.py`](tests/test_models_per_key.py) |
| 2 | **LLMs return broken JSON** | Models wrap JSON in code fences, add chatter or trailing commas | JSON mode where supported; `extract_json` strips fences, finds the object and fixes trailing commas; invalid JSON counts as a failed call and moves to the next model **without** cooling down the key | [`ai.py`](backend/services/ai.py), `test_extract_json`, `test_invalid_json_falls_back_to_next_provider` |
| 3 | **AI inventing numbers** | A plain chatbot doesn't know the channel's real stats | **Grounding**: Python computes medians, outliers and boom scores first; the prompt only contains those facts and real titles, and the system prompt forbids invented statistics | [`analytics.py`](backend/services/analytics.py), `channel_facts()` |
| 4 | **No YouTube API key / quota used up** | I asked whether the key was really needed | Keyless fallback: YouTube's public RSS feed (15 videos) + the channel page, marked *Limited data*. The first version picked up a *related* channel's ID from the page; fixed by reading the canonical link | [`youtube_public.py`](backend/services/youtube_public.py), [`test_youtube_public.py`](tests/test_youtube_public.py) |
| 5 | **"Nobody can see my key"** | Requirement from day one | Fernet encryption with a per-user key (HKDF), keys never returned (only `AIza••••9Q2x`), and **Edit** replaces a key without ever showing the old one. Cloudflare's Account ID (not a secret) is shown so a wrong one can be fixed | [`security.py`](backend/security.py), `test_keys.py` |
| 6 | **Serverless 60 s time limit** | Long scripts for several videos would not fit in one request | One script per request; the UI generates them one by one and shows progress | `POST /api/weekly/items/{id}/generate` |
| 7 | **Watermarked images** | A real Pollinations image had a logo (the AI had said it wouldn't) | Use models without watermarks (Cloudflare FLUX, Hugging Face, Pollinations with a token); keyless images are labelled. We never strip watermarks | [`images.py`](backend/services/images.py) |
| 8 | **Free tiers are small** | Planning 7 long scripts would burn a free key's daily budget | Weekly wizard recommends 1–3 videos and Short / 5-minute scripts, defaults to 5 min, and estimates the words to generate with a warning when it's heavy | [`weekly/new/page.tsx`](src/app/(app)/weekly/new/page.tsx) |
| 9 | **Vercel showed `Unexpected token '<'`** | Sign-up on the live site; `/api/*` returned an HTML 500 page | The backend no longer crashes on missing settings: `/api/health` and every API call return JSON naming what's missing (e.g. `DATABASE_URL`), with passwords redacted. The frontend explains HTML responses instead of showing a parse error. Deployment moved to Vercel's GitHub integration | [`main.py`](backend/main.py), [`test_misconfigured.py`](tests/test_misconfigured.py) |
| 10 | **Cloudflare said `403: key rejected`** | My real Cloudflare key | Debugged step by step, adding a check for each cause: account ID format (or swapped fields) → token valid? (Cloudflare's verify API) → which accounts the token belongs to (catches a Zone ID pasted as the Account ID) → a tiny Workers AI test call → Cloudflare's own error text. That showed the key was fine and only one model call failed, so we switched to Workers AI's main endpoint (OpenAI-style one as fallback), and a model failure no longer marks the whole key invalid | [`providers.py`](backend/services/providers.py), [`test_cloudflare_text.py`](tests/test_cloudflare_text.py) |

**How we work on a bug:** reproduce it on the real thing (real key, live site), read the provider's actual answer, add
a check that explains it to the user, write a test that fakes that exact answer, then fix and redeploy.

## How AI was used

AI use is fully disclosed in **[AI-USAGE.md](AI-USAGE.md)**. In short:

| Who | Did what |
|---|---|
| **Me (brhn)** | The idea and every requirement (weekly-plan spec, optional YouTube key, models per key, Cloudflare, editing keys, free-key tips, README contents), decisions, testing with my real keys, deploying |
| **Claude Code** (AI pair programmer) | Acted as senior PM for the two-day plan, then wrote most of the code, tests, docs, CI/CD, the demo recording and the diagrams |
| **Both** | Reviewing: every AI claim was checked against reality (real API calls, the browser, the live site) |

```mermaid
flowchart LR
  A["👤 I describe a feature<br/>or report a bug"] --> B["🤖 AI plans it<br/>(PM view, tasks)"]
  B --> C["🤖 AI writes code<br/>+ tests"]
  C --> D["✅ Tests, lint, types,<br/>build (CI)"]
  D --> E["🧪 Check in the browser<br/>and with real keys"]
  E -->|"bug or wrong claim"| C
  E -->|"works"| F["📦 One commit per feature<br/>→ GitHub → Vercel"]
  F --> G["👤 I use it on the live site"]
  G -->|"new idea / problem"| A
```

**Where AI got it wrong, and how we caught it:** it said Pollinations images have no watermark (a real image had a
logo); its first keyless YouTube parser grabbed the wrong channel ID; it overwrote the app's build while the dev
server ran (styles disappeared); and its first Cloudflare error message hid Cloudflare's real reason. Each was caught
by testing against the real thing, then fixed and documented.

## Tech stack: what we used

| Layer | Choice | Why |
|---|---|---|
| Frontend | Next.js 15 (App Router), React 19, Tailwind CSS 4, Recharts, lucide icons | Fast, modern, first-class on Vercel |
| Backend | FastAPI (Python 3.12) as a Vercel serverless function | Typed, fast, easy AI/HTTP code |
| Database | PostgreSQL (Neon free tier) via SQLAlchemy 2; SQLite locally | Free, serverless-friendly |
| Auth | bcrypt + JWT in an HTTP-only cookie | No third-party auth needed |
| Crypto | `cryptography` Fernet + HKDF per-user keys | Standard, audited library |
| AI | Gemini, Groq, OpenRouter, Cloudflare Workers AI, OpenAI (user's own keys) | Free tiers + fallback |
| Images | Cloudflare Workers AI / Hugging Face FLUX, Pollinations | Free, with a keyless fallback |
| Scheduling | Vercel Cron | Daily post without running a server |
| CI/CD | GitHub Actions → Vercel CLI | Tests gate every deploy |
| Testing | pytest (96 tests with fake LLM / HTTP), ruff, ESLint, TypeScript | Fast; no real keys needed in CI |
| AI assistance | Claude (Claude Code) as pair programmer and PM | See [AI-USAGE.md](AI-USAGE.md) |

## Security: how API keys are protected

- **Encrypted at rest.** Keys are encrypted with Fernet (AES-128-CBC + HMAC-SHA256) before they're saved.
- **A different key for every user.** The encryption key is derived with HKDF from a server master key (`ENCRYPTION_KEY`)
  and the user's ID, so one user's ciphertext can't be decrypted with another user's key.
- **Never sent back.** The API never returns the plain key or the ciphertext, only a hint like `AIza••••9Q2x`.
  Not even the owner can view it again; to change a key, use **Edit → New API key** (it's re-encrypted).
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
free `:free` models; for Cloudflare, its text-generation models). **Test** checks every model and marks each one ✓ or ✗. The last model that answered is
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
| `GEMINI_MODEL`, `GROQ_MODEL`, `OPENROUTER_MODEL`, `CLOUDFLARE_TEXT_MODEL`, `OPENAI_MODEL` | no | Override default models. |

## CI/CD and deployment

Every push and pull request runs [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml):

| Job | When | What |
|---|---|---|
| Backend | always | `ruff` lint + `pytest` |
| Frontend | always | ESLint, TypeScript check, `next build` |
| Deploy · preview | pull requests | Optional CLI deploy (only with a `VERCEL_TOKEN` secret) |
| Deploy · production | push to `main` | Optional CLI deploy after tests pass (only with a `VERCEL_TOKEN` secret) |

**Deploying.** Vercel's GitHub integration deploys automatically: every push to `main` goes to production, and every
pull request gets a preview URL. The workflow above runs the tests on the same pushes, so a red ❌ on GitHub tells you
something is broken. The workflow can also deploy by itself through the Vercel CLI (the deploy jobs), but only if
you add a `VERCEL_TOKEN` secret. Without it those jobs are skipped, so nothing deploys twice.

### One-time setup
1. **Database:** create a free project on [neon.tech](https://neon.tech) and copy the *pooled* connection string.
2. **Vercel project:** on [vercel.com](https://vercel.com) → *Add New → Project* → import `borhan008/yt-analyzer`
   from GitHub. Keep the detected framework, **Next.js**: Vercel also builds `api/index.py` as a Python function automatically.
3. **Environment variables** (Vercel → *Settings → Environment Variables*, Production): `APP_ENV=production`,
   `DATABASE_URL`, `JWT_SECRET`, `ENCRYPTION_KEY`, `CRON_SECRET` (see the table above).
4. Push to `main`. Vercel deploys it; open `/api/health` on your site. It shows `{"ok": true}`, or names the
   setting that is still missing.

**Optional:** to deploy from the workflow instead (deploys only when tests pass), add the GitHub secrets
`VERCEL_TOKEN`, `VERCEL_ORG_ID` and `VERCEL_PROJECT_ID` (from `npx vercel link` → `.vercel/project.json`), and turn
off Vercel's Git deploys so the same commit isn't deployed twice.

## API reference
Interactive docs at `/api/docs`. Main endpoints:

| Method | Path | Description |
|---|---|---|
| POST | `/api/auth/register` · `/api/auth/login` · `/api/auth/logout` | Account & session |
| GET | `/api/auth/me` | Current user |
| GET / POST | `/api/keys` | List (masked) / add encrypted key |
| PATCH / DELETE | `/api/keys/{id}` | Update label, priority, limit, enabled, models / delete |
| POST | `/api/keys/{id}/test` | Make one small real call to check the key (each model on AI keys) |
| GET | `/api/keys/{id}/models` | Models this key can use, from the provider |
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
    providers.py          Gemini / Groq / OpenRouter / Cloudflare Workers AI / OpenAI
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

## Future roadmap

Both planned days are done (see [docs/PLAN.md](docs/PLAN.md)). The next big step is going from *"tells you what to
make"* to *"helps make and publish it"*.

| Increment | What it adds | Possible free / low-cost tools |
|---|---|---|
| 🎬 **Video generator** | Turn a saved script into a draft video: scenes from the script's `[B-ROLL]` notes, generated images or stock clips, captions, and the voiceover on top | FLUX images + Ken-Burns motion, open text-to-video models, stock footage APIs, FFmpeg |
| 🎙️ **Voice generator** | Read the script aloud in a chosen voice and language (including Bangla), with natural pauses | Open TTS models (e.g. Piper, Kokoro), provider TTS APIs on the user's own keys |
| ⬆️ **Automatic YouTube upload** | Upload the finished video with the generated title, description, tags and thumbnail; schedule it for the channel's best weekday | YouTube Data API `videos.insert` with OAuth (the user signs in with Google) |
| 🤖 **Weekly autopilot** | The whole pipeline on a schedule, with the creator approving at each step (below) | Vercel Cron / a background worker + everything above |

### Autopilot pipeline

```mermaid
flowchart LR
  A["🔎 Weekly finder<br/>new outliers in the niche"] --> B["🧪 Research & select<br/>check facts, score ideas,<br/>pick the best N"]
  B --> C["✍️ Generate script<br/>titles, script,<br/>description, tags"]
  C --> D["🎙️ Voice generator<br/>voiceover"]
  D --> E["🎬 Video generator<br/>scenes, captions, music"]
  E --> F["🖼️ Thumbnail<br/>image + text"]
  F --> G{"👤 Creator review<br/>approve / edit"}
  G -->|"approved"| H["⬆️ Upload to YouTube<br/>scheduled for best day"]
  G -->|"changes"| C
  H --> I["📈 Track performance<br/>feeds next week's finder"]
  I --> A
```

**Design rules for the autopilot**
- **The creator stays in control.** Nothing is published without approval, because a channel's reputation is on the line.
- **Same fallback idea everywhere.** Voice, video and image providers get the same key → model → next key fallback as text.
- **Long jobs run in the background.** Video rendering doesn't fit a 60 s serverless call, so it needs a job queue
  and a worker, with progress shown in the UI.
- **Respect YouTube's rules.** Uploads use official OAuth and follow YouTube's policies on AI-generated content
  (disclosure labels where required).

**Smaller ideas:** streaming script generation, posting the daily post to Telegram / X, tracking each video's
performance after upload, team accounts, and a Bangla-first UI.

## Limitations
- The YouTube Data API free quota is 10,000 units/day per key; one channel sync costs about 3 units.
- Only the latest 50 videos per channel are analyzed (15 without a key).
- Keyless mode reads public YouTube pages, which can change or be blocked from cloud IPs (e.g. Vercel). It's a fallback, not a replacement for a key.
- With an API key, "Shorts" are detected as videos ≤ 60 s (the API doesn't flag Shorts directly); without a key, from the feed's `/shorts/` link.
- Boom score is a heuristic: it shows what *already* worked, not a guarantee.
- Vercel Hobby cron runs at most once per day, which is enough for the daily post. One cron run handles up to 20 users.
- AI quality depends on the model behind the user's keys; the boom score on ideas is the model's estimate, not a prediction.
- Images from keyed providers are stored in the database as data URLs. Fine at this size; object storage would be better at scale.
