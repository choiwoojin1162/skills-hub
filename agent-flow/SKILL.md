---
name: agent-flow
description: Designs a multi-step execution workflow for a confirmed intent — assigns each step to plain Python, ai_call.py batch, subagent, cross-provider delegation, main agent, or human, defines file/worktree handoffs and verification, and writes docs/flow.md. Use after deep-grill or when asked "agent-flow", "워크플로 짜줘", "워크플로우 설계", "작업 분배 설계". Skip for 1–2 step tasks.
---

# agent-flow

Turn a confirmed intent into a workflow where every step has the cheapest executor that can do it well.
Pipeline: deep-grill → `docs/brief.md` → **agent-flow** → `docs/flow.md` → execution (**sub-agent**).

**Principle: use AI only where judgment is needed; everything deterministic is code.**

## 1. Confirm intent (briefly)
- `docs/brief.md` exists → use it as source of truth; don't re-ask settled items.
- No brief → confirm only goal, done criterion, out of scope, cost ceiling, deadline (one question at a time with a visible guess). If broadly unclear, suggest `deep-grill`.
- Tiny job (1–2 steps) → skip `docs/flow.md`; state a one-line plan and proceed.

## 2. Split into steps
Each step has one input, one output, and an independent check. Prefer fewer, larger steps; split only where executor, parallelism, or verification changes.

## 3. Assign an executor (first row that fits)

| Executor | When | Cost |
|---|---|---|
| **Plain Python** | Deterministic: convert, parse, aggregate, rename, fixed API, file I/O | 0 |
| **Python batch → `ai_call.py`** | Same judgment over many items or unattended/scheduled runs | subscription quota |
| **Subagent** (same harness) | Independent exploration, research, or implementation that floods main context | subscription quota |
| **Other provider** (T3 delegation) | Cross-vendor review, >100K/multimodal reading (Gemini), parallel module in own worktree | subscription quota |
| **Main agent** | Orchestration, integration, ambiguous judgment, talking to the user | subscription quota |
| **Human** | Approval, taste, irreversible actions (deploy, delete, pay) | — |

Follow the **sub-agent** skill for model tiers, cross-vendor review, parallel limits, and cost rules (subscriptions / hard-capped credits only; flag any paid API).

## 4. Connections & state
- **File handoff (default):** each step writes `work/<nn>-<step>/` (JSON/JSONL for data, MD for prose). Next step reads only that so any provider can resume.
- **`ai_call.py`:** copy `templates/ai_call.py` + `models.json` into `scripts/`. Handles tier routing, schema validation, retries, quota fallback, and JSONL resume. Run `--dry-run` first before large batches.
- **Delegation & worktrees:** self-contained brief per cross-provider step; one git worktree per parallel module (main agent merges).
- **State:** update `docs/state.md` (done, decisions, next) after each milestone so the next milestone can start in a fresh session.

## 5. Verification & failure handling
Every step names its check (tests, schema, item count, cross-vendor review, human approval) and its failure policy (retry, escalate tier, or stop and ask).

## 6. Write `docs/flow.md`

```markdown
# Flow: <project>
Brief: docs/brief.md · Cost ceiling: <subscriptions only | …>

| # | Step | Executor | Tier · provider | Input → Output | Check | On failure | Parallel |
|---|------|----------|-----------------|----------------|-------|------------|----------|
| 1 | … | Plain Python | — | raw/ → work/01/items.jsonl | count = source | stop | — |
| 2 | … | ai_call batch | low · Flash→Luna→Haiku | work/01 → work/02/labels.jsonl | schema + 5% spot check | escalate to mid | ×3 |
| 3 | … | Subagent | mid · Sonnet | … | tests pass | Opus | with 4 |
| 4 | Review | Other provider | mid · Codex Sol | diff → work/04/review.md | no blockers | fix → re-review | — |

Python files: scripts/<name>.py — <what each does>
Estimated load: <calls per provider>, <long-running steps>
Human gates: <where approval is needed>
```

Get approval before executing; update `docs/state.md` per milestone.

## Avoid
- Using AI where a regex, parser, or SQL query suffices.
- Splitting across agents with no parallelism, context, or independence benefit.
