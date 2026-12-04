# skills-hub

**English** | [한국어](#한국어)

The source of truth for personal agent skills shared by Claude Code, Codex, and Antigravity. Edit skills here only, then deploy them to each tool with `sync.ps1`.

## The five skills

| Skill | When to use | What it does | Output |
|---|---|---|---|
| `deep-research` | You need sources gathered | Runs NotebookLM research in 1–3 parts, extracts facts, checks each one against the report with Python, then writes a synthesis | `~/research-db/<project>/facts.md`, `synthesis.md` |
| `deep-grill` | Before a new project or large feature | Interviews you on intent and design one question at a time, then writes the full brief | `docs/brief.md` |
| `system-design` | After the brief exists | Reviews the brief critically and writes the Python / integration / AI split, module structure, and parallel work plan straight into it | `docs/brief.md` (updated) |
| `sub-agent` | Splitting work across models | Sets quota-aware model assignment, fan-out and fan-in, review caps, and parallel safety rules | None (guidance) |
| `brief-me` | You want a status update | Checks only what changed, then reports done / in progress / remaining and how modules connect, as text or HTML | Chat or HTML, `docs/state.md` (updated) |

## Flow

```text
deep-research ──► deep-grill ──► system-design ──► execution (sub-agent) ◄──► brief-me
   facts.md        brief.md      brief.md updated                              state.md
```

Small one- or two-step tasks skip the skills and are done directly.

## Two editions

| Folder | Language | Notes |
|---|---|---|
| repo root | Korean-facing | The edition in daily use. Instructions are in English; triggers, report templates, and messages are in Korean |
| `en/` | English | Full translation of the same five skills, including templates, code comments, and messages |

Both editions install under the same skill names, so deploy only one of them. The root edition is the one kept current; `en/` is a translation of it and may lag behind.

## Deploy

```powershell
powershell -ExecutionPolicy Bypass -File "$HOME\skills-hub\sync.ps1"        # Korean-facing edition
powershell -ExecutionPolicy Bypass -File "$HOME\skills-hub\en\sync.ps1"     # English edition
```

- Copies each skill folder to `~/.claude/skills/`, `~/.codex/skills/`, and `~/.gemini/config/skills/`.
- Removes the retired skills `agent-flow` and `show-me`.
- Does not copy `.env` or `__pycache__`.
- Takes effect from the next session.

## Principles

- **No extra API cost.** AI is called only through monthly-subscription CLIs (`claude`, `codex`, `agy`).
- **Python for anything with a right answer.** Deterministic work such as checking quotes against the source or validating formats is done in code.
- **The model that reviews is from a different vendor than the model that wrote.** This reduces shared blind spots.

## Unified subscription-CLI caller (`ai_call.py`)

```powershell
python "$HOME\skills-hub\system-design\templates\ai_call.py" test                  # check every subscription route
python "$HOME\skills-hub\system-design\templates\ai_call.py" ask --tier low "question"
```

- Route table: `system-design/templates/models.json`
- API-key environment variables are removed at run time, so only subscription quota is used.

## Layout

```text
brief-me/        SKILL.md, formats/ (five report formats)
deep-grill/      SKILL.md
deep-research/   SKILL.md, prompts/extract.md, scripts/dr.py
sub-agent/       SKILL.md
system-design/   SKILL.md, templates/ (ai_call.py, models.json), .env.example
sync.ps1         deploy script
en/              English edition (same structure, own sync.ps1)
```

---

# 한국어

[English](#skills-hub) | **한국어**

Claude Code, Codex, Antigravity가 함께 쓰는 개인 스킬 원본입니다. 스킬은 여기서만 고치고, 고친 뒤 `sync.ps1`로 각 도구에 배포합니다.

## 스킬 5개

| 스킬 | 언제 쓰나 | 하는 일 | 결과물 |
|---|---|---|---|
| `deep-research` | 자료 조사가 필요할 때 | NotebookLM 조사를 1~3개로 나눠 돌리고, 사실을 뽑아 Python으로 원문과 대조한 뒤 종합합니다 | `~/research-db/<프로젝트>/facts.md`, `synthesis.md` |
| `deep-grill` | 새 프로젝트나 큰 기능을 시작하기 전 | 의도와 설계를 한 번에 한 질문씩 묻고, 끝나면 기획서 전체를 씁니다 | `docs/brief.md` |
| `system-design` | 기획서가 나온 뒤 | 기획서를 비판적으로 검토하고, Python·서비스 연동·AI의 경계와 모듈 구조, 병렬 작업 계획을 기획서에 바로 반영합니다 | `docs/brief.md` 갱신 |
| `sub-agent` | 작업을 여러 모델에 나눠 맡길 때 | 구독 한도를 고려한 모델 배정, 나눠 맡기고 모으는 방법, 검토 횟수 상한, 병렬 안전 규칙을 정합니다 | 없음 (지침) |
| `brief-me` | 진행 상황을 알고 싶을 때 | 바뀐 부분만 확인해 완료·진행 중·남은 일과 모듈 연결을 정리하고, 필요하면 HTML로 보여 줍니다 | 대화 또는 HTML, `docs/state.md` 갱신 |

## 흐름

```text
deep-research ──► deep-grill ──► system-design ──► 실행 (sub-agent) ◄──► brief-me
   facts.md        brief.md      brief.md 갱신                          state.md
```

한두 단계로 끝나는 작은 일은 스킬 없이 바로 처리합니다.

## 두 가지 판

| 폴더 | 언어 | 설명 |
|---|---|---|
| 저장소 루트 | 한국어용 | 평소 쓰는 판입니다. 지침은 영어, 호출 문구·보고 형식·메시지는 한국어입니다 |
| `en/` | 영어 | 같은 스킬 5개를 형식, 코드 주석, 메시지까지 모두 영어로 옮긴 판입니다 |

두 판은 같은 스킬 이름으로 설치되므로 하나만 배포합니다. 루트 판을 기준으로 고치고, `en/`은 그 번역이라 늦게 반영될 수 있습니다.

## 배포

```powershell
powershell -ExecutionPolicy Bypass -File "$HOME\skills-hub\sync.ps1"        # 한국어용
powershell -ExecutionPolicy Bypass -File "$HOME\skills-hub\en\sync.ps1"     # 영어판
```

- `~/.claude/skills/`, `~/.codex/skills/`, `~/.gemini/config/skills/`에 스킬 폴더 단위로 복사합니다.
- 옛 스킬 `agent-flow`, `show-me`는 자동으로 지웁니다.
- `.env`와 `__pycache__`는 복사하지 않습니다.
- 새 세션부터 반영됩니다.

## 원칙

- **추가 API 비용 0원.** AI는 월 구독 CLI(`claude`, `codex`, `agy`)로만 부릅니다.
- **정답이 있는 일은 Python.** 원문 대조, 형식 검사처럼 결정적인 일은 코드가 합니다.
- **만든 모델과 검토하는 모델은 다른 회사.** 같은 방식으로 틀리는 일을 줄입니다.

## 구독 CLI 통합 호출 (`ai_call.py`)

```powershell
python "$HOME\skills-hub\system-design\templates\ai_call.py" test                 # 모든 구독 경로 점검
python "$HOME\skills-hub\system-design\templates\ai_call.py" ask --tier low "질문"
```

- 모델 경로 표: `system-design/templates/models.json`
- 실행할 때 API 키 환경변수를 지우므로 구독 한도만 씁니다.

## 폴더

```text
brief-me/        SKILL.md, formats/ (보고 형식 5종)
deep-grill/      SKILL.md
deep-research/   SKILL.md, prompts/extract.md, scripts/dr.py
sub-agent/       SKILL.md
system-design/   SKILL.md, templates/ (ai_call.py, models.json), .env.example
sync.ps1         배포 스크립트
en/              영어판 (같은 구조, 자체 sync.ps1)
```
