"""Drives scripts/web/browser.py through the local running Antigravity Desktop ConversationService.

Records live token usage from Antigravity's transcript.jsonl into <out_dir>/usage.json and instructs
the agent to write succinct Traditional Chinese bug reports pointing straight to key issues.
"""

import contextlib
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "web"))
import browser  # noqa: E402


def agy_post(ls_addr, csrf, method, payload, timeout=30):
    url = f"http://{ls_addr}/product.v1.ConversationService/{method}"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Connect-Protocol-Version": "1",
            "x-antigravity-csrf-token": csrf,
        },
        method="POST",
    )
    with opener.open(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def sync_transcript_usage(conv_id, out_dir):
    """Reads Antigravity's local transcript.jsonl for conv_id and writes <out_dir>/usage.json."""
    if not conv_id:
        return None
    tf = Path.home() / ".gemini" / "antigravity" / "brain" / conv_id / ".system_generated" / "logs" / "transcript.jsonl"
    if not tf.is_file():
        return None
    in_tok = cache_tok = out_tok = turns = 0
    model_name = ""
    with contextlib.suppress(OSError):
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
    if turns == 0:
        return None
    usage = {
        "conversation_id": conv_id,
        "input_tokens": in_tok,
        "cache_read_tokens": cache_tok,
        "output_tokens": out_tok,
        "total_tokens": in_tok + out_tok,
        "gross_tokens": in_tok + cache_tok + out_tok,
        "turns": turns,
        "model": model_name or "antigravity",
        "source": "antigravity_transcript",
    }
    with contextlib.suppress(OSError):
        (Path(out_dir) / "usage.json").write_text(json.dumps(usage, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return usage


def run_antigravity_agent(env=None):
    env = dict(os.environ if env is None else env)
    ls_addr = env.get("ANTIGRAVITY_LS_ADDRESS") or ""
    csrf = env.get("ANTIGRAVITY_CSRF_TOKEN") or ""
    if not ls_addr or not csrf:
        raise SystemExit(
            "Antigravity bridge env (ANTIGRAVITY_LS_ADDRESS) not found: start studio.py from inside Antigravity terminal."
        )

    persona = env.get("PERSONA") or "web"
    url = env.get("WEB_URL")
    if not url:
        raise SystemExit("WEB_URL is required")
    port = int(env.get("WEB_PORT") or "9333")
    max_actions = max(4, min(18, int(env.get("WEB_MAX_NAV") or "8")))
    out_dir = Path(env.get("WEB_TRACE_DIR") or f"results/{persona}").resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    runner_temp = env.get("RUNNER_TEMP") or str(out_dir)
    env["WEB_PORT"] = str(port)
    env["WEB_TRACE_DIR"] = str(out_dir)
    env["RUNNER_TEMP"] = runner_temp
    py_exe = sys.executable

    log_path = out_dir / "browser.log"
    with open(log_path, "w", encoding="utf-8") as log_f:
        srv = subprocess.Popen([py_exe, str(ROOT / "scripts/web/browser.py"), "serve"], cwd=ROOT, env=env, stdout=log_f, stderr=log_f)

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

    conv_id = None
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

        form_factor = env.get("FORM_FACTOR") or "mobile"
        dev_name = env.get("DEVICE") or persona
        brief = env.get("BRIEF") or "AGENT_BRIEF.md"
        agy_model = env.get("AGY_MODEL") or "flash"
        env_prefix = f"WEB_PORT={port} RUNNER_TEMP={runner_temp}"

        prompt_text = (
            f"你是資深網站 QA 與前端架構師，正在扮演角色 '{persona}'（裝置：{dev_name}，{form_factor} 瀏覽器，"
            f"主題={env.get('THEME', 'light')}，語系={env.get('LOCALE', 'en-US')}），工作目錄為 {ROOT}。\n"
            f"受測網站 '{url}' 已在埠號 {port} 的隔離 Playwright 瀏覽器中開啟。\n"
            f"請查閱 {ROOT / 'personas.json'} 中 '{persona}' 的目標（若有自訂任務檔 {ROOT / brief} 且非預設英文檔可一併參考，但報告語言一律以本指令為準）。\n\n"
            f"【操作工具規範】所有瀏覽器指令前都必須加上 `{env_prefix}` 並使用 `{py_exe}`：\n"
            f"- 擷取畫面與座標：`{env_prefix} {py_exe} {ROOT}/scripts/web/screen.py {out_dir} <NN>`（NN = 01, 02...），接著用 read_file 檢視 `{out_dir}/<NN>.png`。\n"
            f"- 互動手勢：`{env_prefix} PATH={Path(py_exe).parent}:$PATH bash {ROOT}/scripts/web/gesture.sh tap X Y | hover X Y | scroll down|up | choose X Y \"選項\" | back | enter | reload`\n"
            f"- 輸入文字：`{env_prefix} {py_exe} {ROOT}/scripts/web/type.py \"文字\"`\n\n"
            f"【走流程，不要捲動看頁面】第一張截圖後，用元素清單列出主要入口（CTA、連結、導覽）並排成流程（如「新用戶預約」「查看預約紀錄」「查設定教學」），一次走一條到終點、登入牆或錯誤頁才換下一條，並記錄每條流程到達哪一步；長頁面用元素清單與 overflow/a11y 警告抽查，每頁最多捲動 2 次；座標只取自最近一次 screen.py 輸出，點完沒變先重新截圖、用正確座標重試一次；每個動作後必須先看截圖才能下一步，禁止批次捲動。\n"
            f"【步數預算】只計導覽步（換頁/URL 改變、開 modal、送出表單；捲動、展開 FAQ、截圖、hover 不計）：最多 {max_actions} 個導覽步（輸出的 `nav steps: n/預算` 與 {out_dir}/nav.json 會計數）。重點檢查 RWD 破版、浮動元件重疊遮擋、流程卡死、API/靜態資源 HTTP 4xx/5xx、Console 錯誤與無障礙問題。\n\n"
            f"【強制繁體中文三段式診斷規範 — 嚴禁輸出英文標題】\n"
            f"所有輸出必須 **100% 使用繁體中文**（僅 URL、API 路徑、CSS 屬性或檔名保留原文），每個問題都必須明確指出「現象」、「癥結原因」與「具體修正方式」：\n"
            f"1. 寫入 `{out_dir}/report.md`（繁體中文）：\n"
            f"   - 「流程覆蓋表」：`| 流程名稱 | 起點 | 終點 | 是否完成 | 阻擋點 |`（沒走到的流程也要列）。\n"
            f"   - 開頭「重點結論」用 2–3 句話點出最關鍵阻斷與破版問題。\n"
            f"   - 依嚴重度（阻斷 / 重大 / 次要 / 微瑕）列出每項問題，包含：發生畫面與截圖編號、**問題現象**、**問題癥結（例如哪支 API 回應 500/502、哪個 CSS 定位造成遮擋）**、**具體修正建議**。\n"
            f"2. 寫入 `{out_dir}/findings.json`，格式必須完全符合下列欄位：\n"
            f'{{"score": 6, "form_factor": "{form_factor}", "actions": 導覽步數, "flows": [{{"name": "流程名稱", "start": "起點", "reached": "到達的最後一步", "completed": true, "blocker": ""}}], "summary": "兩句繁體中文總結最核心問題與影響", '
            f'"issues": [{{"title": "繁體中文一句話點出問題現象與影響", "severity": "blocker|major|minor|cosmetic", '
            f'"screen": "繁體中文畫面名稱", "screens": ["01", "02"], '
            f'"root_cause": "繁體中文點破技術癥結（如特定 API 502、圖片 500、fixed 元素未留邊距、無關閉鈕）", '
            f'"fix": "繁體中文給出明確工程修正作法"}}]}}'
        )

        create_body = {
            "title": f"[Studio QA] {persona} ({form_factor}) · {url[:40]}",
            "model": agy_model if agy_model in ("flash_lite", "flash", "pro") else "flash",
            "tags": ["web-testing-studio"],
            "prompt": [{"text": prompt_text}],
        }
        if env.get("ANTIGRAVITY_PROJECT_ID"):
            create_body["projectId"] = env["ANTIGRAVITY_PROJECT_ID"]

        created = agy_post(ls_addr, csrf, "CreateConversation", create_body)
        conv = created.get("conversation") or created
        conv_id = conv.get("id")
        if not conv_id:
            raise SystemExit(f"Antigravity CreateConversation returned no id: {created}")

        (out_dir / "usage.json").write_text(
            json.dumps({"conversation_id": conv_id, "input_tokens": 0, "cache_read_tokens": 0, "output_tokens": 0, "total_tokens": 0, "turns": 0, "model": agy_model, "source": "antigravity_transcript"}, indent=2) + "\n",
            encoding="utf-8",
        )

        deadline = time.time() + 480
        saw_running = False
        while time.time() < deadline:
            time.sleep(2.5)
            sync_transcript_usage(conv_id, out_dir)
            info = agy_post(ls_addr, csrf, "GetConversation", {"conversationId": conv_id})
            c_obj = info.get("conversation") or info
            rstate = ((c_obj.get("state") or {}).get("runState")) or ""
            if rstate == "RUN_STATE_RUNNING":
                saw_running = True
            if (out_dir / "findings.json").is_file() and rstate == "RUN_STATE_IDLE":
                break
            if saw_running and rstate == "RUN_STATE_IDLE":
                break

        sync_transcript_usage(conv_id, out_dir)
        if conv_id:
            with contextlib.suppress(Exception):
                agy_post(
                    ls_addr,
                    csrf,
                    "UpdateConversation",
                    {"conversationId": conv_id, "annotations": {"archived": True}},
                )
    finally:
        with contextlib.suppress(SystemExit, Exception):
            rpc("stop")
        with contextlib.suppress(Exception):
            srv.wait(timeout=15)
        if srv.poll() is None:
            srv.kill()

    if not (out_dir / "findings.json").is_file():
        raise SystemExit("Antigravity session ended without writing findings.json")


if __name__ == "__main__":
    run_antigravity_agent()
