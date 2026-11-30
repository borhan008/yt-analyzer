# yt-analyzer: product plan

## Vision
Help small YouTube creators decide **what to make next** using real data from their own channel and their
competitors, at zero cost, using free AI keys that fall back automatically.

## Target user
A creator with 0–100K subscribers who posts weekly, follows a few bigger channels in their niche, and has no
analyst or budget.

## Success criteria (for the course demo)
- A new user can register, add keys and channels, and see real analytics in under 3 minutes.
- When one AI key is rate-limited, requests continue on the next key with no user action.
- API keys are never readable from the UI, the API or the database.
- Every push is tested; `main` deploys automatically.

## Scope

| Must have | Should have | Won't have (now) |
|---|---|---|
| Auth, encrypted key vault, fallback router | Compare page, image studio | Publishing to YouTube (API doesn't allow community posts) |
| Channel tracking + analytics + boom score | Daily post history | Watermark removal (we use models without watermarks instead) |
| AI video ideas, weekly plan, daily post | Telegram notifications | Running models locally (too large for serverless) |

---

## Day 1: foundation ✅
Goal: a user can sign up, add keys and channels, and see real stats.

| # | Task | Commit |
|---|---|---|
| 1 | Scaffold Next.js + Tailwind | `chore: scaffold Next.js 15 app with Tailwind` |
| 2 | Config, DB models, bcrypt, per-user encryption | `feat(backend): add config, database models…` |
| 3 | Provider clients, fallback router, YouTube client, analytics | `feat(backend): add AI provider clients…` |
| 4 | Auth endpoints | `feat(auth): …` |
| 5 | Key vault endpoints | `feat(keys): …` |
| 6 | Channels + dashboard API | `feat(channels): …` |
| 7 | Backend tests (25) | `test: …` |
| 8 | Design system + API client + Vercel routing | `feat(ui): add design system…` |
| 9 | Landing, login, register | `feat(ui): …` |
| 10 | App shell, keys page, channels pages, dashboard | `feat(ui): …` |
| 11 | CI/CD pipeline | `ci: …` |
| 12 | README, AI-USAGE, this plan | `docs: …` |
| 13 | YouTube key optional: keyless RSS/page fallback + *Limited data* badge | `feat(channels): make YouTube API key optional…` |

## Day 2: AI features + polish 🔜
Goal: the AI features that make it more than a dashboard, then ship.

| # | Task | Details | Est. |
|---|---|---|---|
| 1 | `ai.py` service | Prompt templates, JSON output parsing + repair, uses `run_with_fallback(…, "text")` | 45m |
| 2 | AI channel analysis | Summary of a channel: content pillars, title patterns, what to copy. Cached in DB | 45m |
| 3 | Compare page | My channel vs competitors: topic gaps, format gaps, posting gaps | 45m |
| 4 | Video ideas | 10 ideas: title, hook, thumbnail concept, boom score + why, based on outliers. Save / dismiss | 1h |
| 5 | Weekly plan | 7 items Mon–Sun from ideas; regenerate all or swap one | 45m |
| 6 | Image providers | Pollinations (no key) → Cloudflare Workers AI FLUX → Hugging Face, with fallback. No watermark | 45m |
| 7 | Image studio page | Prompt → image, download, history | 30m |
| 8 | Daily post | `/api/cron/daily-post` protected by `CRON_SECRET`; Vercel Cron once a day; post text + image per user; history page | 1h |
| 9 | Polish | Loading skeletons, toasts, mobile check, empty states, favicon/OG image | 45m |
| 10 | Ship | Screenshots in README, finish AI-USAGE, deploy, test on production | 30m |

### Day 2 data model additions
- `Idea(id, user_id, title, hook, thumbnail_concept, boom_score, reason, status, created_at)`
- `WeeklyPlan(id, user_id, week_start, items JSON)`
- `Post(id, user_id, date, text, image_url, provider, created_at)`
- `AnalysisCache(channel_id, kind, content JSON, created_at)`

## Risks

| Risk | Mitigation |
|---|---|
| Free AI keys hit limits during demo | Multiple keys + fallback; per-key daily limits; cache AI results |
| LLM returns broken JSON | JSON mode where supported, strict prompt, parse-and-repair, retry on next key |
| YouTube quota | ~3 units per sync; only resync on demand; keyless fallback when quota is used up |
| Serverless timeout | Keep each AI call to one request; 60 s max duration |
| Leaked master key | Only in Vercel env vars; never in git; documented in README |
