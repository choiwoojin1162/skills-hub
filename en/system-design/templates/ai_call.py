"""ai_call.py — unified wrapper for calling AI through subscription CLIs (Claude Code, Codex, Antigravity).

Zero extra cost principle:
- Every default route runs within subscription quotas that are already paid for.
- The claude_api route uses only the monthly API credit included with Claude Max (requests stop when it runs out; nothing is billed).
  Keep the key only in this folder's .env. Never put it in global environment variables.
- ANTHROPIC_API_KEY / OPENAI_API_KEY / GEMINI_API_KEY are removed from the child process environment
  so the CLIs cannot accidentally switch to API billing mode.

Usage:
  python ai_call.py test                         # check each tier route with one short call
  python ai_call.py ask --tier low "question"         # single call
  python ai_call.py ask --tier mid --file p.md --schema s.json
  python ai_call.py batch --tier low --template t.md --input items.jsonl --out out.jsonl \
                         [--schema s.json] [--workers 3] [--dry-run]

In the template, {item} is replaced by one input line (a JSON string) and {field} by a field of that JSON.
In code:  from ai_call import ai_call, run_batch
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
# So it still works when copied into a project: use the file next to it if present, otherwise the hub original.
MODELS_PATH = next((p for p in (HERE / "models.json", HUB / "templates" / "models.json") if p.exists()),
                   HERE / "models.json")
ENV_PATH = next((p for p in (HERE / ".env", HERE.parent / ".env", HUB / ".env") if p.exists()), HUB / ".env")
TIMEOUT = 600
STRIP_ENV = (
    # Remove API keys so the CLIs cannot accidentally switch to API billing mode
    "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "CODEX_API_KEY",
    # Remove T3 Code Antigravity isolation variables so the agy CLI called inside T3 sees the user's real login (~/.gemini)
    "GEMINI_HOME", "ANTIGRAVITY_APP_DATA_DIR", "AGY_ACP_FORCE_FILE_STORAGE",
    "AGY_AUTH_AGY_PATH", "ANTIGRAVITY_AGENT",
)
QUOTA_PAT = re.compile(
    r"rate.?limit|usage.?limit|quota|429|limit reached|exceeded|capacity|resource.?exhausted|too many requests|credit",
    re.I,
)
CLAUDE_SYSTEM = "You are a precise batch worker. Follow the user's instructions exactly and output only what is asked."
# Prepended so global rules (AGENTS.md, etc.) do not leak into batch workers.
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
        raise RouteError(f"'{name}' CLI not found")
    return path


def est_tokens(text: str) -> int:
    # Conservative estimate for text that may contain Korean (roughly 1 token per 2 characters).
    return len(text) // 2 + 1


def run(cmd: list[str], stdin_text: str | None, cwd: str) -> str:
    try:
        kwargs = {"input": stdin_text} if stdin_text is not None else {"stdin": subprocess.DEVNULL}
        p = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8",
            errors="replace", cwd=cwd, env=child_env(), timeout=TIMEOUT, **kwargs,
        )
    except subprocess.TimeoutExpired:
        raise RouteError(f"Timed out ({TIMEOUT}s)")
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
        raise RouteError("codex output file missing")
    return out.read_text(encoding="utf-8")


def _check_agy_auth() -> None:
    """Quickly check the agy CLI login state once per process (avoids a 60-second OAuth wait when not logged in)."""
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
                    _agy_auth_state = (False, "SKIP: agy CLI not logged in (run 'agy' in a terminal and sign in)")
                else:
                    _agy_auth_state = (True, "")
            except subprocess.TimeoutExpired:
                _agy_auth_state = (True, "")  # If it was just network latency, decide during the real call
        ok, msg = _agy_auth_state
    if not ok:
        raise RouteError(msg)


def call_agy(model: str, prompt: str, tmp: str) -> str:
    _check_agy_auth()
    # agy does not take the prompt on stdin. Pass long Korean prompts as a file.
    (Path(tmp) / "prompt.md").write_text(prompt, encoding="utf-8")
    # Deny writes, commands, browser, and MCP on every run to make it read-only (--mode plan and --sandbox alone do not block file writes).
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
        raise RouteError("SKIP: ANTHROPIC_API_KEY not in .env")
    try:
        import anthropic  # Use only if installed. Never install automatically.
    except ImportError:
        raise RouteError("SKIP: anthropic package missing (pip install anthropic)")
    client = anthropic.Anthropic(api_key=key)
    try:
        msg = client.messages.create(
            model=model, max_tokens=8000, system=CLAUDE_SYSTEM,
            messages=[{"role": "user", "content": prompt}],
        )
    except Exception as e:  # Credit exhaustion or quota limits fall through to the next route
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
            raise ValueError("No JSON found in the response")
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
            raise ValueError("Not an object")
        missing = [k for k in schema.get("required", []) if k not in obj]
        if missing:
            raise ValueError(f"Missing required keys: {missing}")


def with_schema(prompt: str, schema: dict | None) -> str:
    if not schema:
        return prompt
    return (prompt + "\n\n---\nOutput format: output exactly one JSON that satisfies the schema below. "
            "Do not write explanations, code fences, or any other text.\n" + json.dumps(schema, ensure_ascii=False))


# ---------------------------------------------------------------- core
def routes_for(tier: str, prompt: str) -> list[dict]:
    cfg = load_models()
    routes = [r for r in cfg["tiers"][tier] if r.get("model")]
    if est_tokens(prompt) > cfg.get("long_input_tokens", 100000):
        routes = [r for r in routes if r["provider"] == "agy"]  # Long inputs go to Gemini only
    return routes


def ai_call(prompt: str, tier: str = "low", schema: dict | None = None, retries: int = 1):
    """Try the routes for the tier in order. If a schema is given, return validated JSON (dict/list)."""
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
                log(f"[quota] {name} → next route")
                errors.append(f"{name}: quota {e}")
                break
            except RouteError as e:
                msg = str(e)
                errors.append(f"{name}: {msg}")
                if msg.startswith("SKIP"):
                    break
                log(f"[error] {name} attempt {attempt + 1}: {msg[:160]}")
            except (ValueError, json.JSONDecodeError) as e:
                errors.append(f"{name}: format {e}")
                log(f"[format] {name} attempt {attempt + 1}: {e}")
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
    raise RuntimeError("All routes failed:\n" + "\n".join(errors))


def render(template: str, item) -> str:
    raw = json.dumps(item, ensure_ascii=False) if not isinstance(item, str) else item
    out = template.replace("{item}", raw)
    if isinstance(item, dict):
        for k, v in item.items():
            out = out.replace("{" + k + "}", v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))
    return out


def run_batch(items: list, template: str, tier: str = "low", schema: dict | None = None,
              out_path: str | None = None, workers: int = 3) -> list:
    """Process items in parallel. If out_path (JSONL) exists, finished items are skipped so the run can resume."""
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
    log(f"batch: total {len(items)} / remaining {len(todo)} / tier {tier} / workers {workers}")
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(work, i, it) for i, it in todo]
        for n, f in enumerate(as_completed(futs), 1):
            r = f.result()
            results[r["index"]] = r
            if n % 10 == 0 or n == len(todo):
                log(f"  progress {n}/{len(todo)}")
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
    ap = argparse.ArgumentParser(description="Unified AI calls through subscription CLIs")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("test", help="check routes for each tier")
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
                    print(f"[skipped] {name}  ({r.get('note', '')})")
                    continue
                tmp = tempfile.mkdtemp(prefix="ai_call_")
                try:
                    out = PROVIDERS[r["provider"]](r["model"], "Reply with exactly: OK", tmp).strip()
                    print(f"[{'ok' if 'OK' in out else 'bad reply'}] {name}  → {out[:40]!r}")
                except RouteError as e:
                    tag = "skipped" if str(e).startswith("SKIP") else "failed"
                    print(f"[{tag}] {name}  → {str(e)[:120]}")
                except QuotaError:
                    print(f"[quota] {name}")
                finally:
                    shutil.rmtree(tmp, ignore_errors=True)
        return

    schema = json.loads(Path(args.schema).read_text(encoding="utf-8")) if args.schema else None
    if args.cmd == "ask":
        prompt = Path(args.file).read_text(encoding="utf-8") if args.file else args.prompt
        if not prompt:
            ap.error("prompt or --file required")
        res = ai_call(prompt, args.tier, schema)
        print(json.dumps(res, ensure_ascii=False, indent=2) if schema else res)
        return

    template = Path(args.template).read_text(encoding="utf-8")
    items = _read_items(args.input)
    if args.dry_run:
        sample = render(template, items[0]) if items else ""
        tok = est_tokens(sample) * len(items)
        print(f"{len(items)} items / about {est_tokens(sample)} tokens per item / about {tok} tokens total")
        print("Route order:", [f"{r['provider']}:{r['model']}" for r in routes_for(args.tier, sample)])
        return
    res = run_batch(items, template, args.tier, schema, args.out, args.workers)
    fails = sum(1 for r in res if "error" in r)
    print(f"Done: {len(res) - fails} succeeded / {fails} failed → {args.out}")


if __name__ == "__main__":
    main()
