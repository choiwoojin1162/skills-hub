---
name: sub-agent
description: Multi-agent orchestration guide across Claude Max, Google AI Pro, and ChatGPT Plus — when to delegate, quota-balanced model roster, Fan-out/Fan-in integration, anti-overkill review caps, and parallel safety rules. Use when asked "sub-agent", "서브에이전트", "병렬로 해줘", "나눠서 해줘", "누구한테 맡겨", "모델 골라 줘", or when spawning subagents, cross-vendor reviews, or AI batches. Not for solo tasks, general Q&A, or deep-research (dr.py already parallelizes internally).
---

# sub-agent

The active model is the **conductor**. Do small solo tasks directly (1–2 file edits, tightly sequential steps, shared config/schema edits). Delegate or parallelize when any holds:
- **Modular plan:** `docs/brief.md` splits work into independent modules (Fan-out cheap/mid → Fan-in strong model)
- **Disjoint parallel work:** 2+ independent tasks whose **writes** do not collide (reading the same source files/docs together is always fine)
- **Context isolation:** wide repo sweeps or >100K/multimodal inputs
- **Independent review:** high-impact logic/security/design check that code tests cannot verify alone
- **Volume:** same judgment × dozens+ items → `ai_call.py` batch

*Do not spawn subagents for `deep-research` — `dr.py` already runs NotebookLM and extraction in parallel internally.*

## 1. Account-balanced model roster
Accounts: **Claude Max (5x, primary)** · **Google AI Pro ×1 ($20 tier)** · **ChatGPT Plus ×1 ($20 tier)**.
Cost rule: **already-paid monthly subscription quotas only** (never billed AI APIs unless explicitly asked); never put API keys in global env vars.

| Role | 1st choice | Escalate | Quota fallback | Notes |
|---|---|---|---|---|
| Design, shared contracts, Fan-in synthesis | Claude `Opus` (main) | `Fable` (rare) | Gemini `Neon` | Conductor |
| Parallel module coding, docs | Claude `Sonnet` | `Opus` | Codex `Sol` | Spread across vendors |
| Repo explore, classify, extract (≤100K) | Claude `Haiku` | `Sonnet` | Gemini `Flash` | Fast low-cost sweeps |
| >100K input, PDF/video/audio, research | Gemini `Neon` | `Carbon` | Claude `Sonnet` (chunked) | Save Pro quota for this |
| Fast UI build from clear spec | Gemini `Hydrogen` | `Neon` | Claude `Sonnet` | Concrete spec required |
| Cross-vendor code review (non-trivial only) | Codex `Sol` | `Astra` (critical only) | Gemini `Neon` | Compress diff ≤30K |
| Design / security cross-audit | Gemini `Carbon` | — | Codex `Astra` | High-risk changes only |
| Screenshots, UI/GUI visual check | Codex `Terra` | `Neon` | Claude `Sonnet` | Visual inspection |
| Bulk repeat judgment | `ai_call.py` low (`Flash`→`Luna`→`Haiku`) | mid tier | — | Python handles I/O & checks |
| Deterministic work (parse, filter, test, merge) | Plain Python | — | — | Always before AI |

- **Model IDs (never hardcode stale versions):** use `orchestrator_capabilities` for exact T3 `delegate_task` IDs/options, and `system-design/templates/models.json` for `ai_call.py` batch IDs.
- **Rules:** escalate stepwise (never start with `Fable`/`Astra`/`Carbon`); reviewer ≠ author's vendor; compress GPT input ≤30K; route >100K to Gemini; spread parallel work across all 3 accounts instead of piling onto one $20 account.

## 2. How to call
- **Same provider, default model:** native subagent — Claude `Agent`, Antigravity `invoke_subagent`, Codex `spawn_agent`.
- **Specific model name, other provider, or `worktree`:** T3 `delegate_task` (`orchestrator_capabilities` once per thread first; note Antigravity `invoke_subagent` cannot pick named models like `Hydrogen`/`Carbon`).
- **Bulk repeat batch:** `python "%USERPROFILE%\skills-hub\system-design\templates\ai_call.py" batch --tier low ...` (`--dry-run` first).
- **No delegation tool available:** do it yourself; never fail.

## 3. Parallel safety, Fan-in & anti-overkill caps
- **Concurrency caps:** read-only explore **5** · file edits **3** · Google AI Pro **≤ 2** (`Neon`/`Carbon` **1** preferred) · ChatGPT Plus **≤ 2** (`Astra` **1**) · `ai_call.py` batch **3** · **all providers combined ≤ 6**.
- **File ownership (writes only):** multiple agents may freely **read** the same source files, `docs/brief.md`, and schemas. Only **concurrent writes** are separated: commit before parallel edits (`worktree` drops uncommitted changes), assign one writer per file, and let each child write its own module/output while the conductor merges any edits to shared files (`package.json`, schemas, entrypoints, configs) during Fan-in. No nesting (depth = 1).
- **Self-contained brief (Fan-out):** children have zero thread history—never say "see above." Include: goal, shared contract path (`docs/brief.md` or schema), input paths, allowed/forbidden files, output format, self-check to run before reporting, and report limit (≤15 lines).
- **Integrate & verify (Fan-in):** check each output against the agreed contract/file scope → merge & wire end-to-end (top tier) → run a 1-case E2E or automated Python check first.
- **Anti-overkill & stop caps (no perfectionism loops):**
  - **Code/Python checks before AI review:** if tests, schema checks, or a sample run already verify correctness, skip extra AI reviewers.
  - **Max 1 cross-vendor review round:** only for high-impact logic/security/integration. Fix minor issues/typos directly yourself — **never spawn a new agent just to re-review small fixes**.
  - **Max 2 attempts per task:** 1 retry or 1 tier escalation on failure; if still blocked, stop and report to the user. Ship on **"works + zero blockers"**, not endless polish.
- **Quota & cleanup:** state in one line who got what and why (notify before 4+ agents). On 429, stop parallelizing that vendor and switch to another subscription pool. Cancel unneeded children; wait for completion notices instead of polling.
