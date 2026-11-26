---
name: sub-agent
description: Multi-agent orchestration guide across Claude, Codex (GPT), and Antigravity (Gemini) — when to delegate, model/tier roster, how to call (native subagent, T3 delegate_task, ai_call.py), and parallel safety caps. Use when asked "sub-agent", "서브에이전트", "병렬로 해줘", "나눠서 해줘", "누구한테 맡겨", "모델 골라 줘", or when spawning subagents, cross-vendor reviews, or AI batches. Not for solo tasks or general Q&A.
---

# sub-agent

The active model is the **conductor**. Default: **do it yourself.** Delegate only when one holds:
- **Parallel:** independent pieces, several minutes each, touching disjoint files
- **Context:** wide file sweeps or long inputs that would flood main context
- **Independence:** cross-vendor review or audit (reviewer ≠ author's vendor)
- **Volume:** same judgment × dozens+ items → `ai_call.py` batch
- **Capability / quota:** >100K input or multimodal (Gemini), or current quota is nearly out

## 1. Model & role roster
Accounts: Claude Max(5x) · Google AI Pro ×2 · ChatGPT Plus (pending).
Cost & keys: subscriptions and hard-capped credits only (never card-billed APIs unless asked); never put API keys in global env vars (keep in project `.env`).

| Role | 1st choice | Escalate | Quota fallback | Notes |
|---|---|---|---|---|
| Orchestrate, design, final approval | Claude `opus` (main) | `fable` (1–3/wk) | Gemini `neon` | Conductor |
| Implement, write docs | Claude `sonnet` | `opus` | Codex Sol | Independent modules |
| Explore, classify, extract (≤100K) | Claude `haiku` | `sonnet` | Gemini `3.8-flash` | Multi-file sweeps |
| Long input (>100K), PDF/video/audio, research | Gemini `neon` | `carbon` | Pro B `neon` | Multimodal / huge context |
| Fast UI build from a clear spec | Gemini `hydrogen` | `neon` | `sonnet` | Concrete spec required |
| Design / security cross-audit | Gemini `carbon` | — | Codex Astra | Before brief/flow lock, auth/sec |
| Code review (different vendor) | Codex Sol | Codex Astra (critical) | Gemini `neon` | Compress diff/summary ≤30K |
| Screenshots, UI/GUI checks | Codex Terra | `neon` | `sonnet` | Visual inspection |
| Bulk repeat judgment | `ai_call.py` low (`3.8-flash`→`luna`→`haiku`) | mid tier | — | Same judgment ×many |
| Deterministic work (parse, convert, aggregate) | Plain Python | — | — | Always before AI |

- **Slugs:** Claude (`haiku`, `sonnet`, `opus`, `fable`; Antigravity also has Claude/Argon on Google quota) · Gemini via `agy --model` (never `gemini` CLI): `gemini-3.8-flash-{low,medium,high}` (5h reset), `gemini-4-{hydrogen,neon,carbon}-*` (exhaust Pro A before Pro B) · Codex (`codex exec -m`): `gpt-6-luna`, `gpt-5.6-terra` (confirm Sol/Astra/Terra 6.1 after Plus activates).
- **Rules:** escalate stepwise (`sonnet`→`opus`→`fable`, never open with `fable`/Astra); reviewer ≠ author's vendor; compress GPT input ≤30K; route >100K to Gemini.

## 2. How to call
- **Same harness:** native subagent tool — Claude `Agent` (`haiku` | `sonnet` | `opus`), Antigravity `invoke_subagent` (`inherit` | `flash_lite` | `flash` | `pro`), Codex `spawn_agent`.
- **Other provider / worktree:** T3 `delegate_task` (`orchestrator_capabilities` once per thread first).
- **Batch:** `python %USERPROFILE%\skills-hub\agent-flow\templates\ai_call.py batch --tier low ...` (`--dry-run` first for large runs).
- **No delegation tool available:** do it yourself; never fail.

## 3. Parallel & safety rules
- **Concurrency caps:** read-only explore **5** · file edits **3** · Codex **2** · Antigravity **2** (`deep-research` fact extraction: **3**) · `ai_call.py` batch **3** · **all providers combined ≤ 6**.
- **File ownership:** commit before parallel edits (`worktree` drops uncommitted changes). One owner per file; shared files (`package.json`, configs, lockfiles) are conductor-only.
- **No nesting:** subagents/children never spawn further agents (depth = 1).
- **Self-contained brief:** children have zero thread history—never say "see above." Include: goal, input paths, allowed/forbidden files, output path & format, done criterion, report limit (≤15 lines).
- **Quota, notice & cleanup:** state in one line who got what and why (and notify before launching 4+ agents). On 429, stop parallelizing and fall back sequentially or to another vendor. Cancel unneeded children; wait for completion notices instead of polling. Spot-check 1–2 key claims before accepting.
