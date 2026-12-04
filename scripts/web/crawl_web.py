"""Zero-model web explorer for Mobile and Desktop browsers (Playwright via scripts/web/browser.py).

Starts scripts/web/browser.py, explores safe navigation controls on the target URL, checks horizontal
RWD overflow, WCAG 2.5.8 touch/click targets, unnamed controls, console/page errors and HTTP 4xx/5xx
responses, and writes numbered screenshots, <NN>.xml, trace.json, findings.json and report.md.
"""

import contextlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "web"))
import a11y  # noqa: E402
import browser  # noqa: E402
import color_filter  # noqa: E402

UNSAFE_WORDS = re.compile(
    r"\b(delete|remove|destroy|logout|log out|sign out|pay|purchase|buy now|checkout|unsubscribe|"
    r"刪除|移除|登出|付款|結帳|購買|註銷)\b",
    re.I,
)


def screen_name(state, fallback):
    title = (state.get("title") or "").strip()
    if title:
        return title[:50]
    url = state.get("url") or ""
    path = url.split("://", 1)[-1].split("/", 1)[-1].strip("/")
    return ("/" + path)[:50] if path else fallback


def audit_screen(state, nn, seen_keys, issues):
    """Extracts deterministic RWD, accessibility and runtime findings in Traditional Chinese."""
    sname = screen_name(state, f"畫面 {nn}")
    w, h = int(state.get("w") or 390), int(state.get("h") or 844)
    overflow = int(state.get("overflow_x") or 0)
    if overflow > 4:
        key = ("overflow", sname)
        if key not in seen_keys:
            seen_keys.add(key)
            sev = "major" if overflow >= 24 else "minor"
            issues.append(
                {
                    "title": f"頁面發生橫向破版溢位 {overflow}px（視窗 {w}x{h}）",
                    "severity": sev,
                    "screen": sname,
                    "screens": [nn],
                    "root_cause": f"頁面容器或內部固定寬度元件之 scrollWidth（{w + overflow}px）超出視窗寬度（{w}px）達 {overflow}px。",
                    "fix": "檢查超出視窗寬度的區塊，改用 max-width: 100%、flex-wrap 或 overflow-x: auto 收納寬表格與圖片。",
                    "detail": f"內容寬度超出視窗 {overflow}px，導致出現水平捲軸或右側元件遭裁切。",
                }
            )

    a11y_line = a11y.web(state.get("elements") or [], w, h)
    if a11y_line:
        body = a11y_line.split(": ", 1)[-1]
        for part in body.split("; "):
            kind_key = "noname" if "with no name" in part else "small"
            key = (kind_key, sname)
            if key not in seen_keys:
                seen_keys.add(key)
                label = (
                    f"互動按鈕缺少無障礙名稱（{sname}）"
                    if kind_key == "noname"
                    else f"點擊目標小於 24px，違反 WCAG 2.5.8 規範（{sname}）"
                )
                issues.append(
                    {
                        "title": label,
                        "severity": "minor",
                        "screen": sname,
                        "screens": [nn],
                        "root_cause": (
                            f"純圖示或自訂控制項未提供文字或 aria-label（座標明細：{part}）。"
                            if kind_key == "noname"
                            else f"可點擊元件尺寸小於 24x24 CSS px，手指或游標容易誤觸（明細：{part}）。"
                        ),
                        "fix": (
                            "為所有圖示按鈕（如關閉 ×、下拉箭頭、回到頂端）補上明確的 aria-label 屬性。"
                            if kind_key == "noname"
                            else "增加按鈕的內距（padding）或設定 min-height: 44px（至少 >= 24px）以符合無障礙規範。"
                        ),
                        "detail": f"自動檢測座標與尺寸明細：{part}",
                    }
                )

    for ev in state.get("events") or ():
        if ev.startswith("a new tab opened"):
            continue
        if ev.startswith("dev error overlay dismissed"):
            key = ("overlay", ev[:120])
            if key not in seen_keys:
                seen_keys.add(key)
                issues.append(
                    {
                        "title": f"開發環境錯誤浮層（已自動關閉，未阻擋測試）：{ev.split('): ', 1)[-1][:90]}",
                        "severity": "minor",
                        "screen": sname,
                        "screens": [nn],
                        "root_cause": f"開發伺服器（React/webpack/Vite/Next）在「{sname}」顯示全螢幕錯誤或警告浮層：{ev}",
                        "fix": "修正浮層所列的執行期錯誤或 React 警告；測試機制已自動隱藏浮層以免攔截點擊。",
                        "detail": ev,
                    }
                )
            continue
        norm = re.sub(r"\d+", "#", ev)[:120]
        key = ("event", norm)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        sev = "major" if ("page error:" in ev or "HTTP 5" in ev or "did not load" in ev) else "minor"
        zh_prefix = "執行期腳本錯誤" if "error:" in ev else ("伺服器回應失敗" if "HTTP " in ev else "頁面資源異常")
        issues.append(
            {
                "title": f"{zh_prefix}：{ev[:95]}",
                "severity": sev,
                "screen": sname,
                "screens": [nn],
                "root_cause": f"瀏覽器於「{sname}」攔截到網路或執行期錯誤：{ev}",
                "fix": "檢查對應 API 路由或靜態資源路徑是否正確部署，並在前端加上載入失敗的降級提示（Fallback UI）。",
                "detail": f"於「{sname}」載入或互動期間攔截到異常：{ev}",
            }
        )


