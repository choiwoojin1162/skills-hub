# skills-hub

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

## 배포

```powershell
powershell -ExecutionPolicy Bypass -File "$HOME\skills-hub\sync.ps1"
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
```
