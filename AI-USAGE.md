# AI usage

This project was built for an AI Engineering course where using AI tools is allowed, as long as it's disclosed
and the work is committed to GitHub. This file records **which AI tools were used, for what, and how the output
was checked**.

## Tools used

| Tool | Used for |
|---|---|
| **Claude Code** (Anthropic, Claude Opus model) | Planning, scaffolding, writing most of the code, tests, docs and CI/CD |
| **Me** (student) | Product idea, requirements, decisions, reviewing and testing, final say on everything |

## The product inside uses AI too
yt-analyzer itself calls LLMs (Gemini, Groq, OpenRouter, OpenAI) with the user's own keys. This is
the "AI engineering" part of the project:
- **Provider abstraction**: one `generate_text()` function for four providers ([`backend/services/providers.py`](backend/services/providers.py)).
- **Reliability**: an auto-fallback router that handles rate limits, quotas, invalid keys and outages ([`backend/services/router.py`](backend/services/router.py)).
- **Cost control**: deterministic analytics (medians, outliers) are done in Python; the LLM only gets the
  summarized numbers, which keeps prompts small.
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
| 6. Docs | README and this file | README.md, AI-USAGE.md | Filled in my name, course and demo link |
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
| 10. Cloudflare text models | *"why didn't you add something for cloudflare text llm api?"* (I noticed Cloudflare was only used for images) | `cloudflare_ai` text provider: Workers AI's OpenAI-compatible chat endpoint, `ACCOUNT_ID:API_TOKEN` key, Llama 3.3 70B by default, model list from Cloudflare, works with several models per key and the fallback router | 5 new tests with a faked HTTP layer (77 total) |
| 11. Cloudflare fields, 403 help, free-key tips | My Cloudflare key showed *"invalid: HTTP 403: key rejected"*; I asked for separate Account ID and token fields, and for the weekly plan to suggest fewer, shorter videos because of free API limits | Two inputs for Cloudflare keys; on a rejected key the test asks Cloudflare's token-verify API and explains the cause (wrong/swapped Account ID, Global API Key instead of a token, or no Workers AI permission); weekly wizard marks 1–3 videos and Short/5 min as free-key friendly, defaults to 5 min, and estimates the words to generate with a warning when heavy | 6 new tests (83 total); checked both screens in the browser, and a fake token against the real Cloudflare API returned the right explanation |
| 12. Edit keys | *"you should give edit access of ai key and others"* | Every key (AI, YouTube, image) gets an **Edit** panel: replace the key (blank = keep it), plus label, priority, limit and models. For Cloudflare the non-secret Account ID is shown and can be fixed on its own while keeping the token. A new key resets the status until it is tested; the saved key is still never shown | 4 new tests (89 total); edited a Cloudflare Account ID in the browser and checked the token was kept |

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
- **Automated tests**: `pytest` covers auth, encryption (including that one user can't decrypt another's key),
  the fallback router (rate limit → next key, invalid key, daily limit, all-failed) and analytics.
- **CI**: every push runs lint, type check, tests and a production build.
- **Manual testing**: registered, added keys and channels, checked the analytics against YouTube.
- **Code review**: read through the security code (`backend/security.py`) and the router line by line.

## What I learned
- How to make several free LLM APIs act like one reliable API (fallback, cooldowns, quotas).
- How to store secrets safely (encryption at rest, key derivation, never echoing secrets).
- Deploying a Next.js + FastAPI app on Vercel serverless with a CI/CD gate.
