---
name: system-design
description: Critically reviews docs/brief.md, proactively proposes simpler and more efficient architecture ideas, and updates docs/brief.md in place as the single source of truth — decides what should be Python vs non-AI service integration vs AI (monthly subscription CLIs only, zero extra API billing), splits work naturally without mechanical templates, resolves bottlenecks, and plans tiered fan-out (cheap/mid models in parallel) to fan-in (strong model synthesis). Use after deep-grill or when asked "system-design", "시스템 디자인", "시스템 설계", "모듈 구조 설계", "워크플로 짜줘", "워크플로우 설계", "작업 분배 설계", "agent-flow". Skip for small 1–2 step tasks.
---

# system-design

Turn the confirmed intent in `docs/brief.md` into a clear, practical execution architecture — and **update `docs/brief.md` directly** so every downstream agent works from **one single source of truth** (no separate `flow.md` to fall out of sync).

**Core principles:**
1. **Think critically — never just transcribe:** challenge the brief from an engineering angle before laying out modules. If there is a simpler, faster, cheaper, or more reliable way to achieve the user's goal — or a hidden bottleneck/over-engineering trap — **proactively propose concrete improvement ideas** and let the user accept, adjust, or reject them.
2. **Python first, subscription AI only:** anything deterministic or rule-based is Python (cost 0). All AI work runs **strictly inside already-paid monthly subscription quotas** (`claude`, `codex`, `agy` CLIs / T3 delegation — never extra billed AI APIs unless explicitly asked).
3. **Never split mechanically:** do not force a fixed number of modules or fixed stages. Split only where Python/AI boundaries, real parallelism, context isolation, or verification genuinely benefit. If 2 simple modules in sequence is cleaner than 5 in parallel, choose 2.
4. **Tiered Fan-out → Fan-in (when work splits):** lock shared data contracts first when modules depend on them → run independent modules in parallel using cheap/mid models (Flash, Hydrogen, Haiku, Luna, Sonnet, Sol) → synthesize, integrate, and verify with a strong model (Opus, Neon).

## 1. Anchor to `docs/brief.md` & critique first
- `docs/brief.md` exists → read it as the baseline; never re-ask settled intent.
- No `docs/brief.md` → confirm only goal, done criterion, out of scope, and constraints (one question at a time with a visible guess). If broadly unclear, suggest `deep-grill`.
- Tiny 1–2 step task → skip architecture sections; give a one-line plan and proceed.
- **Critical review pass:** before splitting modules, ask yourself:
  - *Can any part be dropped, simplified, or replaced with plain Python / an existing tool?*
  - *Is there a cleaner data flow or architecture that achieves the same outcome with half the complexity?*
  - *Where will this break or waste quota in practice?*
  Fold strong improvements directly into the proposal and flag them clearly so the user can review them.

## 2. Decide Python vs Service Integration vs AI (per capability)
Pick the **cheapest row that fits**, and write a one-line **reason** so the user understands the split:

