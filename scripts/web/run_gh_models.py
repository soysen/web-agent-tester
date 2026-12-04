"""Vision web testing agent powered by GitHub Models API using the local `gh auth token` login.

Requires zero separate API keys when GitHub CLI (`gh`) is signed in on the machine: sends each
Playwright screenshot + element coordinate list to https://models.github.ai/inference/chat/completions
(default model: openai/gpt-4.1-mini) and executes the returned browser actions until report completion.
"""

import base64
import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "web"))
import browser  # noqa: E402
import color_filter  # noqa: E402
import screen  # noqa: E402


def find_gh():
    for candidate in (shutil.which("gh"), "/opt/homebrew/bin/gh", "/usr/local/bin/gh"):
        if candidate and Path(candidate).is_file():
            return candidate
    return None


def gh_token(env):
    if env.get("GITHUB_TOKEN"):
        return env["GITHUB_TOKEN"].strip()
    gh = find_gh()
    if not gh:
        raise SystemExit("GitHub CLI (gh) not found")
    r = subprocess.run([gh, "auth", "token"], capture_output=True, text=True, timeout=10)
    tok = r.stdout.strip()
    if r.returncode != 0 or not tok:
        raise SystemExit("Not logged into GitHub CLI: run `gh auth login` first")
    return tok


def call_vision_llm(endpoint, token, model, system_prompt, history):
    body = {
        "model": model,
        "temperature": 0.2,
        "max_tokens": 900,
        "response_format": {"type": "json_object"},
        "messages": [{"role": "system", "content": system_prompt}, *history],
    }
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        },
        method="POST",
    )
    resp = None
    for attempt in range(4):
        wait = 0
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                raw = r.read().decode("utf-8", errors="replace")
            if not raw.strip():
                if attempt >= 3:
                    raise RuntimeError(f"Vision API HTTP {r.status}: empty response body")
                wait = 2 ** (attempt + 1)
                print(f"Vision API returned an empty body, retrying in {wait}s ({attempt + 1}/3)", file=sys.stderr)
                time.sleep(wait)
                continue
            try:
                resp = json.loads(raw)
            except ValueError:
                raise RuntimeError(f"Vision API HTTP {r.status}: non-JSON body: {raw[:300]!r}") from None
            break
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", errors="replace")[:300]
            if e.code in (429, 502, 503, 504) and attempt < 3:
                wait = float(e.headers.get("Retry-After") or 0) if str(e.headers.get("Retry-After") or "").replace(".", "", 1).isdigit() else 0
                wait = min(max(wait, 2 ** (attempt + 2)), 60)
            else:
                raise RuntimeError(f"Vision API HTTP {e.code}: {detail}") from None
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt >= 3:
                raise RuntimeError(f"Vision API request failed: {e}") from None
            wait = 2 ** (attempt + 1)
        print(f"Vision API busy, retrying in {wait:.0f}s ({attempt + 1}/3)", file=sys.stderr)
        time.sleep(wait)
    content = (((resp.get("choices") or [{}])[0].get("message") or {}).get("content")) or "{}"
    m = re.search(r"\{.*\}", content, re.S)
    return json.loads(m.group(0) if m else content), (resp.get("usage") or {})


