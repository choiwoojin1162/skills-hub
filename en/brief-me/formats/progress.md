# progress — Overall Progress & Module Status Briefing

What the reader wants to know: **how much is done against the baseline brief (`docs/brief.md`) · how the modules connect · what is being worked on now and what additional work remains**

*(This works as-is for already-finished projects too — if every module is `✅ Done`, it becomes a map of the whole system, and progress slots with no basis are omitted.)*

## Incremental check order (no full re-reads)
1. Reuse what was already confirmed about the plan and work in the **current chat context** first
2. `docs/state.md` (baseline snapshot) → read `docs/brief.md` only if not already read
3. **Check only the changes:** if `docs/state.md` has a `last_commit`, check **only changed module files** with `git status -s` + `git log <last_commit>..HEAD --stat`. If there is no snapshot, minimally check each module's existence and completeness from the directory structure + entry points + `git log -n 10 --stat`.

## Slots

| Level | Slot | Fill with |
|---|---|---|
| **brief** | **Baseline brief link** | One line at the very top with a clickable `[docs/brief.md](...)` link (when the file exists) |
| | **Overall progress summary** | Current progress against the planned goal (`done N / total M`) and the work in progress, in one sentence |
| | **Module map & connection flow** | 3–6 boxes (modules by *job*). Label arrows with the data or contract passing between them. Mark each module's status (`✅ Done` · `🔧 In progress` · `⏳ Waiting` · `🚧 Blocked`) and current work position (`◀ You are here`) (add `🤖`/`👤` when needed) |
| | **Per-module status table** | `Module \| Role \| Status \| Connections (before→after) \| Key outputs` at a glance |
| | **Done · In progress · Work still to do** | ① Work finished so far ② Work in progress now ③ **List of remaining additional work to do (in order)** |
| | **Brief comparison & things to check** | Up to 3 items: parts missing or off versus `docs/brief.md`, fragile connections, and things the user must decide or check (`no issues` if none) |
| **detailed** | **Follow one case** | 4–6 steps of one real input passing through the modules until the final output appears (`(example)` allowed) |
| | **Module & file map** | A table of the real `file:line` for each module box above · input → output |
| | **External dependencies, cost, keys** | APIs, CLIs, MCPs, and external stores in use (never print secret values) |
| **very detailed** | **Failure scenario table** | Failure point \| Symptom \| Currently defended? \| Recovery method |
| | **Blast radius of changes** | Connected modules also affected when a module is edited vs shared files that must not be touched |

## Snapshot refresh
If the project has `docs/`, after the briefing lightly refresh only the module status table and `last_commit` in `docs/state.md` (never modify source code).

## Common mistakes
- Reading all project files from scratch every time → look only at changed modules using **`docs/state.md` + the recent diff + the chat**.
- Listing the folder tree as-is → group by **module role, progress status, connections, and remaining work** per `docs/brief.md`.
- Trusting only `docs/brief.md` or `docs/state.md` without looking at the actual changes → cross-check recently changed modules against the real files.
