# visual-html — Interactive HTML Visualization Spec

Move the slots **already filled** in a text format (`progress`·`change`·`decision`·`source`) into a single interactive HTML page as-is. Never invent facts during visualization.

## 1. Output path by environment

1. **T3 Code (`html_preview` + `html_render` available):**
   - Write inline HTML, first verify rendering, `contentHeight`, and console errors with `html_preview`, then show it directly in the thread with `html_render`.
   - Do not repeat at length in text what `html_render` showed; add only 1–2 key lines.
   - If the user also wants a saved file, save it to `docs/views/<slug>.html` too.
2. **CLI / non-T3 environment (no `html_render`):**
   - Save as a single self-contained file `docs/views/<slug>.html` (no external CDN) and give the absolute path.

## 2. Layout & theme rules (T3 Code compatibility required)

- **Do not give `html`, `body`, or the outermost container a background color, border, large banner, or side padding.** (So it sits naturally on the thread background)
- **No `vh` units and no `height: 100%` on `html`/`body`.** Let the content determine the height.
- **Use theme CSS variables instead of fixed colors** (include fallback values for standalone files):
  - `var(--foreground)`, `var(--muted-foreground)`, `var(--card)`, `var(--secondary)`, `var(--border)`, `var(--accent)`, `var(--accent-surface)`, `var(--success)`, `var(--warning)`, `var(--destructive)`, `var(--code-background)`, `var(--radius)`, `var(--font-sans)`, `var(--font-mono)`
- **Fluid width:** use `flex-wrap` or `grid` so nothing breaks, with no horizontal scroll, at both desktop `728px` and mobile `~360px`. Card inner padding `14–16px`, corners `var(--radius)`.
- **Lighter output by depth:** for a `brief` request, build only the **`brief` slots** as lightweight HTML. Add `<details>` collapsible sections only when `detailed` / `very detailed` is requested.

## 3. Interactive composition patterns

### `progress` visualization (default: module structure & progress briefing)
1. **Top status bar:** one-line progress summary + progress bar (`✅ Done N` · `🔧 In progress M` · `⏳ Waiting K` · `🚧 Blocked B`) + current work badge (`You are here: <module>`)
2. **Clickable module connection diagram (core):** connect 3–6 boxes with arrows (with labels for the data/contract passing between them). Colored borders by status (`--success`/`--accent`/`--border`/`--destructive`) and highlight the module currently being worked on.
   - Clicking a module switches the **detail card** below to show that module's **role · progress status · before/after connections · key outputs · notes against the brief** (default selection: the module in progress, or the first module).
3. **Done · In progress · Work still to do (3-column cards, 1 column on mobile):** finished work / current work / remaining work list.
4. **Brief comparison & things to check card:** up to 3 differences or cautions versus `docs/brief.md`.
5. **Collapsible sections (`<details>`, only when `detailed`+ is requested):** one-case trace, module & file map, external dependencies / (`very detailed`) failure scenarios and blast radius.

### `change` visualization
1. **Top summary bar:** one-line summary + change counts (`+created`, `~modified`, `-deleted`)
2. **Before → After comparison cards (2 columns, 1 column on mobile):** compare one same situation, before the change (left) vs after (right), side by side.
3. **Changed file list (filter/click):** clicking a file shows its role and change summary + a **reassurance (what did not change)** badge area.
4. **Check/decision checkbox area:** verified items (`✓`) vs items for the user to check (`!`).
5. **Collapsible sections (`<details>`, only when `detailed`+ is requested):** place in the flow, intent comparison, rollback commands / (`very detailed`) edge cases.

### `decision` / `source` visualization
- `decision`: top question + highlighted recommendation card + comparison matrix table + irreversible-decision warning badge (`<details>` for `detailed`+).
- `source`: one-line summary + evidence-strength badges (`measured`/`code`/`claim`) + **what to take vs what to discard** 2-column cards (`<details>` for `detailed`+).

## 4. Quality checks (items to confirm with `html_preview`)
- 0 console errors, no clipping or overlap, sufficient text contrast (check dark mode by default)
- Include a one-line coverage footer (`Checked: ... / Not checked: ...`)
- 0 exposures of `.env` secret values
