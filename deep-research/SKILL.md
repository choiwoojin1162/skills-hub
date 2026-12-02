---
name: deep-research
description: Google NotebookLM Deep Research, run in parallel (1–5 parts, one notebook each), then turned into one verified fact sheet (facts.md). Extracts facts using already-paid subscription CLIs only (Codex with automatic fallback to Claude and Gemini via agy with zero extra API cost), checks every fact against the report, and cleans up temporary notebooks and intermediate files automatically. Use when asked "딥리서치", "deep-research", "노트북LM 딥리서치", "NotebookLM deep research", "자료 조사해 와", "논문만 긁어와", "공식문서만 모아 와". Not Claude's own web research (anthropic-skills:deep-research).
---

# deep-research

**NotebookLM Deep Research** does the research. You don't research or rewrite the content yourself. Your job:
1. Split the request into parts (1–5).
2. Run `dr.py`.
3. Hand back `facts.md`.

CLI: `python "%USERPROFILE%\skills-hub\deep-research\scripts\dr.py"` (below `dr`) · output: `%USERPROFILE%\research-db\<project>\`

## Who does what
| Step | Who |
|---|---|
| Split parts, write queries | Conductor (you) |
| Research | NotebookLM Deep Research, all parts at once (max 5) |
| Extract facts, keep/drop | Subscription CLI chain (zero extra API cost, **2 in parallel** by default for both initial extraction and re-extraction): `Sol` → `Haiku` → `Neon` *(exact slugs in `dr.py` `DEFAULT_MODELS`)* |
| Check, merge & clean up | Python (`dr.py`) |

Don't spawn subagents for this. The parallelism is NotebookLM plus the script.

## Procedure
1. **Auth:** `nlm login --check`. If it fails, run `nlm login` in the background and ask the user to sign in in the Chrome window (5-minute limit).
2. **Plan:** write `research-db\<project>-plan.json`.
   ```json
   {"request": "<user's words, verbatim>",
    "only": ["academic"],
    "official_domains": ["python.org"],
    "parts": [{"name": "papers", "query": "..."}]}
   ```
   - **Parts:** 1–5, one per independent sub-question. Use as many as the request needs; don't split a single question just to look parallel. More than 5 → two projects.
   - **Queries:** write the user's constraints **into every query, word for word** (source type, period, language, inclusions). The query is NotebookLM's only input.
   - **`only`:** `academic` · `official` · `news` · `community` · `other`. "논문만" → `["academic"]`; "공식문서만" → `["official"]` + `official_domains`. Facts backed only by other source types move to their own section; nothing is deleted.
   - **Scope:** if period or source type is unclear, ask one question first. Otherwise run without asking.
3. **Run:** `dr run <project> --plan <plan.json>` as a **long-running background command**.
   - Research takes 5–15 minutes, then extraction runs **2 parts in parallel by default** (`--workers 2`, same for `dr facts` re-extraction; 2–6 minutes per part, allow 30 minutes).
   - Interrupted or timed out → `dr run <project>` resumes from saved intermediate state.
   - Failed parts → `--retry-failed`. Exit code 2 → auth expired (`nlm login`, then re-run).
   - Once all parts and extraction succeed, `dr.py` **automatically deletes** the temporary NotebookLM notebooks and intermediate local files (`parts/`, `bundle.md`, temp plan/state), leaving only `facts.md` and `facts.json`. Pass `--keep-raw` only if raw reports must be kept.
4. **Hand back** (short, using the summary JSON printed by `dr.py` — don't re-read or re-summarize `facts.md`):
   - `facts.md` path
   - per part: status, fact count, ⚠ count, model used, sources
   - filter result (`matched` / `out_of_filter`)
   - failures (if any)

## Output
- **`facts.md`** (main deliverable): per part → per topic, one line per fact with refs `[part#n]`, plus source table, `제외한 내용`, and `필터 밖 출처만 있는 사실`.
  - Every line is checked against the report (exact quote, matching numbers, valid bibliography cite). Failed checks get `⚠` (kept, not deleted).
- **`facts.json`**: structured rows of the same facts for downstream DB/script ingestion.

## Notes
- Deep research is web only (no Drive). One deep run uses ~1–2% of NotebookLM's rolling quota (`nlm usage`).
- Extraction uses **already-paid subscription CLIs only** (never billed API keys), following `dr.py` `DEFAULT_MODELS` (`Sol` → `Haiku` → `Neon`, 2 in parallel by default). Keep individual reports under 100K tokens when falling back to `Haiku`.
- Source types use domain rules; check the excluded section if precision matters.
- Leftover notebooks from crashed runs: `dr cleanup --all --dry-run` / `dr cleanup --all`.
