---
name: sub-agent
description: Multi-agent orchestration guide across Claude Max, Google AI Pro, and ChatGPT Plus — main-thread entry, quota-balanced model roster, Fan-out/Fan-in integration, anti-overkill review caps, and parallel safety rules. Use when asked "sub-agent", "subagent", "run it in parallel", "split it up", "who should handle this", "pick a model for me", or when spawning subagents, cross-vendor reviews, or AI batches. Not for solo tasks, general Q&A, or deep-research (dr.py already parallelizes internally).
---

# sub-agent

The active model is the **conductor**. Do small solo tasks directly (1–2 file edits, tightly sequential steps, shared config/schema edits). Delegate or parallelize only when it genuinely helps:
- **Modular plan:** `docs/brief.md` splits work into independent modules (Fan-out cheap/mid → Fan-in strong model)
- **Disjoint parallel work:** 2+ independent tasks whose **writes** do not collide (reading the same source files/docs together is always fine)
- **Context isolation:** wide repo sweeps or >100K/multimodal inputs
- **Independent review:** high-impact logic/security/design/math check that Python/code checks cannot verify alone
- **Volume:** same judgment × dozens+ items → `ai_call.py` batch

*Do not spawn subagents for `deep-research` — `dr.py` runs 1–3 NotebookLM investigations and extracts facts (2 in parallel by default), then calls Neon for synthesis.*

## 1. Main thread & role routing
Accounts: **Claude Max (5x)** · **Google AI Pro ×1** · **ChatGPT Plus ×1** · Target workload balance: **~70 / 15 / 15** *(operating guideline, not a rigid lock)*.
Cost & freshness: **already-paid monthly subscriptions only** (no billed AI APIs unless asked; no API keys in global env). Models evolve quickly — always treat `orchestrator_capabilities` (T3) and `system-design/templates/models.json` (batch) as live sources of truth, and prefer live availability or newer user decisions if any entry below becomes outdated.

### Opening a main thread (never open `Fable` as main)
| Task | Main thread |
|---|---|
| Writing, editing, design, long coding | Claude `Opus` (start at `medium`) |
| Research, long materials (>100K), code/design audits, study | Google `Neon` |
| Math verification, scoped fixes, extraction, organizing records | ChatGPT `Sol` |

### Sub-task & delegation roster
| Role | 1st choice | Fallback | Notes |
|---|---|---|---|
| Design, shared contracts, Fan-in synthesis | Claude `Opus` | Gemini `Neon` | Conductor |
| Parallel module coding, writing, UI/layout | Claude `Sonnet` | Codex `Sol` / Gemini `Hydrogen` | Spread across vendors |
| Scoped fixes, extraction, organizing records | Codex `Sol` | Claude `Sonnet` | Give explicit step/tool instructions |
| Code review & independent design audit | Gemini `Neon` | Codex `Sol` | For cross-vendor review, pick the first available reviewer from a different provider than the author |
| High-school math error review (solutions and practice problems) — incl. review of condensed textbook explanations | Codex `Terra` | Codex `Sol` | Run deterministic checks first when available. **Never `Hydrogen`** (user, 2026-12-03) |
| UI, screenshot and PDF visual checks | Codex `Terra` | Gemini `Neon` | Inspect the rendered result |
| Fast explore, classify, summarize (≤100K) | Claude `Haiku` | Gemini `Flash` | Minimal quota cost |
| >100K input, PDF/video/audio, deep web materials | Gemini `Neon` | Gemini `Hydrogen` | Avoid Haiku >100K |
| Bulk repeat judgment | `ai_call.py` low (`models.json`) | mid tier | Python handles I/O, checks & resume |
| Deterministic work (parse, filter, verify, merge) | Plain Python | — | Always before AI |

- **Escalation & exclusions:** keep `Astra` and `Carbon` out of default and fallback routing. Use `Fable` **only** as a delegated sub-task after **two failed attempts**, capped at `effort: xhigh`. If `Sonnet` would require `xhigh`/`max`, prefer `Opus` at a lower effort instead.
- **Reviewer rule (user, 2026-12-03):** content/solution review goes to Codex `Terra` first, Codex `Sol` second. `Hydrogen` never reviews (it may still produce/draft).
- **Model guardrails:** give `Sol` explicit instructions; keep reasoning on if `Luna` is used; compress GPT review diffs ≤30K; route >100K to Gemini.

## 2. How to call
- **Same provider, default model:** native subagent — Claude `Agent`, Antigravity `invoke_subagent`, Codex `spawn_agent`.
- **Specific model name, other provider, or `worktree`:** T3 `delegate_task` (`orchestrator_capabilities` once per thread first; note Antigravity `invoke_subagent` cannot pick named models like `Hydrogen`).
- **Bulk repeat batch:** `python "%USERPROFILE%\skills-hub\system-design\templates\ai_call.py" batch --tier low ...` (`--dry-run` first).
- **No delegation tool available:** do it yourself; never fail.

## 3. Parallel safety, Fan-in & anti-overkill caps
- **Concurrency caps:** read-only explore **5** · file edits **3** · Google AI Pro **≤ 2** (`Neon` **1** preferred) · ChatGPT Plus **≤ 2** · `ai_call.py` batch **3** · **all providers combined ≤ 6**.
- **File ownership (writes only):** multiple agents may freely **read** the same source files, `docs/brief.md`, and schemas. Only **concurrent writes** are separated: commit before parallel edits (`worktree` drops uncommitted changes), assign one writer per file, and let each child write its own module/output while the conductor merges any edits to shared files (`package.json`, schemas, entrypoints, configs) during Fan-in. No nesting (depth = 1).
- **Self-contained brief (Fan-out):** children have zero thread history—never say "see above." Include: goal, shared contract path (`docs/brief.md` or schema), input paths, allowed/forbidden files, output format, self-check to run before reporting, and report limit (≤15 lines).
- **Integrate & verify (Fan-in):** check each output against the agreed contract/file scope → merge & wire end-to-end (top tier) → run a 1-case E2E or automated Python check first.
- **Anti-overkill & stop caps (no perfectionism loops):**
  - **Code/Python checks before AI review:** if tests, schema checks, or a sample run already verify correctness, skip extra AI reviewers.
  - **Max 1 cross-vendor review round:** only for high-impact logic/security/integration. Fix minor issues/typos directly yourself — **never spawn a new agent just to re-review small fixes**.
  - **Escalation cap:** try once, then retry once or escalate one standard tier; only if still blocked after two attempts, apply the `Fable` sub-task rule above (≤ `xhigh`), then report any remaining blocker. Ship on **"works + zero blockers"**, not endless polish.
- **Quota & cleanup:** state in one line who got what and why (notify before 4+ agents). On 429, stop parallelizing that vendor and switch to another subscription pool. Cancel unneeded children; wait for completion notices instead of polling.
