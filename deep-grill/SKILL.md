---
name: deep-grill
description: Pre-work interview for a new project or large feature. Checks existing context first, asks one question at a time with a visible guess or recommendation, walks the design tree upstream-first until nothing must be silently guessed, and locks docs/brief.md on explicit yes. Use when the user says "deep-grill", "딥그릴", "grill me", "그릴미", "interview me", "인터뷰해 줘", "의도 파악해 줘", "설계 전에 파고들어 줘". Never auto-trigger on small tasks.
---

# deep-grill

Close two gaps before any plan or code exists:
1. **Intent** — what the user actually wants, not the conventional thing they asked for.
2. **Design** — the decisions an implementer would otherwise guess silently.

Pipeline: **deep-grill** → `docs/brief.md` → **agent-flow** → `docs/flow.md` → execution (**sub-agent**).
Speak, guess, and write the brief in the user's language, in plain words.

## When not to run
- Small, self-contained asks (rename, typo, obvious fix), explanations, or "just do it".
- Non-interactive runs (CI, scheduled, headless) — report ambiguity as a blocker instead.
- Intent is already predictable and no design decision would be guessed — skip to the brief.

## Rules
1. **One question per turn.** One per message and per question card, even if the tool allows more.
2. **Never ask what you can find.** Check repo (code, configs, docs, git history), attached files, other projects, earlier messages, and web facts first. Ask only preferences, priorities, constraints, and goals.
3. **Read-only until confirmed.** No file writes or code during the interview or confirmation turn.
4. **Make the guess visible.** Put `GUESS` / `RECOMMENDATION` and its one-line reason inside the question text (some UIs collapse text before a tool call). Send longer blocks (hypothesis, checkpoint, draft brief) via a show-to-user tool (e.g. `send_to_user`) when available.
5. **Use the native question tool** if available: short options, your pick first marked `(My guess)` or `(Recommended)`. Use plain text for open-ended probes where options would distort the answer.

## Ledger
Track and surface at checkpoints: **Confirmed** (user's words) · **Assumed** (trivial choices you decided silently) · **Deferred** (can't decide yet + revisit trigger) · **Open** (remaining branches, upstream first).
After each answer, check downstream impact and resolve conflicts with earlier answers before the next question.

## Process

### 0. Recon
Run the context check above so the first hypothesis is grounded, not generic.

### 1. Hypothesis and routing
Show:
```text
HYPOTHESIS: <one sentence: what the user actually wants>
CONFIDENCE: ~<n>% — <what is missing>
MODE: Intent | Design (intent already clear)
```
Route by the **Prediction Test**: *"Can I predict the user's reaction to the next three intent questions?"* No → Intent. Yes → restate intent in 2–3 lines and go to Design. The percentage is display-only, not the gate.

### 2. Intent (problem space)
Cover: **Outcome, User, Why now, Success, Binding constraint, Out of scope.**
- Ask one focused question with a `GUESS` and a one-line reason. Sometimes guess in a direction that invites pushback so a polite user doesn't just nod.
- Buzzwords ("scalable", "clean", "best practice") or "I should probably…" → ask: *"If you didn't have to justify this to anyone, what would you actually want?"*
- Exit when the Prediction Test passes. If confidence stalls, stop and offer to reframe.

### 3. Design (solution space)
Show the branch list once, one line each, upstream first (drop irrelevant ones, add specifics):
1. Platform & stack (new) / boundaries & ownership (existing repo)
2. MVP scope & first milestone — what v1 does and doesn't do
3. Data model & source of truth
4. Core flows & state transitions
5. Integrations & external dependencies (flag paid items)
6. Failure modes & edge cases
7. UX / API surface
8. Deployment, operations, cost ceiling

For each branch: check context first, then ask one question with a `RECOMMENDATION` grounded in confirmed intent + one-line trade-off. Never recommend "best practice" that breaks constraints or Out of scope.
- "추천대로" / "your call" on one branch → close with your recommendation (Confirmed, delegated).
- Trivial → log under Assumed. Needs future data → Deferred with revisit trigger.
- **Intent drift** (answer changes Outcome, User, Success, or Out of scope) → say so, return to Intent, re-check dependent branches.

Exit test: *"If another agent started implementing now, would it silently guess any non-trivial decision?"* No → brief. Yes → ask the highest-dependency open branch.

### Pace
- Offer a short checkpoint (Confirmed, Open left, `Continue` / `Wrap up now`) at natural breaks (Intent→Design, after a dense run, or when answers get short).
- "그만" / "stop" / "이제 정리해" anytime → stop asking; put open branches under **Assumed (unconfirmed)** with recommended defaults and write the brief.

### 4. Brief, yes-gate, stop
Present (via show-to-user if available):
```markdown
### Confirmed Brief
**Intent**
- Outcome / User / Why now / Success (concrete) / Constraint (incl. cost ceiling) / Out of scope (mandatory)
**MVP / first milestone**: … (done criterion)
**Decisions**: <branch> — <decision> — <why>
**Assumed** (check these): …
**Deferred**: <decision> — <why not now> — <revisit when>
**Risks / unknowns**: …

Does this capture it? (Explicit yes, or tell me what to change.)
```
**Yes-gate:** Only explicit yes ("네", "이대로 확정", "yes") locks it. "Whatever you think" → re-ask as two concrete options. "Sounds good" → ask once if anything should change ("없어"/"no" = yes). Corrections → fold in, resolve reopened branches, re-confirm.

**On yes, deliver the locked brief, offer next steps, then stop the turn with no tool calls:**
1. **Save to `docs/brief.md` and design the workflow with agent-flow (Recommended)**
2. Save to `docs/brief.md` only
3. Start implementing directly (small projects)
4. Continue from this brief with another model/provider
