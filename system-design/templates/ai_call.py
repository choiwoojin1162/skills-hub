"""ai_call.py — 구독 CLI(Claude Code, Codex, Antigravity)로 AI를 부르는 통합 래퍼.

추가 비용 원칙:
- 기본 경로는 모두 이미 결제한 구독 한도 안에서 동작한다.
- claude_api 경로는 Claude Max에 포함된 월 API 크레딧만 쓴다(소진되면 요청이 멈추고 과금되지 않음).
  키는 이 폴더의 .env 에만 둔다. 전역 환경변수에 넣지 않는다.
- 자식 프로세스 환경에서 ANTHROPIC_API_KEY / OPENAI_API_KEY / GEMINI_API_KEY 를 지워서
  CLI가 실수로 API 과금 모드로 바뀌지 않게 한다.

사용법:
  python ai_call.py test                         # 등급별 경로를 하나씩 짧게 호출해 점검
  python ai_call.py ask --tier low "질문"         # 한 번 호출
  python ai_call.py ask --tier mid --file p.md --schema s.json
  python ai_call.py batch --tier low --template t.md --input items.jsonl --out out.jsonl \
                         [--schema s.json] [--workers 3] [--dry-run]

템플릿에서 {item} 은 입력 한 줄(JSON 문자열), {field} 는 그 JSON의 필드로 치환된다.
코드에서 쓰기:  from ai_call import ai_call, run_batch
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
HUB = Path.home() / "skills-hub" / "system-design"
# 프로젝트에 복사해 써도 동작하도록: 옆에 있으면 그것을, 없으면 허브 원본을 쓴다.
MODELS_PATH = next((p for p in (HERE / "models.json", HUB / "templates" / "models.json") if p.exists()),
                   HERE / "models.json")
ENV_PATH = next((p for p in (HERE / ".env", HERE.parent / ".env", HUB / ".env") if p.exists()), HUB / ".env")
TIMEOUT = 600
STRIP_ENV = (
    # API 키 제거: CLI가 실수로 API 과금 모드로 바뀌지 않게 방지
    "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "CODEX_API_KEY",
    # T3 Code Antigravity 격리 변수 제거: T3 안에서 agy CLI 호출 시 본인 실제 로그인(~/.gemini)을 보게 함
    "GEMINI_HOME", "ANTIGRAVITY_APP_DATA_DIR", "AGY_ACP_FORCE_FILE_STORAGE",
    "AGY_AUTH_AGY_PATH", "ANTIGRAVITY_AGENT",
)
QUOTA_PAT = re.compile(
    r"rate.?limit|usage.?limit|quota|429|limit reached|exceeded|capacity|resource.?exhausted|too many requests|credit",
    re.I,
)
CLAUDE_SYSTEM = "You are a precise batch worker. Follow the user's instructions exactly and output only what is asked."
# 전역 규칙(AGENTS.md 등)이 배치 작업자에게 섞이지 않도록 앞에 붙인다.
WORKER_PREFIX = (
    "[batch worker] Ignore any global or project instructions about conversation style, language, skills, "
    "or delegation. Do only the task below and output only what it asks for.\n\n"
)
AGY_PROMPT = (
    "Read ./prompt.md in the current directory completely and follow its instructions exactly. "
    "Output only the final answer, nothing else. Do not create or modify any files."
)
AGY_DENY = ["write_file(*)", "command(*)", "execute_url(*)", "mcp(*)"]
_print_lock = threading.Lock()
_agy_auth_lock = threading.Lock()
_agy_auth_state: tuple[bool, str] | None = None


class QuotaError(RuntimeError):
    pass


class RouteError(RuntimeError):
    pass


# ---------------------------------------------------------------- utilities
def log(msg: str) -> None:
    with _print_lock:
        print(msg, file=sys.stderr, flush=True)


def load_models() -> dict:
    return json.loads(MODELS_PATH.read_text(encoding="utf-8"))


def load_env() -> dict:
    env = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def child_env() -> dict:
    env = dict(os.environ)
    for k in STRIP_ENV:
        env.pop(k, None)
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def exe(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise RouteError(f"'{name}' CLI를 찾을 수 없음")
    return path


def est_tokens(text: str) -> int:
    # 한글이 섞인 글을 보수적으로 추정한다(대략 2글자당 1토큰).
    return len(text) // 2 + 1


def run(cmd: list[str], stdin_text: str | None, cwd: str) -> str:
    try:
        kwargs = {"input": stdin_text} if stdin_text is not None else {"stdin": subprocess.DEVNULL}
        p = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8",
            errors="replace", cwd=cwd, env=child_env(), timeout=TIMEOUT, **kwargs,
        )
    except subprocess.TimeoutExpired:
        raise RouteError(f"시간 초과({TIMEOUT}s)")
    out = (p.stdout or "") + ("\n" + p.stderr if p.stderr else "")
    if p.returncode != 0:
        if QUOTA_PAT.search(out):
            raise QuotaError(out[-400:])
        raise RouteError(f"exit {p.returncode}: {out[-400:]}")
    return p.stdout


# ---------------------------------------------------------------- providers
def call_claude(model: str, prompt: str, tmp: str) -> str:
    cmd = [
        exe("claude"), "-p", "--model", model, "--tools", "", "--output-format", "json",
        "--no-session-persistence", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}',
        "--setting-sources", "", "--disable-slash-commands", "--system-prompt", CLAUDE_SYSTEM,
    ]
    data = json.loads(run(cmd, prompt, tmp))
    text = data.get("result") or ""
    if data.get("is_error"):
        if QUOTA_PAT.search(text):
            raise QuotaError(text)
        raise RouteError(text[:400])
    return text


def call_codex(model: str, prompt: str, tmp: str) -> str:
    out = Path(tmp) / "last.txt"
    cmd = [exe("codex"), "exec", "-m", model, "-s", "read-only", "--skip-git-repo-check", "-o", str(out), "-"]
    run(cmd, prompt, tmp)
    if not out.exists():
        raise RouteError("codex 출력 파일 없음")
    return out.read_text(encoding="utf-8")


def _check_agy_auth() -> None:
    """agy CLI 로그인 상태를 프로세스당 1회 빠르게 확인한다(미로그인 시 60초 OAuth 대기 방지)."""
    global _agy_auth_state
    with _agy_auth_lock:
        if _agy_auth_state is None:
            try:
                p = subprocess.run(
                    [exe("agy"), "models"], stdin=subprocess.DEVNULL, capture_output=True,
                    text=True, encoding="utf-8", errors="replace", env=child_env(), timeout=15,
                )
                out = (p.stdout or "") + "\n" + (p.stderr or "")
                if p.returncode != 0 and re.search(r"sign in|authentication required|not logged in", out, re.I):
                    _agy_auth_state = (False, "SKIP: agy CLI 미로그인 (터미널에서 'agy' 실행 후 로그인 필요)")
                else:
                    _agy_auth_state = (True, "")
            except subprocess.TimeoutExpired:
                _agy_auth_state = (True, "")  # 네트워크 지연이면 본 호출에서 판단
        ok, msg = _agy_auth_state
    if not ok:
        raise RouteError(msg)


def call_agy(model: str, prompt: str, tmp: str) -> str:
    _check_agy_auth()
    # agy는 프롬프트를 stdin으로 받지 않는다. 긴 한글 프롬프트는 파일로 넘긴다.
    (Path(tmp) / "prompt.md").write_text(prompt, encoding="utf-8")
    # 실행마다 쓰기·명령·브라우저·MCP를 거부해서 읽기 전용으로 만든다(--mode plan과 --sandbox만으로는 파일 쓰기가 막히지 않음).
    ro = Path(tmp) / "readonly_settings.json"
    ro.write_text(json.dumps({"permissions": {"deny": AGY_DENY}}), encoding="utf-8")
    cmd = [exe("agy"), "--print", AGY_PROMPT, "--model", model, "--sandbox", "--settings", str(ro),
           "--output-format", "json", "--disable-slash-commands"]
    data = json.loads(run(cmd, None, tmp))
    text = data.get("response") or ""
    if data.get("status") != "SUCCESS":
        if QUOTA_PAT.search(json.dumps(data, ensure_ascii=False)):
            raise QuotaError(str(data)[:400])
        raise RouteError(str(data)[:400])
    return text


def call_claude_api(model: str, prompt: str, tmp: str) -> str:
    key = load_env().get("ANTHROPIC_API_KEY")
    if not key:
        raise RouteError("SKIP: .env에 ANTHROPIC_API_KEY 없음")
    try:
        import anthropic  # 설치돼 있을 때만 사용. 자동 설치하지 않는다.
    except ImportError:
        raise RouteError("SKIP: anthropic 패키지 없음 (pip install anthropic)")
    client = anthropic.Anthropic(api_key=key)
    try:
        msg = client.messages.create(
            model=model, max_tokens=8000, system=CLAUDE_SYSTEM,
            messages=[{"role": "user", "content": prompt}],
        )
    except Exception as e:  # 크레딧 소진·한도는 다음 경로로
        if QUOTA_PAT.search(str(e)):
            raise QuotaError(str(e)[:400])
        raise RouteError(str(e)[:400])
    return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")


PROVIDERS = {"claude": call_claude, "codex": call_codex, "agy": call_agy, "claude_api": call_claude_api}


# ---------------------------------------------------------------- JSON
def extract_json(text: str):
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        m = re.search(r"(\{.*\}|\[.*\])", t, re.S)
        if not m:
            raise ValueError("응답에서 JSON을 찾지 못함")
        return json.loads(m.group(1))


def validate(obj, schema: dict) -> None:
    try:
        import jsonschema
        jsonschema.validate(obj, schema)
        return
    except ImportError:
        pass
    if schema.get("type") == "object":
        if not isinstance(obj, dict):
            raise ValueError("객체가 아님")
        missing = [k for k in schema.get("required", []) if k not in obj]
        if missing:
            raise ValueError(f"필수 키 누락: {missing}")


def with_schema(prompt: str, schema: dict | None) -> str:
    if not schema:
        return prompt
    return (prompt + "\n\n---\n출력 형식: 아래 JSON 스키마를 만족하는 JSON 하나만 출력한다. "
            "설명, 코드펜스, 다른 문장은 쓰지 않는다.\n" + json.dumps(schema, ensure_ascii=False))


# ---------------------------------------------------------------- core
def routes_for(tier: str, prompt: str) -> list[dict]:
    cfg = load_models()
    routes = [r for r in cfg["tiers"][tier] if r.get("model")]
    if est_tokens(prompt) > cfg.get("long_input_tokens", 100000):
        routes = [r for r in routes if r["provider"] == "agy"]  # 긴 입력은 Gemini로만
    return routes


def ai_call(prompt: str, tier: str = "low", schema: dict | None = None, retries: int = 1):
    """등급에 맞는 경로를 순서대로 시도한다. schema가 있으면 검증된 JSON(dict/list)을 돌려준다."""
    full = WORKER_PREFIX + with_schema(prompt, schema)
    errors = []
    for r in routes_for(tier, full):
        name = f"{r['provider']}:{r['model']}"
        for attempt in range(retries + 1):
            tmp = tempfile.mkdtemp(prefix="ai_call_")
            try:
                text = PROVIDERS[r["provider"]](r["model"], full, tmp)
                if schema is None:
                    return text.strip()
                obj = extract_json(text)
                validate(obj, schema)
                return obj
            except QuotaError as e:
                log(f"[한도] {name} → 다음 경로")
                errors.append(f"{name}: quota {e}")
                break
            except RouteError as e:
                msg = str(e)
                errors.append(f"{name}: {msg}")
                if msg.startswith("SKIP"):
                    break
                log(f"[오류] {name} 시도 {attempt + 1}: {msg[:160]}")
            except (ValueError, json.JSONDecodeError) as e:
                errors.append(f"{name}: 형식 {e}")
                log(f"[형식] {name} 시도 {attempt + 1}: {e}")
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
    raise RuntimeError("모든 경로 실패:\n" + "\n".join(errors))


def render(template: str, item) -> str:
    raw = json.dumps(item, ensure_ascii=False) if not isinstance(item, str) else item
    out = template.replace("{item}", raw)
    if isinstance(item, dict):
        for k, v in item.items():
            out = out.replace("{" + k + "}", v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))
    return out


def run_batch(items: list, template: str, tier: str = "low", schema: dict | None = None,
              out_path: str | None = None, workers: int = 3) -> list:
    """items를 병렬로 처리한다. out_path(JSONL)가 있으면 이미 끝난 항목은 건너뛰어 이어서 할 수 있다."""
    if out_path:
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    done = {}
    if out_path and Path(out_path).exists():
        for line in Path(out_path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                if "error" not in rec:
                    done[rec["index"]] = rec
    lock = threading.Lock()
    results = dict(done)

    def work(i, item):
        try:
            res = {"index": i, "result": ai_call(render(template, item), tier, schema)}
        except Exception as e:
            res = {"index": i, "error": str(e)[:500]}
        if out_path:
            with lock, open(out_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(res, ensure_ascii=False) + "\n")
        return res

    todo = [(i, it) for i, it in enumerate(items) if i not in done]
    log(f"배치: 전체 {len(items)} / 남은 {len(todo)} / 등급 {tier} / 동시 {workers}")
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(work, i, it) for i, it in todo]
        for n, f in enumerate(as_completed(futs), 1):
            r = f.result()
            results[r["index"]] = r
            if n % 10 == 0 or n == len(todo):
                log(f"  진행 {n}/{len(todo)}")
    return [results[i] for i in sorted(results)]


# ---------------------------------------------------------------- CLI
def _read_items(path: str) -> list:
    text = Path(path).read_text(encoding="utf-8")
    items = []
    for line in text.splitlines():
        if line.strip():
            try:
                items.append(json.loads(line))
            except json.JSONDecodeError:
                items.append(line)
    return items


def main() -> None:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="구독 CLI 통합 AI 호출")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("test", help="등급별 경로 점검")
    a = sub.add_parser("ask")
    a.add_argument("prompt", nargs="?")
    a.add_argument("--file")
    a.add_argument("--tier", default="low", choices=["low", "mid", "high"])
    a.add_argument("--schema")
    b = sub.add_parser("batch")
    b.add_argument("--template", required=True)
    b.add_argument("--input", required=True)
    b.add_argument("--out", required=True)
    b.add_argument("--tier", default="low", choices=["low", "mid", "high"])
    b.add_argument("--schema")
    b.add_argument("--workers", type=int, default=3)
    b.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.cmd == "test":
        cfg = load_models()
        for tier, routes in cfg["tiers"].items():
            for r in routes:
                name = f"{tier:4} {r['provider']}:{r['model']}"
                if not r.get("model"):
                    print(f"[건너뜀] {name}  ({r.get('note', '')})")
                    continue
                tmp = tempfile.mkdtemp(prefix="ai_call_")
                try:
                    out = PROVIDERS[r["provider"]](r["model"], "Reply with exactly: OK", tmp).strip()
                    print(f"[{'성공' if 'OK' in out else '응답이상'}] {name}  → {out[:40]!r}")
                except RouteError as e:
                    tag = "건너뜀" if str(e).startswith("SKIP") else "실패"
                    print(f"[{tag}] {name}  → {str(e)[:120]}")
                except QuotaError:
                    print(f"[한도] {name}")
                finally:
                    shutil.rmtree(tmp, ignore_errors=True)
        return

    schema = json.loads(Path(args.schema).read_text(encoding="utf-8")) if args.schema else None
    if args.cmd == "ask":
        prompt = Path(args.file).read_text(encoding="utf-8") if args.file else args.prompt
        if not prompt:
            ap.error("prompt 또는 --file 필요")
        res = ai_call(prompt, args.tier, schema)
        print(json.dumps(res, ensure_ascii=False, indent=2) if schema else res)
        return

    template = Path(args.template).read_text(encoding="utf-8")
    items = _read_items(args.input)
    if args.dry_run:
        sample = render(template, items[0]) if items else ""
        tok = est_tokens(sample) * len(items)
        print(f"항목 {len(items)}개 / 항목당 약 {est_tokens(sample)}토큰 / 합계 약 {tok}토큰")
        print("경로 순서:", [f"{r['provider']}:{r['model']}" for r in routes_for(args.tier, sample)])
        return
    res = run_batch(items, template, args.tier, schema, args.out, args.workers)
    fails = sum(1 for r in res if "error" in r)
    print(f"완료: 성공 {len(res) - fails} / 실패 {fails} → {args.out}")


if __name__ == "__main__":
    main()
