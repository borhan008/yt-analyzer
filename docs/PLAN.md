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

## Day 2: AI features + polish ✅
Goal: the AI features that make it more than a dashboard, then ship.

| # | Task | Details | Est. |
|---|---|---|---|
| 1 | `ai.py` service | Prompt templates, JSON output parsing + repair, uses `run_with_fallback(…, "text")` | 45m |
| 2 | AI channel analysis | Summary of a channel: content pillars, title patterns, what to copy. Cached in DB | 45m |
| 3 | Compare page | My channel vs competitors: topic gaps, format gaps, posting gaps | 45m |
| 4 | Video ideas | 10 ideas: title, hook, thumbnail concept, boom score + why, based on outliers. Save / dismiss | 1h |
| 5 | Weekly plan | Choose how many videos, pick from AI suggestions, generate scripts, track progress. Full spec below | 2h |
| 6 | Image providers | Pollinations (no key) → Cloudflare Workers AI FLUX → Hugging Face, with fallback. No watermark | 45m |
| 7 | Image studio page | Prompt → image, download, history | 30m |
| 8 | Daily post | `/api/cron/daily-post` protected by `CRON_SECRET`; Vercel Cron once a day; post text + image per user; history page | 1h |
| 9 | Polish | Loading skeletons, toasts, mobile check, empty states, favicon/OG image | 45m |
| 10 | Ship | Screenshots in README, finish AI-USAGE, deploy, test on production | 30m |

**Day 2 result:** all 9 build tasks done and committed one feature per commit; 59 backend tests. Deploying and
screenshots are left for the student (they deploy themselves).

**Added after Day 2 (student request):** several models per AI key, editable on the keys page. The router
tries each model of a key in order, then moves to the next key. Commits: `feat(keys): support multiple models
per AI key…` and `feat(ui): edit keys and their model lists…`.

**Change from the original plan:** anonymous Pollinations images carry a small logo. Found while testing, so
Cloudflare / Hugging Face / Pollinations-with-token are the clean options, and keyless images are labelled.

### Weekly plan: detailed spec
_Requested by the student on Day 1, after the first version of the plan._

**User flow**
1. **Set up the week:** the user picks **how many videos** they want this week (e.g. 1–7).
2. **Get suggestions:** the AI suggests more candidates than needed, grouped by type:
   - 🔥 **Booming**: based on outlier videos from tracked channels (shows the source video and boom score);
   - ✨ **Something new**: fresh angles or topics nobody in the niche has covered yet;
   - 🎯 **For your channel**: fits the user's own channel and past hits.
   Each suggestion has a title, hook, why it could work and a boom score.
3. **Mark the ones they want:** the user selects ideas (exactly the chosen count, or fewer) and can regenerate suggestions.
4. **Script options:** before generating, the user sets **video length** (e.g. Short ≤60 s, 5, 8–10, 15+ min) and
   other options: tone (educational / storytelling / funny / calm), language, target audience, and
   extras (intro hook, B-roll notes, call to action).
5. **Generate:** one click generates a **full script** for each marked idea (through the AI fallback router),
   plus title options, a thumbnail concept and a description. Everything is **saved**.
6. **Visit later:** the weekly plan page lists the week's videos; each opens a page with its saved script
   (copy / regenerate).
7. **Mark done:** each video has a status: *planned → scripted → done*. The user ticks videos off as they publish them.
8. **Progress:** a progress bar for the week (e.g. "3 / 5 done"), plus a history of past weeks with their completion rate.

**API (planned)**
- `POST /api/weekly/suggestions` `{count}` → grouped suggestions
- `POST /api/weekly` `{week_start, count, selected_ideas, script_options}` → creates the plan, generates scripts
- `GET /api/weekly` (current + past weeks) · `GET /api/weekly/{id}`
- `PATCH /api/weekly/items/{id}` `{status}` · `POST /api/weekly/items/{id}/regenerate`

**Pages:** `/weekly` (current week + progress + history) · `/weekly/new` (count → suggestions → options → generate) · `/weekly/items/[id]` (script view)

**Done when:** a user can create a week with N videos from AI suggestions, generate and reopen saved scripts,
mark videos done, and see the week's progress update.

### Day 2 data model additions
- `Idea(id, user_id, title, hook, thumbnail_concept, boom_score, reason, kind: booming|new|for_you, source_video_id, status, created_at)`
- `WeeklyPlan(id, user_id, week_start, target_count, script_options JSON, created_at)`
- `WeeklyItem(id, plan_id, idea_id, position, title, script TEXT, title_options JSON, thumbnail_concept, description, length, status: planned|scripted|done, done_at)`
- `Post(id, user_id, date, text, image_url, provider, created_at)`
- `AnalysisCache(channel_id, kind, content JSON, created_at)`

## Next increments (requested by the student)
Video generator → voice generator → automatic YouTube upload → weekly autopilot
(finder → research & select → script → voice → video → creator review → upload). Details and a diagram are in the
README's *Future roadmap*.

## Risks

| Risk | Mitigation |
|---|---|
| Free AI keys hit limits during demo | Multiple keys + fallback; per-key daily limits; cache AI results |
| LLM returns broken JSON | JSON mode where supported, strict prompt, parse-and-repair, retry on next key |
| YouTube quota | ~3 units per sync; only resync on demand; keyless fallback when quota is used up |
| Serverless timeout | Keep each AI call to one request; 60 s max duration |
| Leaked master key | Only in Vercel env vars; never in git; documented in README |
