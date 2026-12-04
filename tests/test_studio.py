"""Tests for scripts/studio.py and scripts/web/crawl_web.py."""

import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "web"))
import browser  # noqa: E402
import crawl_web  # noqa: E402
import studio  # noqa: E402


class StudioUnitTests(unittest.TestCase):
    def test_agent_prompt_is_flow_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            mgr = studio.StudioManager(Path(tmp))
            run_dir = Path(tmp) / "web-x"
            meta = {"run_id": "web-x", "url": "http://localhost:3000/", "plan_name": "t", "personas": ["tom"], "max_nav": 10}
            prompt = mgr.build_agent_prompt(run_dir, meta)
        for needle in ("流程清單", "導覽步", "每頁最多捲動 2 次", "流程覆蓋表", '"flows"', "WEB_MAX_SCROLL", "禁止連續捲動"):
            self.assertIn(needle, prompt)

    def test_web_personas_include_mobile_and_desktop(self):
        personas = studio.load_web_personas()
        forms = {p["form_factor"] for p in personas}
        self.assertEqual(forms, {"mobile", "desktop"})
        desktop_ids = {p["id"] for p in personas if p["form_factor"] == "desktop"}
        self.assertTrue({"alex", "maya", "ethan"}.issubset(desktop_ids))

    def test_cross_device_groups_mobile_desktop_and_shared_issues(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp) / "web-20261204-110000"
            for pid, ff, sc, issues in (
                (
                    "tom",
                    "mobile",
                    6,
                    [
                        {"title": "Horizontal overflow by 84px on Home (viewport 375x667)", "severity": "major", "screen": "Home", "screens": ["01"]},
                        {"title": "HTTP 500 https://example.com/api/cart", "severity": "major", "screen": "Cart", "screens": ["02"]},
                    ],
                ),
                (
                    "alex",
                    "desktop",
                    8,
                    [
                        {"title": "HTTP 500 https://example.com/api/cart", "severity": "major", "screen": "Cart", "screens": ["02"]},
                        {"title": "Hover dropdown clipped on Pricing", "severity": "minor", "screen": "Pricing", "screens": ["03"]},
                    ],
                ),
            ):
                pdir = run_dir / f"results-{pid}" / "results" / pid
                pdir.mkdir(parents=True)
                (pdir / "findings.json").write_text(
                    json.dumps({"score": sc, "form_factor": ff, "issues": issues}),
                    encoding="utf-8",
                )

            cross = studio.build_cross_device(run_dir, studio.load_web_personas())
            self.assertEqual(cross["counts"], {"both": 1, "mobile_only": 1, "desktop_only": 1})
            self.assertEqual(cross["avg_score"], {"mobile": 6.0, "desktop": 8.0})

    def test_crawl_audit_detects_overflow_a11y_and_errors(self):
        issues = []
        seen = set()
        st = {
            "w": 390,
            "h": 844,
            "overflow_x": 48,
            "title": "Checkout",
            "url": "https://example.com/checkout",
            "elements": [{"kind": "button", "name": "", "value": "", "x": 10, "y": 10, "w": 18, "h": 18, "inline": False}],
            "events": ["HTTP 502 https://example.com/api/pay"],
        }
        crawl_web.audit_screen(st, "01", seen, issues)
        titles = [i["title"] for i in issues]
        self.assertTrue(any("橫向破版溢位 48px" in t for t in titles))
        self.assertTrue(any("缺少無障礙名稱" in t for t in titles))
        self.assertTrue(any("HTTP 502" in t for t in titles))

    def test_token_aggregation_and_no_emojis_in_studio_ui(self):
        agg = studio.aggregate_usage(
            [
                {"usage": {"input_tokens": 10000, "cache_read_tokens": 90000, "output_tokens": 2000, "turns": 8, "model": "flash"}},
                {"usage": {"input_tokens": 15000, "cache_read_tokens": 110000, "output_tokens": 3000, "turns": 10, "model": "flash"}},
            ]
        )
        self.assertEqual(agg["total_tokens"], 30000)
        self.assertEqual(agg["cache_read_tokens"], 200000)
        self.assertEqual(agg["turns"], 18)
        self.assertGreater(agg["cache_hit_rate"], 85.0)

        for fname in ("index.html", "app.js", "style.css"):
            txt = (ROOT / "studio" / fname).read_text(encoding="utf-8")
            for ch in txt:
                cp = ord(ch)
                self.assertFalse(0x1F300 <= cp <= 0x1FAFF, f"Emoji {ch!r} found in studio/{fname}")


class StudioServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.runs_dir = Path(self.tmp.name) / "runs"
        self.manager = studio.StudioManager(self.runs_dir)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), studio.make_handler(self.manager))
        self.port = self.server.server_port
        self.base = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        for proc, _ in list(self.manager.map_servers.values()):
            proc.terminate()
            proc.wait(timeout=10)
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def get_json(self, path):
        with urllib.request.urlopen(self.base + path, timeout=10) as r:
            return r.status, json.loads(r.read().decode("utf-8"))

    def post_json(self, path, body, csrf=True):
        headers = {"Content-Type": "application/json"}
        if csrf:
            headers["X-Studio"] = "1"
        req = urllib.request.Request(self.base + path, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8"))

    def test_static_pages_doctor_and_csrf_guard(self):
        with urllib.request.urlopen(self.base + "/", timeout=10) as r:
            html = r.read().decode("utf-8")
            self.assertEqual(r.status, 200)
            self.assertIn("Web Testing Studio", html)

        code, doc = self.get_json("/api/doctor")
        self.assertEqual(code, 200)
        self.assertIn("playwright", doc)
        self.assertIn("antigravity_bridge", doc)
        self.assertIn("gh_authenticated", doc)
        self.assertIn("copilot_cli", doc)

        code, meta = self.get_json("/api/personas")
        self.assertEqual(code, 200)
        self.assertGreaterEqual(len(meta["personas"]), 7)
        self.assertEqual(len(meta["plans"]), 4)

        code_no_csrf, _ = self.post_json("/api/runs", {"url": "https://example.com"}, csrf=False)
        self.assertEqual(code_no_csrf, 403)

        code_bad_url, err = self.post_json("/api/runs", {"url": "ftp://bad", "personas": ["tom"]})
        self.assertEqual(code_bad_url, 422)
        self.assertIn("http", err["error"])

    def test_inspect_run_and_launch_map_server(self):
        run_id = "web-20261204-120000"
        run_dir = self.runs_dir / run_id
        for pid, ff, w, h in (("tom", "mobile", 375, 667), ("alex", "desktop", 1440, 900)):
            pdir = run_dir / f"results-{pid}" / "results" / pid
            pdir.mkdir(parents=True)
            tr = browser.WebTrace({"PERSONA": pid, "WEB_URL": "https://example.com", "FORM_FACTOR": ff, "WEB_TRACE_DIR": str(pdir)})
            png = pdir / "01.png"
            png.write_bytes(b"\x89PNG\r\n\x1a\n")
            tr.on_screen(str(png), {"w": w, "h": h, "elements": [{"kind": "button", "name": "Start", "value": "", "x": 20, "y": 20, "w": 100, "h": 40}]})
            tr.on_action("tap", ["70", "40"], {"ok": True})
            (pdir / "findings.json").write_text(
                json.dumps({"score": 9, "form_factor": ff, "issues": []}),
                encoding="utf-8",
            )
            (pdir / "report.md").write_text(f"# {pid} OK\n", encoding="utf-8")

        (run_dir / "studio_run.json").write_text(
            json.dumps({"run_id": run_id, "url": "https://example.com", "status": "completed", "personas": ["tom", "alex"]}),
            encoding="utf-8",
        )

        code, detail = self.get_json(f"/api/runs/{run_id}")
        self.assertEqual(code, 200)
        self.assertTrue(detail["has_map"])
        self.assertEqual(len(detail["cards"]), 2)
        ev01 = detail["cards"][0]["screen_events"].get("01")
        self.assertIsNotNone(ev01)
        self.assertIn("點擊「Start」", ev01["label"])
        self.assertEqual(ev01["point"], [70, 40])

        with urllib.request.urlopen(f"{self.base}/api/runs/{run_id}/screen?persona=alex&file=01.png", timeout=10) as r:
            self.assertEqual(r.status, 200)
            self.assertEqual(r.headers.get("Content-Type"), "image/png")

        code_map, map_res = self.post_json(f"/api/runs/{run_id}/map", {})
        self.assertEqual(code_map, 200)
        self.assertTrue(map_res["map_url"].startswith("http://127.0.0.1:"))
        with urllib.request.urlopen(map_res["map_url"] + "api/run", timeout=10) as r:
            map_data = json.loads(r.read().decode("utf-8"))
            self.assertEqual(len(map_data["personas"]), 2)


if __name__ == "__main__":
    unittest.main()
