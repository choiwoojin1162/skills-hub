# skills-hub

Claude Code, Codex, Antigravity가 함께 쓰는 개인 스킬 원본. 여기서만 수정하고, 수정 후에는 `sync.ps1`을 실행한다.

| 스킬 | 역할 | 산출물 |
|---|---|---|
| `deep-grill` | 장기 프로젝트 초기 의도·설계 인터뷰 | `docs/brief.md` |
| `agent-flow` | 워크플로 설계: 단계, 실행 주체, Python 위치, 연결, 검증 | `docs/flow.md` |
| `sub-agent` | 다중·서브에이전트·타사 위임·배치 모델 선택 및 병렬 안전 규칙 | — |
| `deep-research` | NotebookLM 딥리서치를 파트별(최대 5) 병렬 실행 → Gemini가 사실만 추출 → 원문 대조 검사 → 한 파일로 정리 | `~/research-db/<project>/facts.md` |
| `show-me` | 내 시스템 구조·변경 브리프·선택지·외부 자료를 일관된 포맷과 인터랙티브 HTML로 정리·시각화 | 대화 / 인라인 HTML (`docs/views/*.html`) |

- 흐름: `deep-grill` → `agent-flow` → 실행(`sub-agent`로 분업·병렬) → `docs/state.md` 갱신 ↔ `show-me`(구조·변경 이해 및 시각화)
- 자료 조사: `deep-research`로 NotebookLM 딥리서치 결과를 `facts.md` 한 파일로 받아 다음 작업의 입력으로 쓴다.
- 평소 단독 작업은 전역 규칙 없이 직접 처리한다.

## 배포
```powershell
powershell -ExecutionPolicy Bypass -File "$HOME\skills-hub\sync.ps1"
```
`~/.claude/skills/`, `~/.codex/skills/`, `~/.gemini/config/skills/`로 동기화한다. 새 세션부터 반영된다.

## ai_call.py (구독 CLI 통합 호출)
```powershell
python "$HOME\skills-hub\agent-flow\templates\ai_call.py" test      # 모든 경로 점검
python "$HOME\skills-hub\agent-flow\templates\ai_call.py" ask --tier low "질문"
```
- 경로 표: `agent-flow/templates/models.json`
- Plus 결제 후에는 이 표와 `sub-agent/SKILL.md`의 Sol·Astra 자리를 실제 모델 이름으로 채운다.
- Claude API 크레딧을 쓰려면 `agent-flow/.env.example`을 `.env`로 복사하고 키를 넣는다. 이 키는 전역 환경변수에 넣지 않는다.
