"""Local visual web testing workbench for Mobile + Desktop browsers.

Usage:
  python3 scripts/studio.py [--port 8787] [--runs-dir runs] [--no-browser]

Opens a local UI on http://127.0.0.1:8787 where you enter a target URL, pick a test plan
and Mobile + Desktop browser personas, watch live screenshots as each device explores the
site (either via Instant Playwright Explorer with zero LLM keys, or via Claude Code AI
agents), compare Mobile vs Desktop findings side-by-side, and launch the interactive
screen path map (scripts/dashboard.py).
"""

import argparse
import atexit
import concurrent.futures
import contextlib
import datetime
import importlib.util
import json
import os
import re
import secrets
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse, urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import summarize  # noqa: E402

STUDIO_DIR = ROOT / "studio"
STATIC_FILES = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
    "/favicon.svg": ("favicon.svg", "image/svg+xml"),
    "/favicon.ico": ("favicon.ico", "image/x-icon"),
    "/apple-touch-icon.png": ("apple-touch-icon.png", "image/png"),
}
SAFE_ID = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,80}$")
SCREEN_FILE = re.compile(r"^(\d{1,4})\.(png|svg)$")

PLANS = [
    {
        "id": "explore",
        "name": "RWD 雙端版面探索",
        "description": "同時在手機與桌機瀏覽器探索主要導覽，檢測橫向溢位、截斷按鈕、Console 與 HTTP 錯誤。",
        "brief": "AGENT_BRIEF.md",
        "recommended_personas": ["tom", "amelie", "alex", "maya"],
    },
    {
        "id": "custom",
        "name": "自訂關鍵流程驗收",
        "description": "輸入指定任務（例如搜尋、註冊、加入購物車），驗證雙端流程是否皆能順利走完。",
        "brief": "AGENT_BRIEF.md",
        "recommended_personas": ["tom", "alex"],
    },
    {
        "id": "improve",
        "name": "UX 轉換與體驗健檢",
        "description": "套用 briefs/improve.md 記錄首屏清晰度、行動步數、猶豫點與最優先改善建議。",
        "brief": "briefs/improve.md",
        "recommended_personas": ["amelie", "alex", "ethan"],
    },
    {
        "id": "a11y",
        "name": "無障礙與視覺壓力測試",
        "description": "啟用高對比、減少動態與小斷點視窗，檢查 WCAG 2.5.8 (<24px 目標) 與無名稱控制項。",
        "brief": "AGENT_BRIEF.md",
        "recommended_personas": ["lena", "arjun", "ethan", "maya"],
    },
]


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def enriched_path():
    extra = ["/opt/homebrew/bin", "/usr/local/bin", str(Path.home() / ".local/bin"), str(Path.home() / ".gemini/antigravity/bin")]
    cur = os.environ.get("PATH", "")
    parts = [p for p in extra if p not in cur.split(os.pathsep)]
    return os.pathsep.join([*parts, cur]) if parts else cur


def find_bin(name):
    return shutil.which(name, path=enriched_path())


def gh_auth_account():
    gh = find_bin("gh")
    if not gh:
        return None
    with contextlib.suppress(Exception):
        r = subprocess.run([gh, "auth", "token"], capture_output=True, text=True, timeout=5)
        if r.returncode != 0 or not r.stdout.strip():
            return None
        r2 = subprocess.run([gh, "api", "user", "-q", ".login"], capture_output=True, text=True, timeout=5)
        return r2.stdout.strip() if (r2.returncode == 0 and r2.stdout.strip()) else "logged-in"
    return None


def ensure_macos_ca_bundle(dest_dir=None):
    """Exports macOS System Keychain root CAs so bundled Node.js / Python trust corporate TLS proxies."""
    if sys.platform != "darwin" or not shutil.which("security"):
        return None
    target_dir = Path(dest_dir) if dest_dir else (ROOT / ".venv")
    pem = target_dir / "macos-ca.pem"
    if pem.is_file() and pem.stat().st_size > 1024:
        return str(pem)
    keychains = [
        p
        for p in ("/System/Library/Keychains/SystemRootCertificates.keychain", "/Library/Keychains/System.keychain")
        if Path(p).exists()
    ]
    if not keychains:
        return None
    with contextlib.suppress(Exception):
        target_dir.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(["security", "find-certificate", "-a", "-p", *keychains], capture_output=True, text=True, timeout=15)
        if r.returncode == 0 and "BEGIN CERTIFICATE" in r.stdout:
            pem.write_text(r.stdout, encoding="utf-8")
            return str(pem)
    return None


def apply_tls_env(env, ca_pem=None):
    """Injects macOS Keychain CA bundle into Node.js (Playwright driver, Copilot) and Python urllib."""
    pem = ca_pem or ensure_macos_ca_bundle()
    if pem:
        env.setdefault("NODE_EXTRA_CA_CERTS", pem)
        env.setdefault("SSL_CERT_FILE", pem)
        env.setdefault("REQUESTS_CA_BUNDLE", pem)
    node_opts = env.get("NODE_OPTIONS", "")
    if "--use-system-ca" not in node_opts:
        env["NODE_OPTIONS"] = (node_opts + " --use-system-ca").strip()
    return env


def playwright_browsers_ready(py_exe):
    """Checks both the Python playwright package and that Chromium + WebKit binaries exist."""
    if not check_module(py_exe, "playwright"):
        return False
    code = (
        "import os; from playwright.sync_api import sync_playwright\n"
        "with sync_playwright() as p:\n"
        "    ok = os.path.exists(p.chromium.executable_path) and os.path.exists(p.webkit.executable_path)\n"
        "raise SystemExit(0 if ok else 1)\n"
    )
    with contextlib.suppress(Exception):
        r = subprocess.run([py_exe, "-c", code], capture_output=True, timeout=12)
        return r.returncode == 0
    return False


def active_python():
    """Prefers workspace .venv/bin/python when present so local Playwright installs stay isolated."""
    venv_py = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    return str(venv_py) if venv_py.exists() else sys.executable


