# decision — Design & Option Comparison

What the reader wants to know: **exactly how the options differ · which side is better under my constraints · what will be hard to change later**

## Check order (read first)
1. The constraints in `docs/brief.md` (cost, time, Out of scope) and the current system structure
2. The actual specs of the code, tools, or options being compared (`(guess)` if guessed)

## Slots

| Level | Slot | Fill with |
|---|---|---|
| **brief** | **One-line question** | The one decision to make now (e.g. "approach A vs approach B") |
| | **Comparison table** | 3–4 key criteria per option (implementation difficulty, maintenance, cost, accuracy, etc., as fits the situation) |
| | **Recommendation + biggest downside** | One recommendation with a one-line reason, and one line on **where the recommendation breaks or falls short** |
| | **Hard-to-reverse parts** | Mark decisions that are expensive to change once made (data schema, external contracts, etc.) |
| **detailed** | **Impact on the current system** | Per option, the existing modules and files to touch (`file:line`) and how much the `docs/brief.md` execution structure changes |
| | **Preconditions** | Hidden conditions each option needs to work well |
| **very detailed** | **Switching cost & exit path** | The work and cost needed to switch to another option later |

## Common mistakes
- Ending every option with "it has pros and cons" → state clearly **one recommendation and one counter-argument** against the current constraints.
