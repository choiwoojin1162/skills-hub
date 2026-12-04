---
name: deep-research
description: Google NotebookLM Deep Research, run in 1–3 parallel parts (one notebook each), then turned into a verified fact sheet (facts.md) and a Neon synthesis (synthesis.md). Extracts facts using already-paid subscription CLIs only (Codex with automatic fallback to Claude and Gemini via agy with zero extra API cost), checks every fact against the report, and cleans up temporary notebooks and intermediate files automatically. Use when asked "deep research", "deep-research", "NotebookLM deep research", "go research this", "papers only", "official docs only". Not Claude's own web research (anthropic-skills:deep-research).
---

# deep-research

**NotebookLM Deep Research** does the research. Your job:
1. Build the outline and write the investigation queries for 1–3 parts.
2. Run `dr.py` to collect and check facts, then have Neon synthesize them.
3. Hand back `synthesis.md` and `facts.md`.

CLI: `python "%USERPROFILE%\skills-hub\deep-research\scripts\dr.py"` (below `dr`) · output: `%USERPROFILE%\research-db\<project>\`

## Who does what
| Step | Who |
|---|---|
| Outline and investigation queries | Conductor (you) |
| Research | NotebookLM Deep Research, one notebook per part, up to 3 at once |
| Extract facts, keep/drop | Subscription CLI chain (zero extra API cost, **2 in parallel** by default for both initial extraction and re-extraction): `Sol` → `Haiku` → `Neon` *(exact slugs in `dr.py` `DEFAULT_MODELS`)* |
| Check and merge facts | Python (`dr.py`) |
| Synthesize after all parts finish | **Neon only**, via `dr.py`. Uses verified, in-scope facts and their source keys |
| Clean up | Python (`dr.py`) |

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
   - **Parts:** Use 1 for a focused question, 2 for two independent questions or angles, and 3 for a broad topic. Turn the outline into 1–3 research queries and group related subtopics inside the same query. Give each query a clear scope so the parts cover the request together with minimal overlap.
   - **Queries:** write the user's constraints **into every query, word for word** (source type, period, language, inclusions). The query is NotebookLM's only input.
   - **`only`:** `academic` · `official` · `news` · `community` · `other`. "papers only" → `["academic"]`; "official docs only" → `["official"]` + `official_domains`. Facts backed only by other source types move to their own section; nothing is deleted.
   - **Scope:** if period or source type is unclear, ask one question first. Otherwise run without asking.
3. **Run:** `dr run <project> --plan <plan.json>` as a **long-running background command**.
   - Research takes 5–15 minutes. Extraction takes 2–6 minutes per part. Allow 30 minutes for the full run.
   - Interrupted or timed out → `dr run <project>` resumes from saved intermediate state.
   - Failed parts → `--retry-failed`. Exit code 2 → auth expired (`nlm login`, then re-run).
   - After all parts have finished extraction, Neon generates one synthesis. If synthesis fails, use the error in the result and rerun `dr run <project>` to reuse saved facts.
   - NotebookLM notebooks are deleted after their reports are saved by default. Once synthesis succeeds, `dr.py` removes intermediate local files and keeps `synthesis.md`, `facts.md`, and `facts.json`. Use `--keep-raw` to retain intermediate files.
4. **Hand back** using the summary JSON printed by `dr.py`:
   - `synthesis.md` and `facts.md` paths
   - per part: status, fact count, ⚠ count, model used, sources
   - filter result (`matched` / `out_of_filter`)
   - failures (if any)

## Output
- **`synthesis.md`**: Neon's answer to the request across all parts, with source keys and gaps.
- **`facts.md`** (evidence): per part → per topic, one line per fact with refs `[part#n]`, plus source table, `Excluded content`, and `Facts with out-of-filter sources only`.
  - Every line is checked against the report (exact quote, matching numbers, valid bibliography cite). Failed checks get `⚠` (kept, not deleted).
- **`facts.json`**: structured rows of the same facts for downstream DB/script ingestion.

## Notes
- Deep research is web only (no Drive). One deep run uses ~1–2% of NotebookLM's rolling quota (`nlm usage`).
- Keep individual reports under 100K tokens when falling back to `Haiku`.
- Source types use domain rules; check the excluded section if precision matters.
- Leftover notebooks from crashed runs: `dr cleanup --all --dry-run` / `dr cleanup --all`.