def load_scenarios(path):
    """Reads the mock-data scenario list: [{id, name, path|url, local_storage, expect: {text, selector, absent_text},
    needs_login, skip}]. Returns (scenarios, error)."""
    if not path:
        return [], None
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [], f"WEB_SCENARIOS {path} could not be read: {e}"
    items = data.get("scenarios") if isinstance(data, dict) else data
    if not isinstance(items, list):
        return [], f"WEB_SCENARIOS {path} must hold a list of scenarios"
    out = []
    for i, sc in enumerate(items, 1):
        if isinstance(sc, dict):
            out.append(dict(sc, id=str(sc.get("id") or f"scenario-{i}")))
    return out, None


def scenario_target(base_url, sc):
    """The absolute address a scenario opens: its url, its path on the site under test, or the site itself."""
    return urljoin(base_url, sc.get("url") or sc.get("path") or "")


def judge_scenario(sc, loaded_ok, login_wall, has_auth, check):
    """One scenario's outcome: (status, reason) with status passed | failed | skipped | blocked_by_login."""
    if sc.get("skip"):
        return "skipped", str(sc["skip"] if sc["skip"] is not True else "marked skip in the scenario file")
    if login_wall:
        return "blocked_by_login", "the page asks for a login" + ("" if not has_auth else " although a saved session was loaded: it may be expired")
    if not loaded_ok:
        return "failed", "the page did not load"
    problems = []
    if check.get("missing_text"):
        problems.append("missing text: " + ", ".join(check["missing_text"]))
    if check.get("missing_selector"):
        problems.append("missing element: " + ", ".join(check["missing_selector"]))
    if check.get("unexpected_text"):
        problems.append("unexpected text: " + ", ".join(check["unexpected_text"]))
    return ("failed", "; ".join(problems)) if problems else ("passed", "")


def pick_controls(state, visited_labels, max_picks=4):
    """Picks safe, visible navigation/interactive buttons not yet clicked."""
    w, h = int(state.get("w") or 390), int(state.get("h") or 844)
    picks = []
    for e in state.get("elements") or ():
        if e.get("kind") != "button":
            continue
        name = (e.get("name") or e.get("value") or "").strip()
        if not name or len(name) > 60 or name.lower() in visited_labels:
            continue
        if UNSAFE_WORDS.search(name):
            continue
        cx = round(e["x"] + e["w"] / 2)
        cy = round(e["y"] + e["h"] / 2)
        if 4 <= cx <= w - 4 and 4 <= cy <= h - 4 and e["w"] >= 16 and e["h"] >= 16:
            picks.append((name, cx, cy, round(e["y"])))
            visited_labels.add(name.lower())
            if len(picks) >= max_picks:
                break
    return picks


