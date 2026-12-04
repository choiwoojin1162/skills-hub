---
name: deep-grill
description: Pre-work interview for a new project or large feature. Checks existing context first, probes intent one question at a time with visible guesses, resolves design decisions efficiently, writes the complete docs/brief.md draft right after the interview for direct review and edits, and locks on explicit yes. Use when the user says "deep-grill", "grill me", "interview me", "figure out what I really want", "dig into this before we design". Never auto-trigger on small tasks.
---

# deep-grill

Close two gaps before any plan or code exists:
1. **Intent** — what the user actually wants, not the conventional thing they asked for.
2. **Design** — the decisions an implementer would otherwise guess silently.

Pipeline: `deep-research` (`facts.md`) → **deep-grill** (`docs/brief.md`) → `system-design` (updates `docs/brief.md`) → execution (`sub-agent`) ↔ `brief-me`.
Speak, guess, and write the brief in the user's language, in plain words.

## When not to run
- Small, self-contained asks (rename, typo, obvious fix), explanations, or "just do it".
- Non-interactive runs (CI, scheduled, headless) — report ambiguity as a blocker instead.
- Intent is already predictable and no design decision would be guessed — skip straight to writing `docs/brief.md`.

## Rules
1. **Question pacing:**
   - **Intent (problem space):** strictly **one question per turn** (earlier answers reshape later questions).
   - **Design (solution space):** one question per turn for high-dependency upstream branches; for independent or leaf decisions, **batch 2–3 recommendations together** ("Shall we go with this? Tell me only what to change") to avoid needless turn fatigue.
2. **Never ask what you can find.** Check repo (code, configs, docs, git history), attached files, other projects, earlier messages, and web facts first. Ask only preferences, priorities, constraints, and goals.
3. **Read-only during the interview.** Do not edit code or project files while questioning. Write **only** the specification file (`docs/brief.md`) once the interview ends.
4. **Make the guess visible.** Put `GUESS` / `RECOMMENDATION` and its one-line reason inside the question text (some UIs collapse text before a tool call). Do not repeat the same block in both `send_to_user` and the final reply.
5. **Use the native question tool** if available: short options, your pick first marked `(My guess)` or `(Recommended)`. Use plain text for open-ended probes where options would distort the answer.

## Ledger
Track internally and surface at checkpoints: **Confirmed** (user's words) · **Assumed** (trivial choices decided silently) · **Deferred** (can't decide yet + revisit trigger) · **Open** (remaining branches, upstream first).
After each answer, check downstream impact and resolve conflicts with earlier answers before moving on.

## Process

### 0. Recon
Run the context check above so the first hypothesis is grounded, not generic.

### 1. Hypothesis and routing
Show:
```text
HYPOTHESIS: <one sentence: what the user actually wants>
MISSING: <1–2 core unknowns that would change the direction>
MODE: Intent | Design (intent already clear)
```
Route by the **Prediction Test**: *"Can I predict the user's reaction to the next three intent questions?"* No → Intent. Yes → restate intent in 2–3 lines and go to Design.

### 2. Intent (problem space)
Cover: **Outcome, User, Why now, Success, Binding constraint, Out of scope.**
- Ask one focused question per turn with a `GUESS` and a one-line reason. Sometimes guess in a direction that invites pushback so a polite user doesn't just nod.
- Buzzwords ("scalable", "clean", "best practice") or "I should probably…" → ask: *"If you didn't have to justify this to anyone, what would you actually want?"*
- Exit when the Prediction Test passes. If clarity stalls, stop and offer to reframe.

### 3. Design (solution space)
Show the relevant branch list once, one line each, upstream first. For software projects, draw from:
1. Platform & stack (new) / boundaries & ownership (existing repo)
2. MVP scope & first milestone — what v1 does and doesn't do
3. Data model & source of truth
4. Core flows & state transitions
5. Integrations & external dependencies (flag paid items)
6. Failure modes & edge cases
7. UX / API surface
8. Deployment, operations, cost ceiling

For non-software work (research, automation, skills, docs, content), drop irrelevant rows and list only the 3–5 concrete decision branches that actually apply.

For each branch (or grouped independent branches): check context first, then propose a `RECOMMENDATION` grounded in confirmed intent + one-line trade-off. Never recommend "best practice" that breaks constraints or Out of scope.
- "go with your recommendation" / "your call" → close with your recommendation (Confirmed, delegated).
- Trivial → log under Assumed. Needs future data → Deferred with revisit trigger.
- **Intent drift** (answer changes Outcome, User, Success, or Out of scope) → say so, return to Intent, re-check dependent branches.

Exit test: *"If another agent started implementing now, would it silently guess any non-trivial decision?"* No → write `docs/brief.md`. Yes → resolve the highest-dependency open branch.

### Pace
- Offer a short checkpoint (Confirmed, Open left, `Continue` / `Wrap up now`) at natural breaks (Intent→Design, after a dense run, or when answers get short).
- "stop" / "that's enough" / "wrap it up now" anytime → stop asking; put open branches under **Assumed (unconfirmed)** with recommended defaults and immediately write `docs/brief.md`.

### 4. Write `docs/brief.md`, review, and lock
As soon as the interview finishes, **write the complete specification directly to `docs/brief.md`** (do not wait an extra turn to create the file):

```markdown
# Brief: <project or feature name>

## Intent
- **Outcome:** …
- **User:** …
- **Why now:** …
- **Success (concrete):** …
- **Constraints (incl. cost ceiling):** …
- **Out of scope:** …

## MVP / First Milestone
- Scope & done criterion: …

## Design Decisions
- **<branch>:** <decision> — <why>

## Assumed (verify these)
- …

## Deferred
- **<decision>:** <why not now> — revisit when <trigger>

## Risks & Unknowns
- …
```

Then present a concise review message (do not paste the entire file again):
- Clickable link to `docs/brief.md`
- 3–5 line executive summary + any `Assumed` items the user should eyeball
- Ask: *"I wrote the brief to `docs/brief.md`. Please check that it captures your intent accurately. Tell me right away if anything needs to change."*

**Review & Yes-gate:**
- **Corrections / partial edits** → update `docs/brief.md` directly, resolve any affected downstream decisions, briefly state what changed, and ask for confirmation.
- **Ambiguous reply:** "do whatever you think" → re-ask as two concrete options; "looks good" → ask once if anything should change ("nothing to change"/"no" = yes).
- **Explicit yes** ("yes", "lock it in as is", "confirmed"):
  - If the user **already specified the next action** (e.g. "lock it and design it with system-design", "implement it right away as is"), **proceed immediately without stopping for an extra turn**.
  - If the user gave a **plain yes only**, confirm the brief is locked, offer the next options, and end the turn:
    1. **Design the architecture & execution plan with `system-design` (Recommended)**
    2. Start implementing directly (small projects)
    3. Continue from `docs/brief.md` with another model/provider
    4. Stop here (brief only)