| Mode | Use when | Cost |
|---|---|---|
| **Plain Python** | Parse, convert, filter, aggregate, merge, DB/file I/O, schema checks, fixed rules | 0 |
| **Python + Service API / CLI** *(non-AI)* | Fetching/sending data with external services (GitHub, Notion, web endpoints, local CLIs) where no AI judgment is needed | 0 (or user's existing plan) |
| **Python + `ai_call.py` batch** | Same judgment repeated across many items (classify, extract, tag, summarize). Python handles I/O, validation, resume; low-tier subscription AI does only the judgment | monthly subscription (low tier) |
| **AI Agent (subagent / delegation)** | Writing module code, UI builds, open-ended research, complex reasoning, final synthesis | monthly subscription |
| **Human** | Final approval, taste, irreversible actions (deploy, delete, pay) | — |

Use the hub original `ai_call.py` (`%USERPROFILE%\skills-hub\system-design\templates\ai_call.py`) by default (copy into `scripts/` only for standalone repos). Low/mid/high batch routing follows `system-design/templates/models.json` as the live source of truth. Run `--dry-run` before large batches.

## 3. Split naturally & check 4 bottlenecks
Group the work into cohesive modules by *job* (only as many as the problem actually needs) with explicit `Input → Output` contracts, then check only the bottlenecks that actually apply:
- **Sequential bottleneck:** if two modules only share a data format, fix that schema first so they can run in parallel.
- **Quota bottleneck:** don't waste top-tier models (Opus/Neon) on file sweeps, bulk repetition, or isolated module builds — delegate those to Python or cheap/mid models, and reserve top-tier models for **shared contract design + final synthesis/integration**.
- **Context bottleneck:** isolate wide file sweeps or >100K/multimodal inputs into subagents or Gemini so the main conductor stays clean.
- **Collision bottleneck (writes only):** parallel agents can freely **read** the same source files and `docs/brief.md`. Only separate **concurrent writes** — let each parallel module write its own files/outputs (or use separate git worktrees), and have the conductor integrate any shared-file updates (schemas, configs, `package.json`, entrypoints) during Fan-in.

Follow **sub-agent** for role routing, cross-vendor review assignment, call methods, and concurrency caps.

## 4. Update `docs/brief.md` in place and review
Append (or update) a concise **`## 실행 구조 & 작업 계획`** section directly inside **`docs/brief.md`** — preserving the user's confirmed Intent & Decisions (if critical review exposes a conflict or a better simplification, flag it explicitly so the user can approve or adjust):

```markdown
## 실행 구조 & 작업 계획

### 1. 전체 흐름 & 모듈 연결
(모듈 간 데이터 흐름 1~3줄, `[Python]` / `[연동]` / `[AI 저가]` / `[AI 상위]` 표기)

### 2. 모듈별 Python / 연동 / AI 분담
| 모듈 | 하는 일 | 실행 방식 | 이렇게 나눈 이유 | 입력 → 출력 | 완료 검증 |
|---|---|---|---|---|---|
| … | … | Plain Python | 규칙 기반 처리라 AI 불필요 | … → … | … |
| … | … | Python + `ai_call.py` (저가) | 동일 반복 판단만 구독 저가 모델 | … → … | … |

### 3. 제작·병렬·검토·종합 순서
(프로젝트에 필요한 단계만 순서대로 적는다. 작업별 제작 담당과 검증 방법을 명시한다. Python으로 검사할 수 있는 항목은 먼저 검사한다. 코드 리뷰나 설계 교차 감사가 필요한 경우 검토 담당을 별도로 적고 `sub-agent`의 배정 규칙을 따른다. 공유 계약을 확정할 시점, 통합·종합과 최종 검증 항목, 실패 시 대응, 사용자 확인이 필요한 시점도 적는다.)

### 4. 비판적 검토 & 더 효율적인 제안 (해당 시)
- **제안/대안:** <더 단순하거나 효율적인 방식> — **이유:** …
- **사전 해소한 병목:** …
```

Then present a short summary in chat:
- Clickable link to updated `docs/brief.md`
- Key module split, Python vs subscription-AI split, and parallel fan-out / top-tier synthesis plan
- **Critical suggestions / simpler alternatives** you proposed (highlighted clearly so the user can tweak or override them)

Apply any user adjustments directly to `docs/brief.md`; proceed to implementation on explicit approval.

## Avoid
- Passively copying the brief into a plan without thinking critically about simpler or better ways.
- Using AI where Python, regex, SQL, or a non-AI service call suffices.
- Mechanically forcing fixed stages or artificial module splits when a simpler flow works better.
- Creating separate disconnected planning files (`docs/flow.md`, etc.) that drift out of sync with `docs/brief.md`.
- Burning one expensive model serially across everything when independent modules can fan out to cheap/mid models and converge at the top.
