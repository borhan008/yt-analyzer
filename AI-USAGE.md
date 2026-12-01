# AI usage

yt-analyzer is built by **brhn**. AI tools were used during development, and this file records **which AI tools were used, for what, and how the output
was checked**.

## Tools used

| Tool | Used for |
|---|---|
| **Claude Code** (Anthropic, Claude Opus model) | Planning (as senior PM), writing most of the code, tests, docs and CI/CD, debugging with me against real APIs and the live site |
| **Playwright** (driven by Claude Code) | Recording the demo video and README screenshots from the real app |
| **Me** (brhn) | Product idea, requirements, decisions, reviewing and testing, final say on everything |

## The product inside uses AI too
yt-analyzer itself calls LLMs (Gemini, Groq, OpenRouter, Cloudflare Workers AI, OpenAI) with the user's own keys. This is
the AI engineering inside the product:
- **Provider abstraction**: one `generate_text()` function for five providers ([`backend/services/providers.py`](backend/services/providers.py)).
- **Reliability**: an auto-fallback router that handles rate limits, quotas, invalid keys and outages ([`backend/services/router.py`](backend/services/router.py)).
- **Cost control**: deterministic analytics (medians, outliers) are done in Python; the LLM only gets the
  summarized numbers, which keeps prompts small.
- **Grounding**: the LLM gets facts computed in Python (real titles, medians, boom scores) and must answer in JSON;
  broken JSON is repaired or sent to the next model.
- **Several models per key**: a strong model first, a lighter one as backup, tried before the next key.
- **Security**: user keys encrypted per user, never returned to the client.

## How AI was used, step by step

