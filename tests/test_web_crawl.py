"""scripts/web/crawl_web.py: login walls, dev error overlays and mock-data scenarios.
The unit tests need nothing; the end-to-end one needs WEB_BROWSER_TEST=1 with Playwright and Chromium."""

import functools
import http.server
import importlib.util
import json
import os
import socket
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "web"))
sys.path.insert(0, str(ROOT / "scripts"))
import crawl_web  # noqa: E402

HAS_PLAYWRIGHT = importlib.util.find_spec("playwright") is not None


class Judge(unittest.TestCase):
    def test_outcomes(self):
        ok = {"missing_text": [], "missing_selector": [], "unexpected_text": []}
        self.assertEqual(crawl_web.judge_scenario({}, True, False, False, ok), ("passed", ""))
        self.assertEqual(crawl_web.judge_scenario({"skip": True}, True, False, False, ok)[0], "skipped")
        self.assertEqual(crawl_web.judge_scenario({}, True, True, False, ok)[0], "blocked_by_login")
        status, why = crawl_web.judge_scenario({}, True, False, False, dict(ok, missing_text=["Empty"]))
        self.assertEqual(status, "failed")
        self.assertIn("Empty", why)

    def test_load_scenarios(self):
        tmp = Path(tempfile.mkdtemp()) / "s.json"
        tmp.write_text(json.dumps({"scenarios": [{"name": "a"}, {"id": "b"}]}))
        items, err = crawl_web.load_scenarios(str(tmp))
        self.assertIsNone(err)
        self.assertEqual([i["id"] for i in items], ["scenario-1", "b"])
        self.assertIn("could not be read", crawl_web.load_scenarios(str(tmp) + "x")[1])
        self.assertEqual(crawl_web.load_scenarios(""), ([], None))

    def test_scenario_target(self):
        self.assertEqual(crawl_web.scenario_target("http://h:1/a/b", {"path": "/x?m=1"}), "http://h:1/x?m=1")


PAGES = {
    "index.html": """<html><title>Home</title><body><h1>Home</h1><button onclick="location='/empty.html'">Go</button>
<iframe id="webpack-dev-server-client-overlay" style="position:fixed;inset:0;width:100%;height:100%;border:0;z-index:2147483647"
 srcdoc="<body>Warning: Each child in a list should have a unique key prop.</body>"></iframe></body></html>""",
    "list.html": "<html><title>List</title><body><h1>Todos</h1><p>Buy milk</p></body></html>",
    "empty.html": "<html><title>Empty</title><body><h1>No todos yet</h1></body></html>",
    "secret.html": """<html><title>Sign in</title><body><form><input type="password" aria-label="Password"></form></body></html>""",
}


@unittest.skipUnless(
    HAS_PLAYWRIGHT and os.environ.get("WEB_BROWSER_TEST") == "1",
    "a real browser: WEB_BROWSER_TEST=1 with Playwright and its browsers installed",
)
class EndToEnd(unittest.TestCase):
    def test_crawl(self):
        tmp = Path(tempfile.mkdtemp())
        for name, text in PAGES.items():
            (tmp / name).write_text(text, encoding="utf-8")
        quiet = type("Quiet", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None})
        site = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(quiet, directory=str(tmp)))
        threading.Thread(target=site.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{site.server_address[1]}"
        scenarios = tmp / "scenarios.json"
        scenarios.write_text(
            json.dumps(
                [
                    {"id": "list", "name": "List with data", "path": "/list.html", "expect": {"text": ["Buy milk"]}},
                    {"id": "empty", "name": "Empty list", "path": "/empty.html", "expect": {"text": ["No todos yet"]}},
                    {"id": "broken", "name": "Error state", "path": "/list.html", "expect": {"text": ["Something went wrong"]}},
                    {"id": "later", "name": "Offline", "skip": "needs a service worker"},
                    {"id": "admin", "name": "Admin view", "path": "/secret.html"},
                ]
            )
        )
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        out = tmp / "out"
        env = dict(
            os.environ,
            PERSONA="t",
            WEB_URL=base + "/index.html",
            WEB_DEVICE="Pixel 7",
            WEB_PORT=str(port),
            WEB_TRACE_DIR=str(out),
            RUNNER_TEMP=str(tmp),
            WEB_SCENARIOS=str(scenarios),
            WEB_PAGES="/secret.html",
        )
        findings = crawl_web.run_crawl(env)
        status = {r["id"]: r["status"] for r in findings["scenarios"]}
        self.assertEqual(
            status, {"list": "passed", "empty": "passed", "broken": "failed", "later": "skipped", "admin": "blocked_by_login"}
        )
        titles = " | ".join(i["title"] for i in findings["issues"])
        self.assertIn("開發環境錯誤浮層", titles)  # dismissed and reported, not blocking
        self.assertTrue(findings["login_blocked"])
        report = (out / "report.md").read_text(encoding="utf-8")
        self.assertIn("情境覆蓋", report)
        self.assertTrue((out / "scenarios.json").exists())
        # the overlay did not eat the tap: the robot's click on "Go" reached the next page
        self.assertIn("/empty.html", report.split("已巡檢畫面紀錄")[1])


if __name__ == "__main__":
    unittest.main()