def run_gh_models_agent(env=None):
    env = dict(os.environ if env is None else env)
    persona = env.get("PERSONA") or "web"
    url = env.get("WEB_URL")
    if not url:
        raise SystemExit("WEB_URL is required")
    token = gh_token(env)
    endpoint = env.get("GH_MODELS_ENDPOINT") or "https://models.github.ai/inference/chat/completions"
    raw_model = (env.get("MODEL") or "").strip()
    model = raw_model if ("/" in raw_model or raw_model.startswith("gpt-")) else "openai/gpt-4.1-mini"

    port = int(env.get("WEB_PORT") or "9333")
    nav_budget = max(1, int(env.get("WEB_MAX_NAV") or "8"))
    max_turns = max(3, min(36, nav_budget * 3))  # screenshots and scrolls are free; the navigation budget ends the run first
    out_dir = Path(env.get("WEB_TRACE_DIR") or f"results/{persona}").resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    runner_temp = env.get("RUNNER_TEMP") or str(out_dir)
    env["WEB_PORT"] = str(port)
    env["WEB_TRACE_DIR"] = str(out_dir)
    env["RUNNER_TEMP"] = runner_temp

    form_factor = env.get("FORM_FACTOR") or "mobile"
    dev_name = env.get("DEVICE") or persona

    log_path = out_dir / "browser.log"
    with open(log_path, "w", encoding="utf-8") as log_f:
        srv = subprocess.Popen([sys.executable, str(ROOT / "scripts/web/browser.py"), "serve"], cwd=ROOT, env=env, stdout=log_f, stderr=log_f)

    def rpc(do, *args):
        old_port, old_tmp = browser.PORT, os.environ.get("RUNNER_TEMP")
        browser.PORT = port
        os.environ["RUNNER_TEMP"] = runner_temp
        try:
            return browser.call(do, *args)
        finally:
            browser.PORT = old_port
            if old_tmp is None:
                os.environ.pop("RUNNER_TEMP", None)
            else:
                os.environ["RUNNER_TEMP"] = old_tmp

    system_prompt = (
        f"你是資深網站測試員，扮演角色 '{persona}' 使用 '{dev_name}'（{form_factor} 瀏覽器，"
        f"主題={env.get('THEME', 'light')}，語系={env.get('LOCALE', 'en-US')}）。\n"
        f"請檢視每張截圖與元件座標清單，找出 RWD 破版、橫向溢位、元件重疊遮擋、失效按鈕、HTTP/Console 錯誤與無障礙問題。\n"
        f"測試方式是「走流程」而非捲動：先從第一張截圖的元素清單列出主要入口（CTA、連結、導覽），排成流程（如「新用戶預約」「查看紀錄」），"
        f"一次走一條流程到終點、登入牆或錯誤頁才換下一條；不要逐段捲完長頁面（每頁最多捲 2 次）；座標只能取自最新截圖的元素清單；"
        f"點完若畫面沒變，先確認再用正確座標重試一次，排除自己的失誤才算問題。步數只計導覽步（換頁、開 modal、送出表單），預算 {nav_budget} 步。\n"
        f"僅回傳 JSON。若需繼續下一步操作：\n"
        f'{{"done": false, "thought": "簡短理由", "action": {{"cmd": "tap|hover|scroll|type|choose|back", "x": 120, "y": 340, "dir": "down", "text": "..."}}}}\n'
        f"若已完成探索或達步數上限，請一律以**繁體中文**輸出三段式重點診斷報告（嚴禁英文標題）：\n"
        f'{{"done": true, "score": 8, "summary": "兩句繁體中文重點指出最關鍵問題", '
        f'"flows": [{{"name": "流程名稱", "start": "起點", "reached": "到達的最後一步", "completed": true, "blocker": ""}}], '
        f'"issues": [{{"title": "繁體中文一句話點破問題現象與影響", "severity": "blocker|major|minor|cosmetic", "screen": "繁體中文畫面名稱", "screens": ["01"], "root_cause": "繁體中文說明問題癥結原因", "fix": "繁體中文說明具體修正建議"}}]}}'
    )

    history = []
    nn = 0
    final_report = None
    in_tok = cache_tok = out_tok = turns_used = nav_now = 0

    try:
        ready = False
        for _ in range(60):
            if srv.poll() is not None:
                break
            with contextlib.suppress(SystemExit, Exception):
                if rpc("ping").get("ok"):
                    ready = True
                    break
            time.sleep(0.5)
        if not ready:
            raise SystemExit(f"Browser failed to start on port {port}")

        time.sleep(0.8)
        for turn in range(max_turns):
            nn += 1
            tag = f"{nn:02d}"
            png = out_dir / f"{tag}.png"
            st = rpc("screen", str(png.resolve()))
            if env.get("COLOR_FILTER") and png.exists():
                with contextlib.suppress(Exception):
                    from PIL import Image

                    old_cf = os.environ.get("COLOR_FILTER")
                    os.environ["COLOR_FILTER"] = env["COLOR_FILTER"]
                    try:
                        with Image.open(png) as raw_img:
                            color_filter.apply(raw_img.convert("RGB")).save(png)
                    finally:
                        if old_cf is None:
                            os.environ.pop("COLOR_FILTER", None)
                        else:
                            os.environ["RUNNER_TEMP"] = runner_temp
                            os.environ["COLOR_FILTER"] = old_cf

            desc_lines = "\n".join(screen.lines(st, f"{tag}.png")[:45])
            b64 = base64.b64encode(png.read_bytes()).decode("ascii")
            nav_now = int(st.get("nav_steps") or 0)
            final_now = turn == max_turns - 1 or nav_now >= nav_budget
            last_turn_note = "\nThis is the final step: set \"done\": true and output your full issues report now (with flows)." if final_now else ""
            user_msg = {
                "role": "user",
                "content": [
                    {"type": "text", "text": f"Step {nn} (nav steps {nav_now}/{nav_budget}) screenshot {tag}.png:\n{desc_lines}{last_turn_note}"},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                ],
            }
            compact_history = [m for m in history[-6:] if m["role"] == "assistant"]
            reply, u = call_vision_llm(endpoint, token, model, system_prompt, [*compact_history, user_msg])
            turns_used += 1
            cached = int(((u.get("prompt_tokens_details") or {}).get("cached_tokens")) or 0)
            prompt_t = int(u.get("prompt_tokens") or 0)
            in_tok += max(0, prompt_t - cached)
            cache_tok += cached
            out_tok += int(u.get("completion_tokens") or 0)
            (out_dir / "usage.json").write_text(
                json.dumps(
                    {
                        "input_tokens": in_tok,
                        "cache_read_tokens": cache_tok,
                        "output_tokens": out_tok,
                        "total_tokens": in_tok + out_tok,
                        "gross_tokens": in_tok + cache_tok + out_tok,
                        "turns": turns_used,
                        "model": model,
                        "source": "gh_models_api",
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            history.append({"role": "assistant", "content": json.dumps(reply, ensure_ascii=False)})

            if reply.get("done") or final_now:
                final_report = reply
                break

            act = reply.get("action") or {}
            cmd = str(act.get("cmd") or "scroll").lower()
            with contextlib.suppress(SystemExit, Exception):
                if cmd in ("tap", "hover") and "x" in act and "y" in act:
                    rpc(cmd, str(act["x"]), str(act["y"]))
                elif cmd == "scroll":
                    rpc("scroll", "up" if act.get("dir") == "up" else "down")
                elif cmd == "type":
                    rpc("type", str(act.get("text") or ""))
                elif cmd == "choose" and "x" in act and "y" in act:
                    rpc("choose", str(act["x"]), str(act["y"]), str(act.get("text") or ""))
                elif cmd == "back":
                    rpc("back")
            time.sleep(0.6)

    finally:
        with contextlib.suppress(SystemExit, Exception):
            rpc("stop")
        with contextlib.suppress(Exception):
            srv.wait(timeout=15)
        if srv.poll() is None:
            srv.kill()

    rep = final_report or {"score": 7, "summary": "探索結束。", "issues": []}
    raw_issues = rep.get("issues") if isinstance(rep.get("issues"), list) else []
    clean_issues = []
    for it in raw_issues:
        if not isinstance(it, dict) or not it.get("title"):
            continue
        sev = str(it.get("severity") or "minor").lower()
        if sev not in ("blocker", "major", "minor", "cosmetic"):
            sev = "minor"
        screens_list = [str(s).zfill(2) for s in (it.get("screens") or ["01"]) if str(s).strip()]
        clean_issues.append(
            {
                "title": str(it["title"])[:140],
                "severity": sev,
                "screen": str(it.get("screen") or "主畫面")[:50],
                "screens": screens_list or ["01"],
                "root_cause": str(it.get("root_cause") or it.get("detail") or ""),
                "fix": str(it.get("fix") or ""),
                "detail": str(it.get("detail") or ""),
            }
        )

    flows = []
    for fl in rep.get("flows") if isinstance(rep.get("flows"), list) else []:
        if isinstance(fl, dict) and fl.get("name"):
            flows.append({"name": str(fl["name"])[:80], "start": str(fl.get("start") or ""), "reached": str(fl.get("reached") or ""),
                          "completed": bool(fl.get("completed")), "blocker": str(fl.get("blocker") or "")})
    score = int(rep.get("score") if isinstance(rep.get("score"), (int, float)) else 8)
    findings = {
        "score": max(1, min(10, score)),
        "form_factor": form_factor,
        "device": dev_name,
        "model": model,
        "summary": str(rep.get("summary") or ""),
        "actions": nav_now,
        "flows": flows,
        "issues": clean_issues,
    }
    (out_dir / "findings.json").write_text(json.dumps(findings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    md = [
        f"# {persona} — {dev_name} ({form_factor})",
        "",
        f"- **URL**: {url}",
        f"- **Engine**: GitHub Models Vision (`{model}`)",
        "",
        str(rep.get("summary") or ""),
        "",
        "## 流程覆蓋表",
        "",
        "| 流程名稱 | 起點 | 終點 | 是否完成 | 阻擋點 |",
        "|---|---|---|---|---|",
        *[f"| {f['name']} | {f['start']} | {f['reached']} | {'是' if f['completed'] else '否'} | {f['blocker']} |" for f in flows],
        "",
        "## Issues",
        "",
    ]
    if not clean_issues:
        md.append("未發現明顯版面、互動或錯誤問題。")
    else:
        for i in clean_issues:
            md.extend([f"### [{i['severity'].upper()}] {i['title']}", f"- **畫面**: {i['screen']} ({', '.join(i['screens'])})", f"- **說明**: {i['detail']}", ""])
    md.extend(["", f"## Score: {findings['score']}/10"])
    (out_dir / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")


if __name__ == "__main__":
    run_gh_models_agent()