def check_module(py_exe, mod_name):
    if py_exe == sys.executable:
        return importlib.util.find_spec(mod_name) is not None
    r = subprocess.run([py_exe, "-c", f"import {mod_name}"], capture_output=True, timeout=10)
    return r.returncode == 0


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write_json_atomic(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def load_web_personas():
    all_personas = read_json(ROOT / "personas.json", []) or []
    out = []
    for p in all_personas:
        if p.get("platform") != "web":
            continue
        d = p.get("device") or {}
        vp = d.get("viewport")
        vp_str = f"{int(vp['width'])}x{int(vp['height'])}" if isinstance(vp, dict) and "width" in vp and "height" in vp else ""
        ff = d.get("form_factor") or ("desktop" if "Desktop" in str(d.get("emulate", "")) else "mobile")
        engine = "WebKit (Safari)" if ("Safari" in d.get("name", "") or "iPhone" in d.get("emulate", "")) else "Chromium"
        out.append(
            {
                "id": p["id"],
                "form_factor": ff,
                "name": d.get("name") or d.get("emulate") or p["id"],
                "emulate": d.get("emulate", "iPhone 15"),
                "viewport": vp_str,
                "engine": engine,
                "theme": d.get("theme", "light"),
                "locale": p.get("locale", "en-US"),
                "geo": f"{(p.get('geo') or [25.033, 121.5654])[0]},{(p.get('geo') or [25.033, 121.5654])[1]}",
                "reduce_motion": bool(d.get("reduce_motion")),
                "increase_contrast": bool(d.get("increase_contrast")),
                "color_filter": d.get("color_filter") or "",
                "profile": p.get("profile", ""),
                "goal": p.get("goal", ""),
            }
        )
    return out


def normalize_issue_key(title):
    """Normalizes dynamic pixel/viewport numbers so equivalent issues match across Mobile and Desktop."""
    cleaned = re.sub(r"\(viewport\s+\d+x\d+\)", "", str(title or ""), flags=re.I)
    cleaned = re.sub(r"\bby\s+\d+\s*px\b", "by N px", cleaned, flags=re.I)
    return re.sub(r"\s+", " ", cleaned).strip().lower()


def build_cross_device(run_dir, persona_defs):
    """Compares findings across Mobile and Desktop personas of a run."""
    run_dir = Path(run_dir)
    p_by_id = {p["id"]: p for p in persona_defs}
    order = {"blocker": 0, "major": 1, "minor": 2, "cosmetic": 3}
    buckets = {}
    scores = {"mobile": [], "desktop": []}

    for sub in sorted(run_dir.glob("results-*")):
        pid = sub.name[len("results-") :]
        pdir = sub / "results" / pid
        findings = read_json(pdir / "findings.json")
        if not isinstance(findings, dict):
            continue
        meta = p_by_id.get(pid, {})
        ff = findings.get("form_factor") or meta.get("form_factor") or "mobile"
        sc = findings.get("score")
        if isinstance(sc, (int, float)):
            scores.setdefault(ff, []).append(float(sc))
        for issue in findings.get("issues") or ():
            if not isinstance(issue, dict) or not issue.get("title"):
                continue
            key = normalize_issue_key(issue["title"])
            b = buckets.setdefault(
                key,
                {
                    "title": issue["title"],
                    "severity": issue.get("severity", "minor"),
                    "screen": issue.get("screen", ""),
                    "root_cause": issue.get("root_cause") or issue.get("detail") or "",
                    "fix": issue.get("fix") or "",
                    "mobile_hits": [],
                    "desktop_hits": [],
                },
            )
            if not b["root_cause"] and (issue.get("root_cause") or issue.get("detail")):
                b["root_cause"] = issue.get("root_cause") or issue.get("detail") or ""
            if not b["fix"] and issue.get("fix"):
                b["fix"] = issue.get("fix") or ""
            if order.get(issue.get("severity", "minor"), 2) < order.get(b["severity"], 2):
                b["severity"] = issue.get("severity", "minor")
            hit = {"persona": pid, "device": meta.get("name", pid), "screens": issue.get("screens") or []}
            (b["desktop_hits"] if ff == "desktop" else b["mobile_hits"]).append(hit)

    items = []
    counts = {"both": 0, "mobile_only": 0, "desktop_only": 0}
    for b in buckets.values():
        has_m = bool(b["mobile_hits"])
        has_d = bool(b["desktop_hits"])
        scope = "both" if (has_m and has_d) else ("mobile_only" if has_m else "desktop_only")
        counts[scope] += 1
        items.append({**b, "scope": scope})
    items.sort(key=lambda x: (order.get(x["severity"], 2), 0 if x["scope"] != "both" else 1, x["title"]))

    avg_m = round(sum(scores["mobile"]) / len(scores["mobile"]), 1) if scores["mobile"] else None
    avg_d = round(sum(scores["desktop"]) / len(scores["desktop"]), 1) if scores["desktop"] else None
    return {"counts": counts, "avg_score": {"mobile": avg_m, "desktop": avg_d}, "items": items}


def extract_claude_usage(pdir):
    """Extracts token counts from Claude Code's agent-output.json if present."""
    if not pdir:
        return None
    for cand in (pdir / "agent-output.json", pdir.parent / "agent-output.json"):
        data = read_json(cand)
        if isinstance(data, list):
            data = next((m for m in reversed(data) if isinstance(m, dict) and m.get("type") == "result"), None)
        if isinstance(data, dict) and isinstance(data.get("usage"), dict):
            u = data["usage"]
            in_t = int(u.get("input_tokens") or 0) + int(u.get("cache_creation_input_tokens") or 0)
            cache_t = int(u.get("cache_read_input_tokens") or 0)
            out_t = int(u.get("output_tokens") or 0)
            usage = {
                "input_tokens": in_t,
                "cache_read_tokens": cache_t,
                "output_tokens": out_t,
                "total_tokens": in_t + out_t,
                "gross_tokens": in_t + cache_t + out_t,
                "turns": int(data.get("num_turns") or 0),
                "cost_usd": data.get("total_cost_usd"),
                "model": "claude",
                "source": "claude_json",
            }
            write_json_atomic(pdir / "usage.json", usage)
            return usage
    return None


def backfill_antigravity_usage(run_id, pid, pdir):
    """Matches historical Antigravity transcripts by run_id + persona when usage.json was not written yet."""
    if not pdir or not pdir.is_dir():
        return None
    brain = Path.home() / ".gemini" / "antigravity" / "brain"
    if not brain.is_dir():
        return None
    needle_run = str(run_id)
    needle_pid = f"results-{pid}"
    with contextlib.suppress(OSError):
        for d in sorted(brain.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)[:40]:
            tf = d / ".system_generated" / "logs" / "transcript.jsonl"
            if not tf.is_file():
                continue
            head = ""
            with open(tf, encoding="utf-8", errors="replace") as f:
                head = f.readline()
            if needle_run not in head or needle_pid not in head:
                continue
            in_tok = cache_tok = out_tok = turns = 0
            model_name = ""
            for raw in tf.read_text(encoding="utf-8", errors="replace").splitlines():
                if not raw.strip():
                    continue
                with contextlib.suppress(ValueError):
                    obj = json.loads(raw)
                    if "input_tokens" in obj or "output_tokens" in obj:
                        turns += 1
                        in_tok += int(obj.get("input_tokens") or 0)
                        cache_tok += int(obj.get("cache_read_tokens") or 0)
                        out_tok += int(obj.get("output_tokens") or 0)
                        if obj.get("model"):
                            model_name = str(obj["model"])
            if turns > 0:
                usage = {
                    "conversation_id": d.name,
                    "input_tokens": in_tok,
                    "cache_read_tokens": cache_tok,
                    "output_tokens": out_tok,
                    "total_tokens": in_tok + out_tok,
                    "gross_tokens": in_tok + cache_tok + out_tok,
                    "turns": turns,
                    "model": model_name or "antigravity",
                    "source": "antigravity_transcript",
                }
                write_json_atomic(pdir / "usage.json", usage)
                return usage
    return None


def resolve_persona_usage(run_id, pid, pdir, mode):
    if not pdir:
        return None
    u = read_json(pdir / "usage.json")
    if isinstance(u, dict):
        if u.get("conversation_id") and u.get("turns", 0) == 0:
            tf = Path.home() / ".gemini" / "antigravity" / "brain" / u["conversation_id"] / ".system_generated" / "logs" / "transcript.jsonl"
            if tf.is_file():
                u_back = backfill_antigravity_usage(run_id, pid, pdir)
                if u_back:
                    return u_back
        return u
    if mode in ("agent", "copilot"):
        u = extract_claude_usage(pdir)
        if u:
            return u
    if mode == "antigravity":
        u = backfill_antigravity_usage(run_id, pid, pdir)
        if u:
            return u
    if mode == "robot" and (pdir / "findings.json").is_file():
        return {"input_tokens": 0, "cache_read_tokens": 0, "output_tokens": 0, "total_tokens": 0, "gross_tokens": 0, "turns": 0, "model": "playwright-robot", "source": "zero-ai"}
    return None


def aggregate_usage(cards):
    in_t = cache_t = out_t = turns = 0
    has_data = False
    models = []
    for c in cards:
        u = c.get("usage")
        if not isinstance(u, dict):
            continue
        has_data = True
        in_t += int(u.get("input_tokens") or 0)
        cache_t += int(u.get("cache_read_tokens") or 0)
        out_t += int(u.get("output_tokens") or 0)
        turns += int(u.get("turns") or 0)
        if u.get("model") and u["model"] not in models:
            models.append(u["model"])
    gross = in_t + cache_t + out_t
    cache_rate = round(100.0 * cache_t / max(1, in_t + cache_t), 1) if (in_t + cache_t) > 0 else 0.0
    return {
        "available": has_data,
        "input_tokens": in_t,
        "cache_read_tokens": cache_t,
        "output_tokens": out_t,
        "total_tokens": in_t + out_t,
        "gross_tokens": gross,
        "cache_hit_rate": cache_rate,
        "turns": turns,
        "models": models,
    }


def build_chinese_summary(meta, cross, cards, token_usage):
    """Generates a concise Traditional Chinese executive digest pointing straight to core issues."""
    sev_zh = {"blocker": "阻斷", "major": "重大", "minor": "次要", "cosmetic": "微瑕"}
    scope_zh = {"both": "雙端共通", "mobile_only": "僅手機端", "desktop_only": "僅桌機端"}
    items = (cross or {}).get("items") or []
    counts = (cross or {}).get("counts") or {}
    avg = (cross or {}).get("avg_score") or {}

    blocker_n = sum(1 for x in items if x.get("severity") == "blocker")
    major_n = sum(1 for x in items if x.get("severity") == "major")
    minor_n = sum(1 for x in items if x.get("severity") in ("minor", "cosmetic"))

    flow_entries = []
    for c in cards or ():
        f_list = ((c.get("findings") or {}).get("flows")) or []
        if not isinstance(f_list, list):
            continue
        for fl in f_list:
            if isinstance(fl, dict) and fl.get("name"):
                flow_entries.append((c.get("persona") or "", fl))
    done_flows = sum(1 for _, fl in flow_entries if fl.get("completed") is True)

    lines = [
        f"# 雙端測試重點報告",
        "",
        f"- **受測網址**：{meta.get('url') or '(本機紀錄)'}",
        f"- **雙端評分**：手機端平均 **{avg.get('mobile') if avg.get('mobile') is not None else '—'} / 10** ｜ 桌機端平均 **{avg.get('desktop') if avg.get('desktop') is not None else '—'} / 10**",
        f"- **問題統計**：共 **{len(items)}** 項不重複問題（阻斷 {blocker_n} · 重大 {major_n} · 次要/微瑕 {minor_n}）",
        f"- **分佈範圍**：雙端共通 {counts.get('both', 0)} 項 ｜ 僅手機端 {counts.get('mobile_only', 0)} 項 ｜ 僅桌機端 {counts.get('desktop_only', 0)} 項",
    ]
    if flow_entries:
        lines.append(f"- **流程覆蓋**：完成 **{done_flows} / {len(flow_entries)}** 條關鍵流程")
    if token_usage.get("available"):
        lines.append(
            f"- **Token 消耗**：淨計費 **{token_usage['total_tokens']:,}** tokens（新增輸入 {token_usage['input_tokens']:,} + 輸出 {token_usage['output_tokens']:,}）｜ 快取命中讀取 {token_usage['cache_read_tokens']:,} tokens（快取率 {token_usage['cache_hit_rate']}%，共 {token_usage['turns']} 回合）"
        )
    if flow_entries:
        esc = lambda s: str(s or "").replace("|", "\\|").replace("\n", " ").strip()
        lines.extend(["", "## 流程覆蓋摘要", "", "| 裝置 | 流程名稱 | 起點 → 終點 | 狀態 | 阻擋點 |", "| --- | --- | --- | --- | --- |"])
        for pid, fl in flow_entries:
            route = f"{esc(fl.get('start'))} → {esc(fl.get('reached'))}".strip(" →") or "—"
            status = "完成" if fl.get("completed") is True else "未完成"
            blocker = esc(fl.get("blocker")) or "—"
            lines.append(f"| {esc(pid)} | {esc(fl.get('name'))} | {route} | {status} | {blocker} |")
    lines.extend(["", "## 優先處理重點問題", ""])
    if not items:
        lines.append("目前已完成探索之裝置均未回報版面破版、阻斷錯誤或無障礙異常。")
    else:
        for idx, it in enumerate(items[:20], 1):
            sev = sev_zh.get(it.get("severity", "minor"), "次要")
            sc = scope_zh.get(it.get("scope", "both"), "")
            hits = [
                f"{h['persona']}(#{',#'.join(h['screens'])})" if h.get("screens") else h["persona"]
                for h in (it.get("mobile_hits") or []) + (it.get("desktop_hits") or [])
            ]
            lines.append(f"{idx}. **[{sev} · {sc}] {it['title']}** — 畫面：{it.get('screen') or '主畫面'}（命中：{', '.join(hits)}）")
            if it.get("root_cause"):
                lines.append(f"   - 癥結：{it['root_cause']}")
            if it.get("fix"):
                lines.append(f"   - 修正：{it['fix']}")
    return "\n".join(lines) + "\n"


def extract_screen_events(trace):
    """Maps screen tag ('01', '02', ...) to Traditional Chinese action label and hotspot coordinates."""
    if not isinstance(trace, dict):
        return {}
    out = {}
    dir_zh = {"UP": "向下捲動瀏覽", "DOWN": "向上捲動回看", "LEFT": "向左滑動", "RIGHT": "向右滑動"}
    for step in trace.get("steps") or []:
        if not isinstance(step, dict):
            continue
        act = step.get("action") or {}
        ev = step.get("evidence") or {}
        scr = str(ev.get("screen") or "").strip()
        if not scr:
            continue
        kind = act.get("kind") or ""
        label = ""
        if kind in ("tapOn", "longPressOn"):
            tgt = act.get("target") or {}
            txt = str(tgt.get("text") or "").strip()
            pt = ev.get("point")
            prefix = "長按" if kind == "longPressOn" else "點擊"
            if txt:
                short = (txt[:28] + "…") if len(txt) > 28 else txt
                label = f"{prefix}「{short}」"
            elif isinstance(pt, list) and len(pt) == 2:
                label = f"{prefix}座標 ({pt[0]}, {pt[1]})"
            else:
                label = f"{prefix}互動元件"
        elif kind == "swipe":
            label = dir_zh.get(str(act.get("direction") or "UP"), "滑動瀏覽")
        elif kind == "inputText":
            label = "於輸入框填入測試文字"
        elif kind == "pressKey":
            k = str(act.get("key") or "")
            label = "返回上一頁" if k == "Back" else f"按下 {k or 'Enter'} 鍵"
        elif kind == "launchApp":
            app_url = str(act.get("appId") or "")
            label = f"導向網址 {app_url[:42]}" if app_url else "重新載入頁面"
        if not label:
            continue
        entry = {"kind": kind, "label": label}
        if isinstance(ev.get("point"), list) and len(ev["point"]) == 2:
            entry["point"] = ev["point"]
        if isinstance(ev.get("bounds"), list) and len(ev["bounds"]) == 4:
            entry["bounds"] = ev["bounds"]
        if isinstance(ev.get("from"), list) and len(ev["from"]) == 2:
            entry["from"] = ev["from"]
        if isinstance(ev.get("to"), list) and len(ev["to"]) == 2:
            entry["to"] = ev["to"]
        if isinstance(ev.get("size"), list) and len(ev["size"]) == 2:
            entry["size"] = ev["size"]
        out[scr] = entry
    return out


class StudioManager:
    """Manages local test runs, environment setup, and optional dashboard.py map server."""

    def __init__(self, runs_root):
        self.runs_root = Path(runs_root).resolve()
        self.runs_root.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.active_procs = {}  # run_id -> list of Popen
        self.cancelled = set()
        self.runtime_states = {}  # run_id -> dict
        self.setup_state = {"status": "idle", "log": ""}
        self.map_servers = {}  # run_id -> (Popen, port)

    def doctor(self):
        py = active_python()
        has_pw = playwright_browsers_ready(py)
        has_pil = check_module(py, "PIL")
        claude_path = find_bin("claude")
        copilot_path = find_bin("copilot")
        agy_bridge = bool(os.environ.get("ANTIGRAVITY_LS_ADDRESS") and os.environ.get("ANTIGRAVITY_CSRF_TOKEN"))
        gh_user = gh_auth_account()
        has_key = any(bool(os.environ.get(k)) for k in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "LLM_API_KEY"))
        return {
            "python": py,
            "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            "using_venv": ".venv" in py,
            "playwright": has_pw,
            "pillow": has_pil,
            "antigravity_bridge": agy_bridge,
            "copilot_cli": bool(copilot_path),
            "gh_authenticated": bool(gh_user),
            "gh_account": gh_user or "",
            "claude_cli": bool(claude_path),
            "api_key_in_env": has_key,
            "setup": dict(self.setup_state),
        }

    def start_setup(self):
        with self.lock:
            if self.setup_state["status"] == "running":
                return dict(self.setup_state)
            self.setup_state = {"status": "running", "log": "Creating isolated .venv and installing Playwright + Pillow...\n"}

        def worker():
            def append(line):
                with self.lock:
                    self.setup_state["log"] = (self.setup_state["log"] + line)[-8000:]

            try:
                venv_dir = ROOT / ".venv"
                if not venv_dir.exists():
                    r = subprocess.run([sys.executable, "-m", "venv", str(venv_dir)], cwd=ROOT, capture_output=True, text=True)
                    append(r.stdout + r.stderr)
                    if r.returncode != 0:
                        raise RuntimeError("Failed to create .venv")
                ca_pem = ensure_macos_ca_bundle(venv_dir)
                sub_env = apply_tls_env(dict(os.environ), ca_pem)
                if ca_pem:
                    append(f"Exported macOS System Keychain CAs -> {ca_pem}\n")
                py = active_python()
                for cmd in (
                    [py, "-m", "pip", "install", "-q", "--upgrade", "pip"],
                    [py, "-m", "pip", "install", "playwright", "pillow"],
                    [py, "-m", "playwright", "install", "chromium", "webkit"],
                ):
                    append(f"$ {' '.join(cmd)}\n")
                    p = subprocess.Popen(cmd, cwd=ROOT, env=sub_env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                    assert p.stdout is not None
                    for line in p.stdout:
                        append(line)
                    if p.wait() != 0:
                        raise RuntimeError(f"Command failed: {' '.join(cmd)}")
                with self.lock:
                    self.setup_state["status"] = "done"
                    self.setup_state["log"] += "\nPlaywright (Chromium + WebKit) and Pillow are ready!\n"
            except Exception as e:
                with self.lock:
                    self.setup_state["status"] = "failed"
                    self.setup_state["log"] += f"\nERROR: {e}\n"

        threading.Thread(target=worker, daemon=True).start()
        return dict(self.setup_state)

    def list_runs(self):
        items = []
        if not self.runs_root.exists():
            return items
        for d in sorted(self.runs_root.iterdir(), key=lambda p: p.name, reverse=True):
            if not d.is_dir():
                continue
            meta = read_json(d / "studio_run.json")
            if isinstance(meta, dict):
                if meta.get("mode") == "desktop_ai":
                    meta, _ = self.sync_agent_run(d, meta)
                with self.lock:
                    rt = self.runtime_states.get(d.name)
                if rt:
                    meta = {**meta, "status": rt.get("status", meta.get("status"))}
                items.append(meta)
            elif list(d.glob("results-*")):
                items.append(
                    {
                        "run_id": d.name,
                        "url": "(collected run)",
                        "mode": "collected",
                        "plan": "explore",
                        "status": "completed",
                        "created_at": "",
                        "personas": [p.name[len("results-") :] for p in sorted(d.glob("results-*"))],
                    }
                )
        return items[:40]

    def persona_folder(self, run_id, persona_id):
        if not SAFE_ID.match(str(run_id or "")) or not SAFE_ID.match(str(persona_id or "")):
            return None
        run_dir = (self.runs_root / run_id).resolve()
        if self.runs_root not in run_dir.parents:
            return None
        direct = run_dir / f"results-{persona_id}" / "results" / persona_id
        if direct.is_dir():
            return direct
        alt = run_dir / persona_id
        return alt if alt.is_dir() else direct

    def inspect_run(self, run_id):
        if not SAFE_ID.match(str(run_id or "")):
            return None
        run_dir = (self.runs_root / run_id).resolve()
        if self.runs_root not in run_dir.parents or not run_dir.is_dir():
            return None
        persona_defs = load_web_personas()
        p_by_id = {p["id"]: p for p in persona_defs}
        meta = read_json(run_dir / "studio_run.json") or {
            "run_id": run_id,
            "url": "",
            "mode": "collected",
            "plan": "explore",
            "status": "completed",
            "personas": [p.name[len("results-") :] for p in sorted(run_dir.glob("results-*"))],
        }
        agent_prompt = ""
        with self.lock:
            rt = dict(self.runtime_states.get(run_id) or {})
            p_states = dict((rt.get("persona_states") or {}))
        if meta.get("mode") == "desktop_ai":
            meta, p_states = self.sync_agent_run(run_dir, meta)
            pf = run_dir / "AGENT_PROMPT.md"
            if pf.is_file():
                agent_prompt = pf.read_text(encoding="utf-8")
        if rt.get("status"):
            meta["status"] = rt["status"]

        cards = []
        for pid in meta.get("personas") or []:
            pdir = self.persona_folder(run_id, pid)
            info = p_by_id.get(pid) or {"id": pid, "name": pid, "form_factor": "mobile", "engine": "Browser", "theme": "light", "locale": "en-US"}
            shots = []
            if pdir and pdir.is_dir():
                for f in sorted(pdir.iterdir()):
                    if SCREEN_FILE.match(f.name):
                        shots.append(f.name)
            trace = read_json(pdir / "trace.json") if pdir else None
            nav = read_json(pdir / "nav.json") if pdir else None
            findings = read_json(pdir / "findings.json") if pdir else None
            nav_steps = int(nav["nav_steps"]) if isinstance(nav, dict) and isinstance(nav.get("nav_steps"), (int, float)) else None
            nav_budget = (
                int(nav["nav_budget"])
                if isinstance(nav, dict) and isinstance(nav.get("nav_budget"), (int, float))
                else (int(meta["max_nav"]) if isinstance(meta.get("max_nav"), (int, float)) else None)
            )
            report_md = ""
            if pdir and (pdir / "report.md").is_file():
                with contextlib.suppress(OSError):
                    report_md = (pdir / "report.md").read_text(encoding="utf-8")
            err_tail = ""
            if pdir:
                for log_name in ("agent-errors.txt", "browser.log"):
                    lp = pdir / log_name
                    if not lp.is_file() and pdir.parent.is_dir():
                        lp = pdir.parent / log_name
                    if lp.is_file():
                        with contextlib.suppress(OSError):
                            err_tail = lp.read_text(encoding="utf-8", errors="replace").strip()[-500:]
                        if err_tail:
                            break
            st = p_states.get(pid) or ("done" if isinstance(findings, dict) else ("done" if meta["status"] == "completed" else "queued"))
            step_count = len((trace or {}).get("steps") or []) if isinstance(trace, dict) else len(shots)
            usage = resolve_persona_usage(run_id, pid, pdir, meta.get("mode", "robot"))
            cards.append(
                {
                    "persona": pid,
                    "device": info.get("name", pid),
                    "form_factor": (findings or {}).get("form_factor") or info.get("form_factor", "mobile"),
                    "viewport": info.get("viewport") or ("1440x900" if info.get("form_factor") == "desktop" else "Mobile"),
                    "engine": info.get("engine", "Browser"),
                    "theme": info.get("theme", "light"),
                    "locale": info.get("locale", "en-US"),
                    "status": st,
                    "screenshots": shots,
                    "latest_screen": shots[-1] if shots else None,
                    "steps": step_count,
                    "nav_steps": nav_steps,
                    "nav_budget": nav_budget,
                    "has_trace": bool(trace),
                    "screen_events": extract_screen_events(trace),
                    "usage": usage,
                    "findings": findings,
                    "report_md": report_md,
                    "log_tail": err_tail,
                }
            )

        cross = build_cross_device(run_dir, persona_defs)
        token_usage = aggregate_usage(cards)
        summary_zh = build_chinese_summary(meta, cross, cards, token_usage)
        has_any_trace = any(c["has_trace"] for c in cards)
        return {
            **meta,
            "agent_prompt": agent_prompt,
            "cards": cards,
            "summary_md": summary_zh,
            "cross_device": cross,
            "token_usage": token_usage,
            "has_map": has_any_trace,
        }

    def start_run(self, payload):
        url = str(payload.get("url") or "").strip()
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.netloc:
            raise ValueError("請輸入完整的 http:// 或 https:// 網址")

        persona_defs = {p["id"]: p for p in load_web_personas()}
        wanted = [str(p).strip() for p in (payload.get("personas") or []) if str(p).strip() in persona_defs]
        if not wanted:
            raise ValueError("請至少勾選一個 Mobile 或 Desktop 測試裝置")

        raw_mode = str(payload.get("mode") or "robot")
        mode = raw_mode if raw_mode in ("robot", "antigravity", "gh_models", "copilot", "agent", "desktop_ai") else "robot"
        py = active_python()
        if not playwright_browsers_ready(py):
            raise ValueError("尚未安裝完整 Playwright 瀏覽器引擎，請先點擊上方「一鍵安裝 Playwright 引擎」")
        if mode == "antigravity" and not (os.environ.get("ANTIGRAVITY_LS_ADDRESS") and os.environ.get("ANTIGRAVITY_CSRF_TOKEN")):
            raise ValueError("未偵測到 Antigravity 本機連線：請從 Antigravity 內建終端機啟動 studio.py，或改選 GitHub 視覺代理")
        if mode == "gh_models" and not gh_auth_account():
            raise ValueError("尚未登入 GitHub CLI：請先於終端機執行 `gh auth login`")
        if mode == "copilot" and not find_bin("copilot"):
            raise ValueError("尚未安裝 GitHub Copilot CLI：請改選「GitHub 視覺代理（沿用 gh 登入）」或執行 `npm install -g @github/copilot`")
        if mode == "agent" and not find_bin("claude"):
            raise ValueError("找不到 claude CLI：請改選 Antigravity、GitHub 視覺代理或極速巡檢模式")

        plan_id = str(payload.get("plan") or "explore")
        plan_obj = next((p for p in PLANS if p["id"] == plan_id), PLANS[0])
        custom_goal = str(payload.get("custom_goal") or "").strip()
        concurrency = max(1, min(6, int(payload.get("concurrency") or 2)))
        max_nav = max(1, min(20, int(payload.get("max_nav") or 8)))
        headed = bool(payload.get("headed"))
        model = str(payload.get("model") or "sonnet").strip()
        llm_base_url = str(payload.get("llm_base_url") or "").strip()
        llm_api_key = str(payload.get("llm_api_key") or "").strip()

        ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        run_id = f"web-{ts}"
        run_dir = self.runs_root / run_id
        if run_dir.exists():
            run_id = f"web-{ts}-{secrets.token_hex(2)}" if "secrets" in globals() else f"web-{ts}-2"
            run_dir = self.runs_root / run_id
        run_dir.mkdir(parents=True, exist_ok=True)

        brief_path = plan_obj["brief"]
        if plan_id == "custom" and custom_goal:
            base_brief = (ROOT / "AGENT_BRIEF.md").read_text(encoding="utf-8")
            custom_brief = run_dir / "custom_brief.md"
            custom_brief.write_text(
                f"{base_brief}\n\n## Custom Flow Goal (Priority #1)\n{custom_goal}\n",
                encoding="utf-8",
            )
            brief_path = str(custom_brief)

        meta = {
            "run_id": run_id,
            "url": url,
            "mode": mode,
            "plan": plan_id,
            "plan_name": plan_obj["name"],
            "custom_goal": custom_goal,
            "personas": wanted,
            "concurrency": concurrency,
            "headed": headed,
            "max_nav": max_nav,
            "status": "running",
            "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        if mode == "desktop_ai":
            meta["status"] = "waiting_agent"
            meta["brief"] = brief_path
            meta["model"] = ""
            for pid in wanted:
                (run_dir / f"results-{pid}" / "results" / pid).mkdir(parents=True, exist_ok=True)
            write_json_atomic(run_dir / "studio_run.json", meta)
            self.write_agent_prompt(run_dir, meta)
            return {**meta, "agent_prompt": (run_dir / "AGENT_PROMPT.md").read_text(encoding="utf-8")}
        write_json_atomic(run_dir / "studio_run.json", meta)

        with self.lock:
            self.active_procs[run_id] = []
            self.runtime_states[run_id] = {
                "status": "running",
                "persona_states": {pid: "queued" for pid in wanted},
            }

        def run_one(pid):
            with self.lock:
                if run_id in self.cancelled:
                    self.runtime_states[run_id]["persona_states"][pid] = "stopped"
                    return
                self.runtime_states[run_id]["persona_states"][pid] = "running"

            pdef = persona_defs[pid]
            p_out = run_dir / f"results-{pid}" / "results" / pid
            p_out.mkdir(parents=True, exist_ok=True)
            tmp_dir = Path(tempfile.mkdtemp(prefix=f"studio-{pid}-"))

            env = apply_tls_env(dict(os.environ))
            venv_bin = str(Path(py).parent)
            env["PATH"] = f"{venv_bin}{os.pathsep}{enriched_path()}"
            env.update(
                {
                    "PERSONA": pid,
                    "WEB_URL": url,
                    "WEB_PORT": str(free_port()),
                    "WEB_DEVICE": pdef["emulate"],
                    "WEB_VIEWPORT": pdef["viewport"],
                    "FORM_FACTOR": pdef["form_factor"],
                    "DEVICE": pdef["name"],
                    "THEME": pdef["theme"],
                    "LOCALE": pdef["locale"],
                    "GEO": pdef["geo"],
                    "REDUCE_MOTION": "true" if pdef["reduce_motion"] else "false",
                    "INCREASE_CONTRAST": "true" if pdef["increase_contrast"] else "false",
                    "COLOR_FILTER": pdef["color_filter"],
                    "BLOCK_HOSTS": "",
                    "WEB_IGNORE_HTTPS_ERRORS": "true",
                    "WEB_HEADED": "true" if headed else "false",
                    "WEB_MAX_NAV": str(max_nav),
                    "WEB_MAX_SCROLL": "2",
                    "WEB_TRACE_DIR": str(p_out),
                    "RUNNER_TEMP": str(tmp_dir),
                    "BRIEF": brief_path,
                    "MODEL": model,
                    "AGY_MODEL": model if model in ("flash_lite", "flash", "pro") else "flash",
                    "AGENT_CLI": "copilot" if mode == "copilot" else "claude",
                    "STUDIO_ZH": "1",
                }
            )
            if llm_base_url:
                env["LLM_BASE_URL"] = llm_base_url
            if llm_api_key:
                if llm_base_url:
                    env["LLM_API_KEY"] = llm_api_key
                else:
                    env["ANTHROPIC_API_KEY"] = llm_api_key

            try:
                if mode == "robot":
                    cmd = [py, str(ROOT / "scripts/web/crawl_web.py")]
                    proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                elif mode == "antigravity":
                    cmd = [py, str(ROOT / "scripts/web/run_antigravity.py")]
                    proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                elif mode == "gh_models":
                    cmd = [py, str(ROOT / "scripts/web/run_gh_models.py")]
                    proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                else:
                    work_dir = run_dir / f"results-{pid}"
                    for link_name in ("scripts", "briefs", "AGENT_BRIEF.md", "personas.json"):
                        dst = work_dir / link_name
                        if not dst.exists():
                            os.symlink(ROOT / link_name, dst)
                    cmd = ["bash", str(ROOT / "scripts/web/run_agent.sh")]
                    proc = subprocess.Popen(cmd, cwd=work_dir, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

                with self.lock:
                    self.active_procs.setdefault(run_id, []).append(proc)
                out_text, _ = proc.communicate()
                if out_text:
                    (p_out / "runner.log").write_text(out_text, encoding="utf-8")
                ok = proc.returncode == 0 and (p_out / "findings.json").is_file()
                with self.lock:
                    cur = "stopped" if run_id in self.cancelled else ("done" if ok else "failed")
                    self.runtime_states[run_id]["persona_states"][pid] = cur
            except Exception as e:
                (p_out / "browser.log").write_text(str(e), encoding="utf-8")
                with self.lock:
                    self.runtime_states[run_id]["persona_states"][pid] = "failed"
            finally:
                shutil.rmtree(tmp_dir, ignore_errors=True)

        def coordinator():
            try:
                with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
                    futures = [pool.submit(run_one, pid) for pid in wanted]
                    concurrent.futures.wait(futures)
                old_credit = os.environ.get("SUMMARY_CREDIT")
                os.environ["SUMMARY_CREDIT"] = "0"
                try:
                    r = subprocess.run([py, str(ROOT / "scripts/summarize.py"), str(run_dir)], cwd=ROOT, capture_output=True, text=True)
                    if r.returncode == 0 and r.stdout.strip():
                        (run_dir / "SUMMARY.md").write_text(r.stdout, encoding="utf-8")
                finally:
                    if old_credit is None:
                        os.environ.pop("SUMMARY_CREDIT", None)
                    else:
                        os.environ["SUMMARY_CREDIT"] = old_credit
                cross = build_cross_device(run_dir, list(persona_defs.values()))
                write_json_atomic(run_dir / "cross_device.json", cross)
                with self.lock:
                    p_states = self.runtime_states[run_id]["persona_states"]
                    final_status = (
                        "stopped"
                        if run_id in self.cancelled
                        else ("completed" if any(v == "done" for v in p_states.values()) else "failed")
                    )
                    self.runtime_states[run_id]["status"] = final_status
                    self.active_procs.pop(run_id, None)
                meta["status"] = final_status
                write_json_atomic(run_dir / "studio_run.json", meta)
            except Exception:
                with self.lock:
                    self.runtime_states[run_id]["status"] = "failed"

        threading.Thread(target=coordinator, daemon=True).start()
        return meta

    def build_agent_prompt(self, run_dir, meta):
        """A self-contained prompt for a desktop AI that can run shell commands in this checkout."""
        persona_defs = {p["id"]: p for p in load_web_personas()}
        py = active_python()
        venv_bin = str(Path(py).parent)
        run_rel = f"runs/{meta['run_id']}" if run_dir.parent == ROOT / "runs" else str(run_dir)
        storage = os.environ.get("WEB_STORAGE_STATE", "").strip()
        scenarios = os.environ.get("WEB_SCENARIOS", "").strip()
        brief = meta.get("brief") or "AGENT_BRIEF.md"
        goal = meta.get("custom_goal") or ""
        zh = "所有 findings.json 的 title/summary 與整份 report.md 請用繁體中文，直接指出核心問題與影響。"
        blocks = []
        for i, pid in enumerate(meta["personas"]):
            d = persona_defs[pid]
            trace = f"{run_dir}/results-{pid}/results/{pid}"
            env = {
                "PERSONA": pid, "WEB_URL": meta["url"], "WEB_PORT": str(9340 + i), "WEB_DEVICE": d["emulate"],
                "WEB_VIEWPORT": d["viewport"], "FORM_FACTOR": d["form_factor"], "DEVICE": d["name"], "THEME": d["theme"],
                "LOCALE": d["locale"], "GEO": d["geo"], "REDUCE_MOTION": "true" if d["reduce_motion"] else "false",
                "INCREASE_CONTRAST": "true" if d["increase_contrast"] else "false", "COLOR_FILTER": d["color_filter"],
                "BLOCK_HOSTS": "", "WEB_IGNORE_HTTPS_ERRORS": "true", "WEB_HEADED": "true" if meta.get("headed") else "false",
                "WEB_MAX_NAV": str(meta["max_nav"]), "WEB_MAX_SCROLL": "2", "WEB_TRACE_DIR": trace, "RUNNER_TEMP": f"{run_dir}/tmp-{pid}",
            }
            if storage:
                env["WEB_STORAGE_STATE"] = storage
            lines = "\n".join(f"export {k}={shlex.quote(v)}" for k, v in env.items())
            blocks.append(
                f"### 裝置 `{pid}` — {d['name']}（{d['form_factor']}）\n```bash\n"
                f"cd {ROOT}\nexport PATH={shlex.quote(venv_bin)}:$PATH\n{lines}\n"
                "mkdir -p \"$WEB_TRACE_DIR\" \"$RUNNER_TEMP\"\n"
                "python3 scripts/web/browser.py serve > \"$RUNNER_TEMP/browser.log\" 2>&1 &\n"
                "for _ in $(seq 1 60); do python3 scripts/web/browser.py ping >/dev/null 2>&1 && break; sleep 1; done\n```\n"
                f"結果資料夾：`{trace}`"
            )
        extra = []
        if storage:
            extra.append(f"- 已設定登入狀態 `WEB_STORAGE_STATE={storage}`（上面的環境變數已帶入），瀏覽器會以該登入身分開啟。")
        extra.append(
            "- 若 `screen.py` 輸出 `login_required`（頁面是登入牆）：不要嘗試猜測帳密；把它記為一項 finding，"
            "並在 findings.json 的 `login_blocked` 加上 `{\"screen\": \"NN\", \"name\": \"頁面名稱\", \"url\": \"...\"}`，然後繼續測試其他不需登入的頁面。"
        )
        if scenarios:
            extra.append(
                f"- 已設定情境檔 `WEB_SCENARIOS={scenarios}`：讀取該 JSON（`[{{id,name,path|url,local_storage,tap,expect,skip}}]`），"
                "逐一開啟、設定 local_storage、點擊 `tap` 指定的按鈕並檢查 `expect`（text / selector / absent_text）；"
                "結果寫進 findings.json 的 `scenarios`（每項含 id、name、status = passed|failed|skipped|blocked_by_login、reason）與 "
                "`scenario_summary`（passed/failed/skipped/blocked_by_login/total），並在 report.md 加一節「情境覆蓋」表格。"
            )
        goal_line = f"\n- 自訂任務目標（最優先）：{goal}" if goal else ""
        return f"""你是 QA 測試員。請在本機 repo 內，用真實瀏覽器（Playwright，由 scripts/web/browser.py 控制）測試下列網站，並把結果寫成儀表板能讀取的格式。你可以執行 shell 指令。

## 任務
- Repo：`{ROOT}`（所有指令都在此目錄執行）
- 受測網址：{meta['url']}
- 測試計畫：{meta['plan_name']}{goal_line}
- 裝置：{', '.join(meta['personas'])}（每個裝置各自獨立測一輪）
- 步數預算：每個裝置最多 {meta['max_nav']} 個「導覽步」（換頁/URL 改變、開 modal、送出表單）；捲動、展開 FAQ/accordion、截圖、hover 不計，但每頁最多捲動 2 次（瀏覽器會拒絕更多；每個動作後的輸出會顯示 `nav steps: n/{meta['max_nav']}`）
- Run ID：`{meta['run_id']}`，儀表板會自動偵測 `{run_rel}/` 下出現的結果。

## 先讀
`{ROOT}/{brief}`（任務說明、規則、報告格式；它裡面的 `results/<persona>/` 一律改為下方各裝置的「結果資料夾」）與 `personas.json` 裡對應的 persona。

## 測試方式：走流程，不要捲動看頁面
1. 第一張截圖後，用 `screen.py` 的元素清單列出所有主要入口（CTA、連結、導覽），排成有優先順序的「流程清單」（情境，例如「新用戶預約」「查看預約紀錄」「查設定教學」）。
2. 依序逐條流程走到終點、登入牆或錯誤頁，才換下一條；每條流程都要記錄「到達哪一步」與是否完成、阻擋點。
3. 長頁面不要逐段捲完：用元素清單與 overflow / a11y 警告抽查；首屏、主要 CTA、返回後狀態保留各檢查一次。
4. 點擊座標一律取自「最近一次」screen.py 輸出。點完若 URL/畫面沒變：先重新截圖確認，再用正確座標重試一次；確認不是自己的失誤才可記為問題。
5. 嚴格規則：每個動作後必須先看截圖才能做下一步，禁止連續捲動後才檢視。

## 操作瀏覽器（每個裝置各做一輪，做完再換下一個）
1. 在 shell 貼上該裝置的區塊以啟動瀏覽器（同一個 shell 工作階段內保留環境變數；若每次指令都是新 shell，請在每次指令前重新 export）。
2. 截圖 + 元素清單（NN = 01、02…，依序編號）：`python3 scripts/web/screen.py "$WEB_TRACE_DIR" 01`，讀取它寫出的 PNG 與印出的座標（CSS px）。
3. 動作：`bash scripts/web/gesture.sh tap X Y | hover X Y | scroll down|up | swipe X1 Y1 X2 Y2 | long-press X Y | back | enter | reload | choose X Y "option"`；輸入文字：`python3 scripts/web/type.py "text"`（先點欄位）。
4. 每個動作後都再截圖並檢視（`screen.py` 會列出溢位、Console/HTTP 錯誤、無障礙警告）。重點檢查：文字被截斷、按鈕在畫面外、固定列遮擋內容、橫向捲動、hover 選單、錯誤/空狀態、a11y。
5. 結束該裝置：`python3 scripts/web/browser.py stop`（會寫出 `trace.json`，儀表板用它顯示操作軌跡）。

{chr(10).join(blocks)}

## 補充規則
{chr(10).join(extra)}
- {zh}
- 不要修改 repo 內任何程式碼；只在各裝置的結果資料夾寫檔。

## 每個裝置必須產出（寫在結果資料夾內）
- `01.png`、`02.png`…（screen.py 產生）與 `trace.json`（browser.py stop 產生）
- `report.md`：5 行摘要、「流程覆蓋表」（`| 流程名稱 | 起點 | 終點 | 是否完成 | 阻擋點 |`，沒走到的流程也要列並說明原因）、依嚴重度排序的問題（截圖編號、重現步驟、實際/預期、severity）、裝置專屬版面問題、此 persona 的評分/10。
- `findings.json`（最後寫，儀表板以它判定該裝置完成）：
  `{{"score": 7, "goal_reached": "yes", "actions": 8, "flows": [{{"name": "新用戶預約", "start": "首頁", "reached": "預約成功頁", "completed": true, "blocker": ""}}], "form_factor": "mobile", "device": "裝置名稱", "summary": "一句話結論", "login_blocked": [], "issues": [{{"title": "...", "severity": "major", "screen": "05", "screens": ["05","06"], "root_cause": "", "fix": "", "detail": ""}}]}}`
  severity 只能是 blocker / major / minor / cosmetic。`actions` 只填導覽步數（動作輸出的 `nav steps` 計數，也寫在結果資料夾的 `nav.json`）；`flows` 每條流程一筆（name、start、reached、completed、blocker）。

## 全部裝置完成後的最後一步
```bash
cd {ROOT}
SUMMARY_CREDIT=0 python3 scripts/summarize.py {run_dir} > {run_dir}/SUMMARY.md
```
完成後儀表板會顯示「已完成」。回報每個裝置的分數與最重要的 3 個問題即可。
"""

    def write_agent_prompt(self, run_dir, meta):
        (run_dir / "AGENT_PROMPT.md").write_text(self.build_agent_prompt(run_dir, meta), encoding="utf-8")

    def regenerate_prompt(self, run_id):
        run_dir = self.run_dir_for(run_id)
        meta = read_json(run_dir / "studio_run.json")
        if not isinstance(meta, dict) or meta.get("mode") != "desktop_ai":
            raise ValueError("此紀錄不是 Desktop AI 模式")
        self.write_agent_prompt(run_dir, meta)
        return {"agent_prompt": (run_dir / "AGENT_PROMPT.md").read_text(encoding="utf-8")}

    def run_dir_for(self, run_id):
        if not SAFE_ID.match(str(run_id or "")):
            raise ValueError("Invalid run id")
        run_dir = (self.runs_root / run_id).resolve()
        if not run_dir.is_dir():
            raise ValueError("Run folder not found")
        return run_dir

    def sync_agent_run(self, run_dir, meta):
        """Derives waiting_agent -> running -> completed of a Desktop AI run from the files the agent writes."""
        states = {}
        for pid in meta.get("personas") or []:
            pdir = run_dir / f"results-{pid}" / "results" / pid
            if (pdir / "findings.json").is_file():
                states[pid] = "done"
            elif pdir.is_dir() and any(pdir.iterdir()):
                states[pid] = "running"
            else:
                states[pid] = "queued"
        if meta.get("status") in ("waiting_agent", "running"):
            vals = list(states.values())
            new = "completed" if vals and all(v == "done" for v in vals) else ("running" if any(v != "queued" for v in vals) else "waiting_agent")
            if new != meta["status"]:
                meta = {**meta, "status": new}
                if new == "completed":
                    if not (run_dir / "SUMMARY.md").is_file():
                        with contextlib.suppress(Exception):
                            r = subprocess.run([active_python(), str(ROOT / "scripts/summarize.py"), str(run_dir)], cwd=ROOT, capture_output=True, text=True, env={**os.environ, "SUMMARY_CREDIT": "0"})
                            if r.returncode == 0 and r.stdout.strip():
                                (run_dir / "SUMMARY.md").write_text(r.stdout, encoding="utf-8")
                    with contextlib.suppress(Exception):
                        write_json_atomic(run_dir / "cross_device.json", build_cross_device(run_dir, load_web_personas()))
                write_json_atomic(run_dir / "studio_run.json", meta)
        return meta, states

    def stop_run(self, run_id):
        with contextlib.suppress(ValueError):
            run_dir = self.run_dir_for(run_id)
            meta = read_json(run_dir / "studio_run.json")
            if isinstance(meta, dict) and meta.get("mode") == "desktop_ai" and meta.get("status") in ("waiting_agent", "running"):
                write_json_atomic(run_dir / "studio_run.json", {**meta, "status": "stopped"})
                return {"ok": True, "stopped": run_id}
        with self.lock:
            self.cancelled.add(run_id)
            procs = list(self.active_procs.get(run_id) or [])
        for p in procs:
            with contextlib.suppress(Exception):
                p.terminate()
        return {"ok": True, "stopped": run_id}

    def ensure_map_server(self, run_id):
        if not SAFE_ID.match(str(run_id or "")):
            raise ValueError("Invalid run id")
        run_dir = (self.runs_root / run_id).resolve()
        if not run_dir.is_dir():
            raise ValueError("Run folder not found")
        with self.lock:
            existing = self.map_servers.get(run_id)
            if existing and existing[0].poll() is None:
                return f"http://127.0.0.1:{existing[1]}/"
            port = free_port()
            py = active_python()
            proc = subprocess.Popen(
                [py, str(ROOT / "scripts/dashboard.py"), str(run_dir), "--port", str(port), "--no-browser"],
                cwd=ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            self.map_servers[run_id] = (proc, port)
        for _ in range(30):
            if proc.poll() is not None:
                out = proc.stdout.read() if proc.stdout else ""
                raise ValueError(out.strip() or "Failed to start screen map")
            with socket.socket() as s:
                if s.connect_ex(("127.0.0.1", port)) == 0:
                    return f"http://127.0.0.1:{port}/"
            time.sleep(0.15)
        return f"http://127.0.0.1:{port}/"

    def shutdown(self):
        with self.lock:
            procs = [p for plist in self.active_procs.values() for p in plist]
            maps = [p for p, _ in self.map_servers.values()]
            self.active_procs.clear()
            self.map_servers.clear()
        for p in (*procs, *maps):
            if p.poll() is None:
                with contextlib.suppress(Exception):
                    p.terminate()
        for p in (*procs, *maps):
            if p.poll() is None:
                with contextlib.suppress(Exception):
                    p.wait(timeout=2)
            if p.poll() is None:
                with contextlib.suppress(Exception):
                    p.kill()


def make_handler(manager):
    class Handler(BaseHTTPRequestHandler):
        server_version = "mobile-agent-testers-studio"

        def log_message(self, *args):
            pass

        def send(self, code, body, kind="application/json"):
            if isinstance(body, bytes):
                data = body
            elif kind == "application/json":
                data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            else:
                data = str(body).encode("utf-8")
            self.send_response(code)
            charset = "; charset=utf-8" if not kind.startswith("image/") else ""
            self.send_header("Content-Type", kind + charset)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            url = urlparse(self.path)
            q = parse_qs(url.query)
            if url.path in STATIC_FILES:
                fname, mime = STATIC_FILES[url.path]
                return self.send(200, (STUDIO_DIR / fname).read_bytes(), mime)
            if url.path == "/api/doctor":
                return self.send(200, manager.doctor())
            if url.path == "/api/personas":
                return self.send(200, {"personas": load_web_personas(), "plans": PLANS})
            if url.path == "/api/runs":
                return self.send(200, {"runs": manager.list_runs()})
            m_screen = re.match(r"^/api/runs/([a-zA-Z0-9._-]+)/screen$", url.path)
            if m_screen:
                run_id = m_screen.group(1)
                pid = (q.get("persona") or [""])[0]
                fname = (q.get("file") or [""])[0]
                ms = SCREEN_FILE.match(fname)
                pdir = manager.persona_folder(run_id, pid)
                if not ms or not pdir or not (pdir / fname).is_file():
                    return self.send(404, {"error": "screen not found"})
                mime = "image/png" if ms.group(2) == "png" else "image/svg+xml"
                return self.send(200, (pdir / fname).read_bytes(), mime)
            m_run = re.match(r"^/api/runs/([a-zA-Z0-9._-]+)$", url.path)
            if m_run:
                data = manager.inspect_run(m_run.group(1))
                return self.send(200, data) if data else self.send(404, {"error": "run not found"})
            return self.send(404, {"error": "not found"})

        def do_POST(self):
            if self.headers.get("X-Studio") != "1" or "application/json" not in (self.headers.get("Content-Type") or ""):
                return self.send(403, {"error": "refused"})
            url = urlparse(self.path)
            try:
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length) or b"{}") if length else {}
            except ValueError:
                return self.send(400, {"error": "invalid JSON"})

            try:
                if url.path == "/api/setup":
                    return self.send(200, manager.start_setup())
                if url.path == "/api/runs":
                    created = manager.start_run(body)
                    return self.send(200, created)
                m_stop = re.match(r"^/api/runs/([a-zA-Z0-9._-]+)/stop$", url.path)
                if m_stop:
                    return self.send(200, manager.stop_run(m_stop.group(1)))
                m_prompt = re.match(r"^/api/runs/([a-zA-Z0-9._-]+)/prompt$", url.path)
                if m_prompt:
                    return self.send(200, manager.regenerate_prompt(m_prompt.group(1)))
                m_map = re.match(r"^/api/runs/([a-zA-Z0-9._-]+)/map$", url.path)
                if m_map:
                    return self.send(200, {"map_url": manager.ensure_map_server(m_map.group(1))})
            except ValueError as e:
                return self.send(422, {"error": str(e)})
            return self.send(404, {"error": "not found"})

    return Handler


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--runs-dir", default=str(ROOT / "runs"))
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)

    manager = StudioManager(args.runs_dir)
    atexit.register(manager.shutdown)

    def _on_sigterm(signum, frame):
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, _on_sigterm)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(manager))
    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"Web Testing Studio ready at {url}  (Ctrl+C to stop)")
    if not args.no_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        manager.shutdown()
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
