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
_To be filled in tomorrow: AI ideas, weekly plan, daily post, image studio._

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
