---
name: deep-research
description: Google NotebookLM Deep Research, run in parallel (1–5 parts, one notebook each), then turned into one fact sheet. Gemini (Neon, Hydrogen as fallback) extracts the facts from each NotebookLM report and leaves out filler; Python checks every fact against the report and merges them into facts.md, with sources and a list of what was left out. Use when asked "딥리서치", "deep-research", "노트북LM 딥리서치", "NotebookLM deep research", "자료 조사해 와", "논문만 긁어와", "공식문서만 모아 와". Not Claude's own web research (anthropic-skills:deep-research).
---

# deep-research

**NotebookLM Deep Research** does the research. You don't research or rewrite the content yourself. Your job:
1. Split the request into parts (1–5).
2. Run them.
3. Hand back `facts.md`.

CLI: `python "%USERPROFILE%\skills-hub\deep-research\scripts\dr.py"` (below `dr`) · output: `%USERPROFILE%\research-db\<project>\`

## Who does what
| Step | Who |
|---|---|
| Split parts, write queries | Conductor (you) |
| Research | NotebookLM Deep Research, all parts at once (max 5) |
| Extract facts, keep/drop | Gemini via `agy`: `gemini-4-neon-medium`, falling back to `gemini-4-hydrogen-medium`. Three at a time (the `sub-agent` skill's cap for `deep-research` extraction). |
| Check and merge | Python (`dr.py`) |

Don't spawn subagents for this. The parallelism is NotebookLM plus the script.

## Procedure
1. **Auth:** `nlm login --check`. If it fails, run `nlm login` in the background and ask the user to sign in in the Chrome window (5-minute limit). `agy` must also be logged in.
2. **Plan:** write `research-db\<project>-plan.json`.
   ```json
   {"request": "<user's words, verbatim>",
    "only": ["academic"],
    "official_domains": ["python.org"],
    "parts": [{"name": "papers", "query": "..."}]}
   ```
   - **Parts:** 1–5, one per independent sub-question. Use as many as the request needs: 3 if it needs 3, 5 if it needs 5. Don't split a single question just to look parallel. If a request needs more than 5, run it as two projects.
   - **Queries:** write the user's constraints **into every query, word for word**: source type ("학술 논문만, 블로그·뉴스 제외"), period, language, what to include. The query is NotebookLM's only input.
   - **`only`:** `academic` · `official` · `news` · `community` · `other`. "논문만" → `["academic"]`; "공식문서만" → `["official"]` + `official_domains`. Facts backed only by other source types are moved to their own section; nothing is deleted.
   - **Scope:** if the scope is unclear (period, source type), ask one question first. Otherwise run without asking.
3. **Run:** `dr run <project> --plan <plan.json>` as a **long-running background command**.
   - Research takes 5–15 minutes, then extraction takes 2–5 minutes per part.
   - Allow 30 minutes. If it stops or times out, `dr run <project>` resumes from where it stopped.
   - Failed parts: add `--retry-failed`. Exit code 2 means auth expired: run `nlm login`, then re-run.
4. **Hand back** (short):
   - `facts.md` path
   - per part: status, fact count, ⚠ count, sources
   - the filter result
   - failures
   - Don't summarize the facts again. If ⚠ lines exist, say how many and point to `bundle.md` (the verbatim reports) for checking.

## Output
- **`facts.md`** (main deliverable): per part → per topic, one line per fact with refs `[part#n]`, then:
  - a source table (key, title, type, URL)
  - "제외한 내용" (left-out items with reason)
  - "필터 밖 출처만 있는 사실" (facts backed only by sources outside the filter)
- **Checks behind each line:**
  - the quote is in the report word for word
  - every number in the fact appears in the quote or in its section of the report
  - the cite numbers are real entries in the bibliography

  A failed check gets ⚠. The line is kept, not deleted.
- **`bundle.md`:** every NotebookLM report verbatim plus the merged source list (backup and cross-check).
- **Other files:** `facts.json`, `sources.csv`; and per part, `parts\<part>\` holds `report.md`, `facts.json`, `sources.json`, `raw_poll.json`.

## Other commands
- `dr status <p>` · `dr list`
- `dr facts <p> [--part X] [--redo] [--models gemini-4-hydrogen-medium]`: re-extract facts only, without spending NotebookLM quota
- `dr bundle <p> --only academic` · `dr parse <report.md>`
- `dr run ... --import cited`: also add the cited sources to each part's notebook (the notebook is then kept)

## Notes
- Deep research is web only (no Drive). One deep run uses about 1–2% of NotebookLM's rolling usage window: check with `nlm usage`.
- Source types come from domain rules, so expect some misclassification. Check the excluded sections before trusting the filter.
- Each part uses a temporary NotebookLM notebook (`<project> · <part>`). It is **deleted automatically** once the report is saved locally, so nothing piles up in the user's NotebookLM. Failed parts' empty notebooks are deleted at the end too. To keep them, add `--keep-notebooks` (`--import` also keeps them, since the imported sources live there).
- Leftovers from interrupted runs: `dr cleanup <project>` or `dr cleanup --all` (add `--dry-run` first). Only notebooks of finished parts are touched; running ones are skipped.
