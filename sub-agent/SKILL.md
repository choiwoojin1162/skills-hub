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

Balance goal: spend the three subscriptions in proportion to their size (about **Claude 70 : Google 15 : ChatGPT 15**). When quality is equal, give the job to the least-used account. Claude keeps only work where it leads clearly: user-facing writing, explanation/problem editing in the user's voice, design and conducting, long intent-following coding. Open the **main thread** on the account that fits the job (most quota is spent in main threads, not subagents).

| Role | 1st choice | 2nd | 3rd | Notes |
|---|---|---|---|---|
| Design, shared contracts, Fan-in synthesis | Claude `Opus` (main) | Gemini `Neon` | Codex `Sol` | Conductor. `Fable` only after 2 failures, effort ≤ xhigh |
| Writing for people, explanation drafts, problem design | Claude `Opus` / `Sonnet` | Codex `Sol` | Gemini `Neon` | Biggest Claude lead |
| Long intent-following coding | Claude `Opus` | `Fable` (rare) | Gemini `Neon` | |
| Scoped fixes, small features | Codex `Sol` | Claude `Sonnet` | Codex `Terra` | Always give Sol a clear system brief |
| Math/answer review, PPT fact check | Codex `Terra` | Codex `Sol` | Gemini `Hydrogen` | 12-02 test: all 6 models 6/6. Long 4-pt solutions → `Sol` |
| Hard math, alternative solutions | Codex `Sol` | Codex `Astra` | Gemini `Neon` | |
| Code review, bug hunt, security audit | Gemini `Neon` | Codex `Sol` | Codex `Astra` | Neon #1 on bug hunt. `Carbon` only for ~1M-token inputs |
| Research, >100K input, PDF/video/audio, finance/legal docs | Gemini `Neon` | Gemini `Hydrogen` | Claude `Opus` | |
| Data analysis, SQL, charts | Gemini `Hydrogen` | Codex `Sol` | Claude `Sonnet` | |
| Fact extraction, long-log summarizing | Codex `Sol` | Claude `Haiku` (≤100K) | Gemini `Neon` | 12-02 test: Sol/Haiku most facts, 0 errors; Hydrogen fewest |
| Classify, fill, tag (≤100K) | Claude `Haiku` | Codex `Terra` | Gemini `Hydrogen` | Haiku ≈0.05× Sonnet quota |
| Screenshots, UI/GUI/PDF visual check | Codex `Terra` | Gemini `Neon` | Claude `Sonnet` | |
| Parallel worker subagents | Codex `Terra` | Claude `Sonnet` | Gemini `Hydrogen` | 3–5 at once |
| Bulk repeat judgment | `ai_call.py` low (`Haiku`→`Flash`→`Luna`) | mid tier | — | Python handles I/O & checks |
| Deterministic work (parse, filter, test, merge) | Plain Python | — | — | Always before AI |

- **Model IDs (never hardcode stale versions):** use `orchestrator_capabilities` for exact T3 `delegate_task` IDs/options, and `system-design/templates/models.json` for `ai_call.py` batch IDs.
- **Rules:** escalate stepwise (never start with `Fable`/`Astra`/`Carbon`); reviewer ≠ author's vendor for hard reviews (easy reviews showed no difference); compress GPT input ≤30K; route >100K to Gemini; spread parallel work across all 3 accounts instead of piling onto one $20 account.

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