def run_crawl(env=None):
    env = dict(os.environ if env is None else env)
    persona = env.get("PERSONA") or "web"
    url = env.get("WEB_URL")
    if not url:
        raise SystemExit("WEB_URL is required")
    port = int(env.get("WEB_PORT") or "9333")
    max_nav = int(env.get("WEB_MAX_NAV") or "4")
    out_dir = Path(env.get("WEB_TRACE_DIR") or f"results/{persona}")
    out_dir.mkdir(parents=True, exist_ok=True)
    env["WEB_PORT"] = str(port)
    env["WEB_TRACE_DIR"] = str(out_dir)

    log_path = out_dir / "browser.log"
    with open(log_path, "w", encoding="utf-8") as log_f:
        srv = subprocess.Popen([sys.executable, str(ROOT / "scripts/web/browser.py"), "serve"], cwd=ROOT, env=env, stdout=log_f, stderr=log_f)

    def rpc(do, *args):
        old_port = browser.PORT
        browser.PORT = port
        old_temp = os.environ.get("RUNNER_TEMP")
        if env.get("RUNNER_TEMP"):
            os.environ["RUNNER_TEMP"] = env["RUNNER_TEMP"]
        try:
            return browser.call(do, *args)
        finally:
            browser.PORT = old_port
            if old_temp is None:
                os.environ.pop("RUNNER_TEMP", None)
            else:
                os.environ["RUNNER_TEMP"] = old_temp

    nn = 0
    last_nav_steps = None
    issues = []
    seen_keys = set()
    visited_labels = set()
    visited_screens = []
    login_blocked = []
    scenario_results = []
    scenarios, scenario_error = load_scenarios(env.get("WEB_SCENARIOS"))
    extra_pages = env.get("WEB_PAGES", "").split()
    has_auth = False

    def note_login(tag, st):
        if st.get("login_required") and tag not in [t for t, _, _ in login_blocked]:
            name = screen_name(st, f"Screen {tag}")
            login_blocked.append((tag, name, st.get("url", "")))
            issues.append(
                {
                    "title": f"需要登入，已略過此頁後續巡檢：{name}",
                    "severity": "minor",
                    "screen": name,
                    "screens": [tag],
                    "root_cause": (
                        "此頁要求登入"
                        + ("，且已載入的登入狀態可能已過期（WEB_STORAGE_STATE）。" if has_auth else "，且未提供登入狀態（WEB_STORAGE_STATE）。")
                    ),
                    "fix": "以 `python3 scripts/web/browser.py save-auth <檔案>` 在有頭模式登入後儲存登入狀態，再以 WEB_STORAGE_STATE 指定；"
                    "未登入時其餘頁面與情境仍會繼續測試。",
                    "detail": f"blocked by login: {st.get('url', '')}",
                }
            )

    def capture():
        nonlocal nn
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
                        os.environ["COLOR_FILTER"] = old_cf
        if not st.get("error"):
            if isinstance(st.get("nav_steps"), (int, float)):
                last_nav_steps = int(st["nav_steps"])
            visited_screens.append((tag, screen_name(st, f"Screen {tag}"), st.get("url", ""), int(st.get("w") or 0), int(st.get("h") or 0)))
            audit_screen(st, tag, seen_keys, issues)
            note_login(tag, st)
        return tag, st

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
            detail = log_path.read_text(encoding="utf-8", errors="replace").strip()[-400:] if log_path.exists() else "browser failed to start"
            raise SystemExit(f"Browser failed to start on port {port}: {detail}")

        time.sleep(0.8)
        _, first = capture()
        has_touch = bool(first.get("has_touch", True))
        has_auth = first.get("auth") == "storage_state"
        if first.get("auth") == "missing_storage_state":
            issues.append(
                {
                    "title": "WEB_STORAGE_STATE 指定的登入狀態檔不存在，以未登入狀態測試",
                    "severity": "minor",
                    "screen": screen_name(first, "01"),
                    "screens": ["01"],
                    "root_cause": f"找不到檔案：{env.get('WEB_STORAGE_STATE')}",
                    "fix": "確認路徑，或用 browser.py save-auth 重新產生。",
                    "detail": "",
                }
            )
        note_login("01", first)

        if int(first.get("max") or 0) > 80:
            rpc("scroll", "down")
            time.sleep(0.5)
            capture()
            rpc("scroll", "up")
            time.sleep(0.4)

        _, home_state = capture() if nn > 1 else ("01", first)
        controls = [] if home_state.get("login_required") else pick_controls(home_state, visited_labels, max_picks=max_nav)
        start_url = home_state.get("url") or url

        for name, cx, cy, _ in controls:
            if not has_touch:
                with contextlib.suppress(SystemExit, Exception):
                    rpc("hover", str(cx), str(cy))
                    time.sleep(0.25)
            with contextlib.suppress(SystemExit, Exception):
                rpc("tap", str(cx), str(cy))
                time.sleep(0.7)
            _, st = capture()
            cur_url = st.get("url") or ""
            if cur_url and cur_url != start_url:
                with contextlib.suppress(SystemExit, Exception):
                    rpc("back")
                    time.sleep(0.5)
                if (st.get("tabs") or 1) == 1:
                    with contextlib.suppress(SystemExit, Exception):
                        rpc("url", start_url)
                        time.sleep(0.5)

        for page_url in extra_pages:
            target = urljoin(start_url, page_url)
            res = rpc("url", target)
            if isinstance(res, dict) and res.get("error"):
                issues.append(
                    {
                        "title": f"WEB_PAGES 的頁面無法開啟：{page_url}",
                        "severity": "minor",
                        "screen": page_url,
                        "screens": [],
                        "root_cause": res["error"],
                        "fix": "只能開啟受測網站（同網域）的網址。",
                        "detail": res["error"],
                    }
                )
                continue
            time.sleep(0.6)
            capture()

        if scenario_error:
            issues.append(
                {
                    "title": "情境檔無法讀取，未執行任何情境",
                    "severity": "major",
                    "screen": "scenarios",
                    "screens": [],
                    "root_cause": scenario_error,
                    "fix": "確認 WEB_SCENARIOS 指向的 JSON 檔存在且格式為情境陣列。",
                    "detail": scenario_error,
                }
            )
        for sc in scenarios:
            result = {"id": sc["id"], "name": str(sc.get("name") or sc["id"]), "status": "skipped", "reason": "", "screen": None, "url": ""}
            scenario_results.append(result)
            if sc.get("skip"):
                result["status"], result["reason"] = judge_scenario(sc, True, False, has_auth, {})
                continue
            target = scenario_target(start_url, sc)
            result["url"] = target
            loaded_ok = True
            res = rpc("url", target)
            if isinstance(res, dict) and res.get("error"):
                result["status"], result["reason"] = "skipped", res["error"]
                continue
            time.sleep(0.6)
            if sc.get("local_storage"):
                rpc("storage", json.dumps(sc["local_storage"]))
                time.sleep(0.6)
            for label in sc.get("tap") or ():
                with contextlib.suppress(SystemExit, Exception):
                    cur = rpc("screen", str((out_dir / "_probe.png").resolve()))
                    for e in cur.get("elements") or ():
                        if e.get("kind") == "button" and (e.get("name") or "").strip().lower() == str(label).lower():
                            rpc("tap", str(round(e["x"] + e["w"] / 2)), str(round(e["y"] + e["h"] / 2)))
                            time.sleep(0.6)
                            break
            tag, st = capture()
            result["screen"] = tag
            if st.get("error"):
                loaded_ok = False
            check = rpc("check", json.dumps(sc.get("expect") or {}))
            result["status"], result["reason"] = judge_scenario(sc, loaded_ok, bool(st.get("login_required")), has_auth, check if isinstance(check, dict) else {})
            if result["status"] == "failed":
                issues.append(
                    {
                        "title": f"情境失敗：{result['name']}",
                        "severity": "major",
                        "screen": screen_name(st, tag),
                        "screens": [tag],
                        "root_cause": result["reason"],
                        "fix": "檢查該 mock 情境的資料或畫面實作是否符合預期。",
                        "detail": result["reason"],
                    }
                )
        with contextlib.suppress(OSError):
            (out_dir / "_probe.png").unlink()
            (out_dir / "_probe.xml").unlink()

    finally:
        with contextlib.suppress(SystemExit, Exception):
            rpc("stop")
        with contextlib.suppress(Exception):
            srv.wait(timeout=15)
        if srv.poll() is None:
            srv.kill()

    nav_steps = None
    nav_file = out_dir / "nav.json"
    if nav_file.is_file():
        with contextlib.suppress(OSError, ValueError):
            nav_data = json.loads(nav_file.read_text(encoding="utf-8"))
            if isinstance(nav_data, dict) and isinstance(nav_data.get("nav_steps"), (int, float)):
                nav_steps = int(nav_data["nav_steps"])
    if nav_steps is None:
        nav_steps = last_nav_steps if last_nav_steps is not None else nn

    order = {"blocker": 0, "major": 1, "minor": 2, "cosmetic": 3}
    issues.sort(key=lambda item: order.get(item.get("severity", "minor"), 2))
    penalty = sum(3 if i["severity"] == "blocker" else (2 if i["severity"] == "major" else 1) for i in issues)
    score = max(2, 10 - penalty)
    dev_label = env.get("DEVICE") or env.get("WEB_DEVICE") or persona
    ff = env.get("FORM_FACTOR") or ("desktop" if not first.get("has_touch", True) else "mobile")

    scenario_counts = {k: sum(1 for r in scenario_results if r["status"] == k) for k in ("passed", "failed", "skipped", "blocked_by_login")}
    scenario_counts["total"] = len(scenario_results)
    findings = {
        "score": score,
        "goal_reached": "yes" if visited_screens else "no",
        "actions": nav_steps,
        "form_factor": ff,
        "device": dev_label,
        "summary": (
            f"已完成 {nn} 個畫面巡檢，共發現 {len(issues)} 項問題（其中重大以上 {sum(1 for x in issues if x['severity'] in ('blocker', 'major'))} 項）。"
            if issues
            else f"已完成 {nn} 個畫面巡檢，未發現橫向破版、腳本錯誤或無障礙目標過小問題。"
        ),
        "login_blocked": [{"screen": t, "name": n, "url": u} for t, n, u in login_blocked],
        "scenarios": scenario_results,
        "scenario_summary": scenario_counts,
        "issues": [
            {
                "title": i["title"],
                "severity": i["severity"],
                "screen": i["screen"],
                "screens": i["screens"],
                "root_cause": i.get("root_cause", ""),
                "fix": i.get("fix", ""),
                "detail": i.get("detail", ""),
            }
            for i in issues
        ],
    }
    if scenario_results:
        findings["summary"] += (
            f" 情境 {scenario_counts['total']} 個：通過 {scenario_counts['passed']}、失敗 {scenario_counts['failed']}、"
            f"略過 {scenario_counts['skipped']}、需登入 {scenario_counts['blocked_by_login']}。"
        )
    (out_dir / "scenarios.json").write_text(json.dumps(scenario_results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "findings.json").write_text(json.dumps(findings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "usage.json").write_text(
        json.dumps(
            {
                "input_tokens": 0,
                "cache_read_tokens": 0,
                "output_tokens": 0,
                "total_tokens": 0,
                "gross_tokens": 0,
                "turns": 0,
                "model": "playwright-robot",
                "source": "zero-ai",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    sev_zh = {"blocker": "阻斷", "major": "重大", "minor": "次要", "cosmetic": "微瑕"}
    lines = [
        f"# {persona} 測試報告 — {dev_label}",
        "",
        f"- **受測網址**：{url}",
        f"- **執行模式**：極速巡檢（Playwright {first.get('engine', 'browser')} · 0 Token）",
        f"- **重點結論**：{findings['summary']}",
        "",
        "## 問題重點清單",
        "",
    ]
    if not issues:
        lines.append("本次探索畫面未偵測到橫向溢位破版、HTTP/Console 錯誤或小於 24px 的點擊目標。")
        lines.append("")
    else:
        for item in issues:
            lines.extend(
                [
                    f"### [{sev_zh.get(item['severity'], item['severity'])}] {item['title']}",
                    f"- **發生畫面**：{item['screen']}（截圖 #{', #'.join(item['screens'])}）",
                    f"- **問題癥結**：{item.get('root_cause') or item['detail']}",
                    f"- **修正建議**：{item.get('fix') or '請檢查對應元件與資源狀態。'}",
                    "",
                ]
            )
    if scenario_results:
        icon = {"passed": "✅ 通過", "failed": "❌ 失敗", "skipped": "⏭️ 略過", "blocked_by_login": "🔒 需登入"}
        lines.extend(["## 情境覆蓋", "", "| 情境 | 結果 | 截圖 | 說明 |", "| --- | --- | --- | --- |"])
        for r in scenario_results:
            shot = f"#{r['screen']}" if r["screen"] else "-"
            lines.append(f"| {r['name']} (`{r['id']}`) | {icon[r['status']]} | {shot} | {r['reason'] or '-'} |")
        lines.append("")
    if login_blocked:
        lines.extend(["## 需登入而未能測試的頁面", "", *[f"- `#{t}` {n} `{u}`" for t, n, u in login_blocked], ""])
    lines.extend(
        [
            "## 已巡檢畫面紀錄",
            "",
            *[f"- `#{tag}` **{sname}**（`{w}x{h}` CSS px）`{surl}`" for tag, sname, surl, w, h in visited_screens],
            "",
            f"## 綜合評分：{score} / 10",
        ]
    )
    (out_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return findings


if __name__ == "__main__":
    run_crawl()
