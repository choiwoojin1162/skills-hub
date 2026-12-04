# change — Work & Change Brief

What the reader wants to know: **how the result differs after the work just done · whether what was left alone is safe · whether there is anything for me to check or decide now**

## Check order (read first)
1. Check the actually changed files and lines with `git status` and `git diff` (or the latest commit diff)
2. If the project has `docs/brief.md`, compare against it for drift from the intent and execution structure scope
3. Check the tests and verification that were run (say explicitly if none were run)

## Slots

| Level | Slot | Fill with |
|---|---|---|
| **brief** | **One-line summary** | What was changed and why, and how behavior differs from the user's point of view (judged by outcome, not implementation) |
| | **Before → After** | Compare **one same situation** in two lines, before the change and after. Highlight only what differs |
| | **Changed files and roles** | One line per file (`created`/`modified`/`deleted` + the role changed in this file) |
| | **What did not change (reassurance)** | 1–2 core behaviors or data that might seem affected but stayed the same |
| | **Verification & what I should check** | Checks that actually passed + items the user must look at or decide (`none` if empty) |
| **detailed** | **Place in the system flow** | Which step of the overall flow changed (one simple arrow line + `file:line`) |
| | **Intent / design comparison** | Whether it matches the `docs/brief.md` scope and execution structure, and whether out-of-scope changes or new assumptions appeared |
| | **How to roll back** | The safest way to revert if problems occur (commit hash or per-file) |
| **very detailed** | **Edge cases & unverified paths** | New preconditions created by this change, paths not yet run, and risks |

## Common mistakes
- Writing abstractly, like "refactored / improved" → write concrete behavior: **how the same input differs before and after**.
- Leaving out what did not change → users are most worried about "did the existing stuff break too?", so always give reassurance points.