### Day 1
| Step | What I asked the AI | What it produced | What I checked / changed |
|---|---|---|---|
| 1. Idea | Help find an AI project like our YouTube video analyzer that can run on Vercel | Asked if Vercel runs FastAPI; got the limits (bundle size, timeouts) and project ideas | Chose the YouTube growth studio idea myself and described the features I wanted |
| 2. Plan | Act as a senior product manager; split the work into two days | Feature list, stack, Day 1 / Day 2 tasks ([docs/PLAN.md](docs/PLAN.md)) | Approved the plan; asked for CI/CD and one commit per feature |
| 3. Backend | Build auth, encrypted key vault, fallback router, YouTube client, analytics | FastAPI code under `backend/` | Reviewed the encryption design; ran 25 tests, all passing |
| 4. Frontend | A professional-looking UI | Landing, auth pages, dashboard, channels, keys pages | Checked in the browser, desktop and mobile |
| 5. CI/CD | Deploy easily through a workflow | GitHub Actions: lint, test, build, Vercel preview + production | Added Vercel secrets |
| 6. Docs | README and this file | README.md, AI-USAGE.md | Filled in my name and the demo link |
| 7. Optional key | I asked: is the YouTube API key really needed? Make it optional | Keyless fallback using YouTube's public RSS feed + channel page, with a *Limited data* label and tests | Added a real channel with no key in the browser; the AI's first version took the wrong channel ID from the page (it grabbed a related channel), so it was fixed to use the canonical link. Also fixed uploads/week, which was underestimated with only 15 videos |
| 8. Weekly plan spec | I described how the weekly plan should work (see prompt below) | A detailed spec in [docs/PLAN.md](docs/PLAN.md#weekly-plan-detailed-spec): user flow, API, pages, data model | My own feature idea; the AI only turned it into a spec. To be built on Day 2 |

### Day 2
| Step | What I asked the AI | What it produced | What I checked / changed |
|---|---|---|---|
| 1. AI service | Start the Day 2 plan | `ai.py`: grounded prompts, JSON parsing/repair; invalid JSON falls back to the next provider | Tests with a fake LLM (no real keys needed) |
| 2. Analysis & compare | (from plan) | Channel AI card, Compare page with topic gaps + quick wins, cached results | Pages checked in the browser |
| 3. Video ideas | (from plan + my weekly-plan spec) | Booming / new / for-you ideas with boom score, save/dismiss | Prompt includes real outlier titles (tested) |
| 4. Weekly plan | My spec: choose count, suggestions, mark, script options, save, mark done, progress | Wizard (count → pick → options → generate), saved scripts page, progress ring, history | Clicked through in the browser: marking done updated progress 33% → 67%; script page renders headings and B-roll notes |
| 5. Images | (from plan) | Cloudflare → Hugging Face → Pollinations fallback + keyless | **The AI's earlier claim was wrong:** a real test showed anonymous Pollinations adds a logo. We documented it, label it in the UI, and recommend free keys for clean images |
| 6. Daily post | (from plan) | Post + image, once per day, Vercel Cron endpoint protected by `CRON_SECRET` | Tests for "one post per day" and cron auth |
| 7. Polish | n/a | Fixed wrapping buttons, hid "0 lifetime views" for keyless channels | Found during the browser check |
| 8. Models per key | *"key added but there should be something to add model, even multiple model in one api, edit them"* (my request after adding a real key) | `models` list on each key, per-model fallback inside a key before the next key, model list from the provider, per-model test, edit panel on the keys page | 8 new tests (69 total); added, reordered and saved models in the browser; a rejected key stops after the first model |
| 9. README, demo & roadmap | I asked for a GitHub README covering the problem, how I built it, why it's better, what we used, a demo video that plays in the README, diagrams of how it works and how it makes creators faster, and my future increments (video generator, voice generator, auto-upload, weekly autopilot) | Demo recorded from the real app with Playwright (GIF in the README + MP4), 9 screenshots, 6 Mermaid diagrams, speed table, comparison table, roadmap with an autopilot pipeline | Checked every frame and screenshot; speed numbers are from the real-key run, and the manual times are labelled as estimates |
| 10. Cloudflare text models | *"why didn't you add something for cloudflare text llm api?"* (I noticed Cloudflare was only used for images) | `cloudflare_ai` text provider (now on Workers AI's main `/ai/run` endpoint, with the OpenAI-compatible one as fallback), `ACCOUNT_ID:API_TOKEN` key, Llama 3.3 70B by default, model list from Cloudflare, works with several models per key and the fallback router | 5 new tests with a faked HTTP layer (77 total) |
| 11. Cloudflare fields, 403 help, free-key tips | My Cloudflare key showed *"invalid: HTTP 403: key rejected"*; I asked for separate Account ID and token fields, and for the weekly plan to suggest fewer, shorter videos because of free API limits | Two inputs for Cloudflare keys; on a rejected key the test asks Cloudflare's token-verify API and explains the cause (wrong/swapped Account ID, Global API Key instead of a token, or no Workers AI permission); weekly wizard marks 1–3 videos and Short/5 min as free-key friendly, defaults to 5 min, and estimates the words to generate with a warning when heavy | 6 new tests (83 total); checked both screens in the browser, and a fake token against the real Cloudflare API returned the right explanation |
| 12. Edit keys | *"you should give edit access of ai key and others"* | Every key (AI, YouTube, image) gets an **Edit** panel: replace the key (blank = keep it), plus label, priority, limit and models. For Cloudflare the non-secret Account ID is shown and can be fixed on its own while keeping the token. A new key resets the status until it is tested; the saved key is still never shown | 4 new tests (89 total); edited a Cloudflare Account ID in the browser and checked the token was kept |
| 13. Live site crash | *"when i click on create account it shows Unexpected token '<', "<!DOCTYPE "... is not valid JSON"* (on Vercel) | Found that every `/api/*` URL returned Vercel's HTML 500 page while normal pages worked, so the Python function was crashing at startup. Now missing settings (`DATABASE_URL`, `JWT_SECRET`, `ENCRYPTION_KEY`) or a bad database are reported as JSON by `/api/health` and every API call, with passwords redacted; the frontend explains HTML responses instead of a parse error | 2 tests that start the app in a fake Vercel environment (missing vars, bad DB URL); after I set the variables, `/api/health` on the live site returned `{"ok": true}` |
| 14. Deploy from GitHub | *"i'll deploy by github"* | Removed `git.deploymentEnabled: false` from `vercel.json`, so Vercel's GitHub integration deploys every push to `main`; the workflow keeps running the tests (its own deploy jobs only run with a `VERCEL_TOKEN` secret) | Watched the live site switch to the new build after a push |
| 15. Cloudflare debugging | My key kept failing: first *"403: key rejected"*, then *"token is valid, but no Workers AI access"*, then *"Workers AI works… on a test call"* | Each round added a check: token verify → which accounts the token belongs to (catches a Zone ID) → token linked to no account (Account Resources) → a tiny Workers AI call → Cloudflare's own error text. That showed the key was fine and only one model call failed, so generation moved to the main `/ai/run` endpoint and a single failing model no longer marks the key invalid. I also asked whether my token permissions (Workers AI Read + Edit) were right | 11 new Cloudflare tests (94 total) with faked Cloudflare answers; parsing checked against Cloudflare's real error format; **my key now works** |
| 16. README: problems & AI | *"update github, write how we tackle problem, also about ai usage"* | README sections *How we tackled the problems* (10 real problems: how found, how solved, proof) and *How AI was used* (who did what + workflow diagram); this file updated | Read through against the commit history |
| 17. Logged-in redirects | *"if someone is logged in he can still visit the login page… it should show Dashboard. so handle this carefully"* | Next.js middleware: logged-in users go from `/login` / `/register` to `/dashboard`, logged-out users go from app pages to `/login?next=…` and back after login (same-site paths only, so no open redirect). The landing page shows **Dashboard** for logged-in visitors. To avoid a redirect loop with a stale cookie, the API deletes a session cookie it can't accept, and the app only sends users to login on a real 401 (other errors show *Try again*) | 2 new tests (96 total); checked logged-in, logged-out and stale-cookie flows with curl and in the browser: a stale cookie lands on the login page once and stays there |
| 18. Credit | *"write built by brhn rather than AI Engineering course, no need to mention this anywhere"* | README, AI-USAGE, PLAN, code comments and the landing page footer now say *Built by brhn*; the course is no longer mentioned | Searched the whole repo for leftovers |

**Real-key test (end of Day 2):** after adding my Groq key, every AI feature was run against the real API: channel analysis, compare, video ideas, weekly suggestions + a 5-minute script (811 words), and the daily post. Each answered in 3-6 s and quoted real titles and numbers from my channels. Two bugs surfaced and were fixed: Groq's model list included text-to-speech models, and a free-tier `429` on `gpt-oss-120b` blocked the key. Adding `gpt-oss-20b` as a second model on the same key is the fix, and changing a key's models now clears its cooldown so the new model is tried at once.

## Example prompts
> "Users add YouTube channels, analyze them and their videos, suggest videos, add their own channel and relate it
> to others, what can boom, weekly video list, video idea suggestions, a daily post with an image. API key
> management with limits; if one doesn't work, automatically move to the next. Login and registration. Keys must
> be encrypted so nobody can see them. Professional frontend. Name it yt-analyzer."

> "Make CI/CD so it can be deployed easily with a workflow. Commit each feature."

> "In the weekly plan he can set how many videos he wants; you suggest something new, something booming; he can
> mark them, then generate scripts (also ask the video length and other things). When he clicks generate, generate
> it and save it so he can visit it later. He can mark which video he's done. The weekly plan's progress should be
> shown too."

## Decisions where I disagreed or the AI pushed back
- **Watermark removal:** I first asked to remove watermarks from generated images. The AI suggested using free image
  models that don't add watermarks at all (Pollinations / Cloudflare FLUX / Hugging Face) instead of stripping
  them, which avoids terms-of-service and provenance problems. I agreed.
- **"Nobody can see the key":** the AI explained that the server must be able to decrypt keys to run the
  daily post, so true "zero-knowledge" storage isn't possible here. We chose per-user encryption + never
  returning keys, and documented the limitation in the README.

- **Image watermarks (correction):** the AI first said Pollinations images have no watermark. When it actually fetched
  one, the image had a small logo. It corrected itself, and we built clean options (Cloudflare, Hugging Face,
  Pollinations token) plus a clearly labelled keyless fallback.
- **YouTube key optional:** the AI first said the key was required. When I questioned it, it laid out a keyless option
  (less data, may be blocked on cloud servers) and suggested keeping the key as the recommended path with the
  keyless mode as an automatic fallback. That's what we built.

## How I verified AI-generated code
- **Automated tests** (94, all passing): `pytest` covers auth, encryption (including that one user can't decrypt another's key),
  the fallback router (rate limit → next key, invalid key, daily limit, all-failed) and analytics.
- **CI**: every push runs lint, type check, tests and a production build.
- **Manual testing**: registered, added keys and channels, checked the analytics against YouTube.
- **Real keys**: every AI feature was run with my Groq key; my Cloudflare key was debugged until it worked.
- **The live site**: checked `/api/health` and the auth endpoints on Vercel after each deploy (read-only, no test accounts created).
- **Browser checks**: each UI change was clicked through in a real browser (keys editor, weekly wizard, Cloudflare fields)
  with throwaway local test accounts that were deleted afterwards.
- **Code review**: read through the security code (`backend/security.py`) and the router line by line.

## What I learned
- How to make several free LLM APIs act like one reliable API (fallback, cooldowns, quotas).
- How to store secrets safely (encryption at rest, key derivation, never echoing secrets).
- Deploying a Next.js + FastAPI app on Vercel serverless with a CI/CD gate.
- Serverless apps should never crash on bad config: report the problem in JSON so it can be fixed from the browser.
- When an API says "rejected", read its real error body; a good error message saves hours (the Cloudflare 403 story).
- AI is a fast pair programmer, but its claims need checking against reality: real API calls, the browser, the live site.
