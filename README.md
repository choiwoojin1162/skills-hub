# skills-hub

Claude Code, Codex, Antigravity가 함께 쓰는 개인 스킬 원본. 여기서만 수정하고, 수정 후에는 `sync.ps1`을 실행한다.

| 스킬 | 역할 | 산출물 |
|---|---|---|
| `deep-research` | NotebookLM 딥리서치 병렬 실행(1~5) → 3사 구독 CLI 사실 추출(`Hydrogen`→`Sonnet`→`Terra`) → Python 원문 대조 → 임시 노트북·중간 파일 자동 정리 | `~/research-db/<project>/facts.md` |
| `deep-grill` | 프로젝트 의도·설계 인터뷰 → 완료 즉시 전체 기획서 생성 → 검토·부분 수정 후 확정 | `docs/brief.md` |
| `system-design` | `docs/brief.md`를 비판적으로 검토·더 효율적인 대안 제안 → Python/연동/AI 경계·모듈 분해·병목 해소·저가 병렬→상위 종합 설계를 `docs/brief.md`에 바로 업데이트 | `docs/brief.md` (단일 기획서 갱신) |
| `sub-agent` | Claude Max · Google AI Pro ×1 · ChatGPT Plus ×1 간 모델 선택, Fan-out/Fan-in, 무한 완벽주의 차단 및 병렬 안전 규칙 (구독 전용) | — |
| `brief-me` | `docs/brief.md` 링크 + 현재 전체 진행 상황(완료·진행 중·남은 작업·모듈 연결)을 증분 확인(`docs/state.md` + diff)으로 브리핑·HTML 시각화 (+ 변경·선택지·외부 자료) | 대화 / 인라인 HTML (`docs/state.md` 갱신) |

- 흐름: `deep-research` (`facts.md`) → `deep-grill` (`docs/brief.md`) → `system-design` (`docs/brief.md` 업데이트) → 실행(`sub-agent`) ↔ `brief-me` (`docs/state.md` 증분 브리핑)
- 평소 단독·소작업은 스킬 없이 바로 처리한다.

## 배포
```powershell
powershell -ExecutionPolicy Bypass -File "$HOME\skills-hub\sync.ps1"
```
`~/.claude/skills/`, `~/.codex/skills/`, `~/.gemini/config/skills/`로 동기화한다(구버전 `agent-flow`, `show-me` 자동 정리 포함). 새 세션부터 반영된다.

## ai_call.py (구독 CLI 통합 호출 — 추가 과금 0원)
```powershell
python "$HOME\skills-hub\system-design\templates\ai_call.py" test      # 모든 구독 경로 점검
python "$HOME\skills-hub\system-design\templates\ai_call.py" ask --tier low "질문"
```
- 경로 표: `system-design/templates/models.json` (`agy` · `codex` · `claude` 구독 CLI 전용)
- T3 격리 환경변수 및 API 키 환경변수는 실행 시 자동 제거되어 추가 과금 없이 본인 월정액 구독 한도만 사용한다.
