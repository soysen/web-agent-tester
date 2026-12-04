"""The mobile browser of the web platform: one Playwright page kept open between tool calls.

Each tool call (screen.py, gesture.sh, type.py) is a separate process, so the page, its
scroll position and its state live in this process, behind a small HTTP server on 127.0.0.1.
  python3 scripts/web/browser.py serve        start it (run_agent.sh does, settings from the env below)
  python3 scripts/web/browser.py ping | stop  check it, stop it
  python3 scripts/web/browser.py tap X Y      one gesture (what gesture.sh runs)
On iPhones (WebKit) Playwright has no touch scroll: scroll and swipe move what a finger would move,
from the element under it (touch-action respected), with script (scripts/web/page_js.py).
Env for serve: WEB_URL, WEB_DEVICE (a Playwright device name: iPhones run on WebKit, Android
phones on Chromium), LOCALE, GEO "lat,lon", THEME, REDUCE_MOTION, INCREASE_CONTRAST,
BLOCK_HOSTS, RECORD_VIDEO, PERSONA, WEB_STORAGE_STATE (a Playwright storage-state JSON: cookies and
localStorage of a signed-in session, see `browser.py save-auth`), WEB_KEEP_OVERLAY=1 (do not hide dev error overlays).
Screens report login_required when the page shows a login wall. WEB_PORT (default 9333) for both sides.
Requests and WebSockets to BLOCK_HOSTS are aborted; a link that tried to open one is reported with
its URL. Playwright routes only see the first URL of a redirect: the workflow also blocks the hosts
in /etc/hosts and the firewall.
Only the tools can drive it: each request carries the key that serve writes to a file of this user
(the site under test can reach 127.0.0.1 too, but cannot read that file)."""

import contextlib
import datetime
import hmac
import json
import os
import re
import secrets
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener
from xml.sax.saxutils import escape

from page_js import CHOOSE_JS, ELEMENTS_JS, LOGIN_JS, OVERLAY_JS, PAN_JS, SELECT_FOCUSED_JS

PORT = int(os.environ.get("WEB_PORT", "9333"))
MAX_EVENTS = 40
LOCAL = build_opener(ProxyHandler({}))  # the browser is on this machine: never through an HTTP proxy


def host_blocked(url, hosts):
    """True if the URL's host is one of hosts or a subdomain of one (a final dot changes nothing)."""
    host = (urlsplit(url).hostname or "").lower().rstrip(".")
    return any(host == h or host.endswith("." + h) for h in (x.lower().rstrip(".") for x in hosts))


def numbers(args):
    """The numbers of a gesture's arguments (positions in CSS pixels)."""
    try:
        return [float(x) for x in args]
    except ValueError:
        raise SystemExit(f"positions must be numbers: {' '.join(args)}") from None


def key_file():
    """The file that holds the running browser's key (RUNNER_TEMP, else the user's temp folder)."""
    return os.path.join(os.environ.get("RUNNER_TEMP") or tempfile.gettempdir(), f"web-browser-{PORT}.key")


def call(do, *args, timeout=90):
    """One command to the running browser, its JSON answer back."""
    body = json.dumps({"do": do, "args": list(args)}).encode()
    try:
        with open(key_file(), encoding="utf-8") as f:
            key = f.read().strip()
        req = Request(
            f"http://127.0.0.1:{PORT}/", data=body, headers={"Content-Type": "application/json", "X-Browser-Key": key}
        )
        with LOCAL.open(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except OSError as e:  # a timeout too (socket.timeout is no TimeoutError before Python 3.10)
        if isinstance(e, TimeoutError) or "timed out" in str(e):
            raise SystemExit(f"the browser did not answer within {timeout} s: the page may hang") from None
        raise SystemExit(f"the browser is not running ({e.__class__.__name__}): scripts/web/run_agent.sh starts it") from None


def elements_xml(elements, w, h, pkg="web"):
    """Writes a screen's visible elements in the XML shape scripts/dashboard.py reads."""
    nodes = []
    q = {chr(34): "&quot;"}
    for e in elements or ():
        if e.get("kind") not in ("button", "field", "text"):
            continue
        x1, y1 = max(0, round(e["x"])), max(0, round(e["y"]))
        x2, y2 = max(x1 + 1, round(e["x"] + e["w"])), max(y1 + 1, round(e["y"] + e["h"]))
        clickable = e["kind"] in ("button", "field")
        cls = "android.widget.EditText" if e["kind"] == "field" else ("android.widget.Button" if clickable else "android.widget.TextView")
        label = ((e.get("name") or e.get("value") or "").strip()).replace("\n", " ")[:120]
        text, desc = ("", label) if e["kind"] == "field" else (label, "")
        rid = (e.get("id") or "").strip()
        nodes.append(
            f'    <node text="{escape(text, q)}" content-desc="{escape(desc, q)}" '
            f'resource-id="{escape(rid, q)}" class="{cls}" package="{escape(pkg, q)}" '
            f'clickable="{str(clickable).lower()}" bounds="[{x1},{y1}][{x2},{y2}]" />'
        )
    return (
        "<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>\n<hierarchy rotation=\"0\">\n"
        f'  <node text="" resource-id="" class="android.widget.FrameLayout" package="{escape(pkg, q)}" bounds="[0,0][{int(w)},{int(h)}]">\n'
        + "\n".join(nodes)
        + "\n  </node>\n</hierarchy>\n"
    )


def web_target_at(elements, x, y, w, h):
    """Finds the smallest named control under (x, y), or falls back to screen percentage coordinates."""
    hits = []
    for e in elements or ():
        if e.get("kind") not in ("button", "field"):
            continue
        x1, y1 = e["x"], e["y"]
        x2, y2 = x1 + e["w"], y1 + e["h"]
        if x1 <= x <= x2 and y1 <= y <= y2:
            label = ((e.get("name") or e.get("value") or "").strip()).replace("\n", " ")[:80]
            if label:
                hits.append((e["w"] * e["h"], label, [round(x1), round(y1), round(x2), round(y2)]))
    if hits:
        _, label, bounds = min(hits, key=lambda item: item[0])
        return {"text": label}, bounds
    px = max(0, min(100, round(100 * x / max(1, w))))
    py = max(0, min(100, round(100 * y / max(1, h))))
    return {"point": f"{px}%,{py}%"}, None


class WebTrace:
    """Records a web session as ecr.trace/0 + <NN>.xml so scripts/dashboard.py maps Mobile and Desktop runs."""

    def __init__(self, env):
        self.persona_id = env.get("PERSONA") or "web"
        self.url = env.get("WEB_URL") or "https://example.com"
        self.pkg = (urlsplit(self.url).hostname or "web").lower()
        self.model = env.get("MODEL") or None
        self.now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.trace_dir = Path(env["WEB_TRACE_DIR"]) if env.get("WEB_TRACE_DIR") else None
        self.persona = self._load_persona(env)
        self.steps = [{"id": "s1", "action": {"kind": "launchApp", "appId": self.url, "clearState": True}, "checkpoints": []}]
        self.params = []
        self.values = {}
        self.screen_nn = None
        self.last_screen = None
        self.elements = []
        self.size = [0, 0]

    def _load_persona(self, env):
        pfile = Path(__file__).resolve().parent.parent.parent / "personas.json"
        found = {}
        with contextlib.suppress(OSError, ValueError):
            for item in json.loads(pfile.read_text(encoding="utf-8")):
                if item.get("id") == self.persona_id:
                    found = item
                    break
        dev_name = env.get("DEVICE") or (found.get("device") or {}).get("name") or env.get("WEB_DEVICE") or "Web Browser"
        theme = env.get("THEME") or (found.get("device") or {}).get("theme") or "light"
        form_factor = env.get("FORM_FACTOR") or (found.get("device") or {}).get("form_factor") or (
            "desktop" if "Desktop" in str(dev_name) else "mobile"
        )
        who = {
            "id": self.persona_id,
            "profile": found.get("profile", ""),
            "goal": found.get("goal", ""),
            "context": {"platform": "web", "device": dev_name, "theme": theme, "formFactor": form_factor},
        }
        loc = env.get("LOCALE") or found.get("locale")
        if loc:
            who["locale"] = loc
        return who

    def _named(self, text):
        if text not in self.values:
            name = f"TEXT_{len(self.values) + 1}"
            self.values[text] = name
            self.params.append({"name": name, "secret": True, "description": "A text typed in the browser"})
        return self.values[text]

    def _add(self, action, **seen):
        step = {"id": f"s{len(self.steps) + 1}", "action": action, "checkpoints": []}
        ev = {k: v for k, v in dict(screen=self.screen_nn, **seen).items() if v is not None}
        if self.size[0] > 0 and self.size[1] > 0 and ("point" in ev or "from" in ev or "screen" in ev):
            ev["size"] = list(self.size)
        if ev:
            step["evidence"] = ev
        self.steps.append(step)
        self.last_screen = None

    def on_screen(self, png_path, state):
        p = Path(png_path)
        if not re.match(r"^\d{1,4}$", p.stem):
            return
        self.trace_dir = p.parent
        self.screen_nn = self.last_screen = p.stem
        self.elements = list(state.get("elements") or ())
        self.size = [int(state.get("w") or 0), int(state.get("h") or 0)]
        with contextlib.suppress(OSError):
            (p.parent / f"{p.stem}.xml").write_text(
                elements_xml(self.elements, self.size[0] or 390, self.size[1] or 844, self.pkg), encoding="utf-8"
            )
        self.flush()

    def on_action(self, cmd, args, out):
        if isinstance(out, dict) and out.get("error"):
            return
        w, h = self.size[0] or 390, self.size[1] or 844
        if cmd in ("tap", "hover", "long_press", "choose") and len(args) >= 2:
            with contextlib.suppress(SystemExit):
                x, y = numbers(args[:2])
                target, bounds = web_target_at(self.elements, x, y, w, h)
                kind = "longPressOn" if cmd == "long_press" else "tapOn"
                self._add({"kind": kind, "target": target}, point=[round(x), round(y)], bounds=bounds)
        elif cmd == "swipe" and len(args) >= 4:
            with contextlib.suppress(SystemExit):
                x1, y1, x2, y2 = [round(v) for v in numbers(args[:4])]
                direction = ("LEFT" if x2 < x1 else "RIGHT") if abs(x2 - x1) > abs(y2 - y1) else ("UP" if y2 < y1 else "DOWN")
                self._add({"kind": "swipe", "direction": direction}, **{"from": [x1, y1], "to": [x2, y2]})
        elif cmd == "scroll":
            direction = "DOWN" if (args and args[0] == "up") else "UP"
            cx, cy = w // 2, h // 2
            dy = round(h * 0.25) * (1 if direction == "DOWN" else -1)
            self._add({"kind": "swipe", "direction": direction}, **{"from": [cx, cy], "to": [cx, max(0, min(h, cy + dy))]})
        elif cmd == "type":
            if isinstance(out, dict) and not out.get("focused", True):
                return
            self._add({"kind": "eraseText"})
            if args and args[0]:
                self._add({"kind": "inputText", "text": {"param": self._named(str(args[0]))}})
        elif cmd == "back":
            self._add({"kind": "pressKey", "key": "Back"})
        elif cmd == "enter":
            self._add({"kind": "pressKey", "key": "Enter"})
        elif cmd in ("reload", "url"):
            self._add({"kind": "launchApp", "appId": args[0] if (cmd == "url" and args) else self.url})
        self.flush()

    def to_dict(self):
        return {
            "schema": "ecr.trace/0",
            "id": f"{self.persona_id}-{self.now[:19].replace(':', '').replace('-', '')}",
            "adapter": {"id": "web-playwright"},
            "persona": self.persona,
            "params": self.params,
            "invariants": [],
            "steps": self.steps,
            **({"evidence": {"lastScreen": self.last_screen}} if self.last_screen else {}),
            "provenance": {"exploredAt": self.now, "agent": "mobile-agent-testers", **({"model": self.model} if self.model else {})},
        }

    def flush(self):
        if not self.trace_dir or (len(self.steps) < 2 and not self.last_screen):
            return
        with contextlib.suppress(OSError):
            self.trace_dir.mkdir(parents=True, exist_ok=True)
            (self.trace_dir / "trace.json").write_text(
                json.dumps(self.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            if self.values:
                params_map = {name: text for text, name in self.values.items()}
                (self.trace_dir / "trace.params.json").write_text(
                    json.dumps(params_map, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
                )


DIALOG_JS = """() => [...document.querySelectorAll('dialog[open],[role=dialog],[aria-modal=true],.modal.show,.modal.open')]
  .some(e => e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden')"""


def parse_viewport(raw):
    """Parses '1440x900' into {'width': 1440, 'height': 900}, or None."""
    m = re.match(r"^\s*(\d{3,5})\s*x\s*(\d{3,5})\s*$", str(raw or ""), re.I)
    return {"width": int(m.group(1)), "height": int(m.group(2))} if m else None


class Browser:
    """The persona's mobile or desktop browser: one browser context, the newest tab in front."""

    def __init__(self, pw, env):
        wanted = env.get("WEB_DEVICE", "iPhone 15")
        fallback = "Desktop Chrome" if "Desktop" in wanted else "iPhone 15"
        device = dict(pw.devices.get(wanted) or pw.devices[fallback])
        self.engine = device.pop("default_browser_type")
        self.has_touch = bool(device.get("has_touch", False))
        vp = parse_viewport(env.get("WEB_VIEWPORT", ""))
        if vp:
            device["viewport"] = vp
        self.hosts = env.get("BLOCK_HOSTS", "").split()
        self.home = (urlsplit(env["WEB_URL"]).hostname or "").lower()
        self.events, self.pages, self.blocked_link = {}, [], False
        self.start_url = env["WEB_URL"]
        self.doc_status = {}
        self.tracer = WebTrace(env)
        self.nav_budget = int(env.get("WEB_MAX_NAV") or 0)
        self.scroll_limit = int(env.get("WEB_MAX_SCROLL") or 2)
        self.nav_steps, self.scrolls, self.nav_log, self.last_key = 0, {}, [], None
        self.counted_last = False
        lat, _, lon = env.get("GEO", "48.8566,2.3522").partition(",")
        opts = dict(
            device,
            locale=env.get("LOCALE", "en-US"),
            color_scheme=env.get("THEME", "light"),
            reduced_motion="reduce" if env.get("REDUCE_MOTION") == "true" else "no-preference",
            contrast="more" if env.get("INCREASE_CONTRAST") == "true" else "no-preference",
            geolocation={"latitude": float(lat), "longitude": float(lon)},
            permissions=["geolocation"],
            ignore_https_errors=env.get("WEB_IGNORE_HTTPS_ERRORS") == "true",
        )
        self.keep_overlay = env.get("WEB_KEEP_OVERLAY") == "1"
        self.auth_status = "none"
        state_file = env.get("WEB_STORAGE_STATE")
        if state_file:
            if os.path.isfile(state_file):
                opts["storage_state"] = state_file
                self.auth_status = "storage_state"
            else:
                self.auth_status = "missing_storage_state"
        if env.get("RECORD_VIDEO") == "true":
            opts.update(
                record_video_dir=f"results/{env.get('PERSONA', 'web')}/video", record_video_size=device["viewport"]
            )
        headless = env.get("WEB_HEADED") != "true"
        self.browser = getattr(pw, self.engine).launch(headless=headless)
        self.context = self.browser.new_context(**opts)
        if self.hosts:
            blocked = lambda url: host_blocked(url, self.hosts)  # noqa: E731
            self.context.route(blocked, self._block)
            self.context.route_web_socket(blocked, lambda ws: ws.close())
        self._watch(self.context.new_page(), opened=False)
        self.context.on("page", self._watch)  # after the first page: only tabs the site opens
        try:
            self.page.goto(env["WEB_URL"], wait_until="domcontentloaded", timeout=60000)
        except Exception as e:  # the tester sees it on the first screenshot and reports it
            self.note(f"the start page did not load: {str(e).splitlines()[0][:200]}")

    @property
    def page(self):
        return self.pages[-1]

    def note(self, text):
        """Keeps what went wrong since the last screenshot; the same message with other numbers is counted once."""
        key = re.sub(r"\d+", "#", text)
        if key in self.events:
            self.events[key][1] += 1
        elif len(self.events) < MAX_EVENTS:
            self.events[key] = [text[:300], 0]

    def events_out(self):
        """The notes since the last screenshot, then a fresh start."""
        out = [t + (f" (and {n} more like it)" if n else "") for t, n in self.events.values()]
        self.events = {}
        return out

    def _block(self, route):
        if route.request.is_navigation_request():
            self.note(f"link to a blocked host, not loaded: {route.request.url}")
            self.blocked_link = True  # a new tab opened only for it stays empty (close_empty_tabs)
        route.abort("blockedbyclient")

    def close_empty_tabs(self):
        """Closes the new tabs that only tried to open a blocked host (WebKit cannot even draw them)."""
        if not self.blocked_link:
            return
        self.blocked_link = False
        for tab in self.pages[1:]:
            if tab.url in ("", "about:blank") or tab.url.startswith("chrome-error:"):
                with contextlib.suppress(Exception):
                    tab.close()
                    self.note("the new tab it opened stayed empty and was closed")

    def to_input(self, x, y):
        """A screen position for an input event: WebKit takes the screen as it is, Chromium the page's own
        coordinates, which differ on a zoomed-out page (no mobile viewport tag)."""
        if self.engine != "chromium":
            return x, y
        s, ox, oy = self.page.evaluate(
            "() => { const v = window.visualViewport; return v ? [v.scale, v.offsetLeft, v.offsetTop] : [1, 0, 0]; }")
        return x / s + ox, y / s + oy

    def _watch(self, page, opened=True):
        self.pages.append(page)
        page.on("close", lambda p: p in self.pages and self.pages.remove(p))
        page.on("pageerror", lambda e: self.note(f"page error: {e}"))
        page.on("console", lambda m: m.type == "error" and self.note(f"console error: {m.text}"))
        page.on("response", self._response)
        page.on("requestfailed", self._failed)
        if opened:
            self.note("a new tab opened (back closes it)")

    def _response(self, r):
        if r.request.is_navigation_request() and r.request.frame == r.frame.page.main_frame:
            self.doc_status[r.url] = r.status
        if r.status >= 400:
            self.note(f"HTTP {r.status} {r.url}")

    def _failed(self, request):
        # A load the page or a navigation cancelled is not a failure; nor is a host blocked on purpose
        if host_blocked(request.url, self.hosts) or re.search(r"cancel|abort", request.failure or "", re.I):
            return
        self.note(f"request failed ({request.failure}): {request.url}")

    def pump(self, ms=20):
        """Lets Playwright handle the page's requests and events while no tool is calling."""
        with contextlib.suppress(Exception):
            self.page.wait_for_timeout(ms)

    def settle(self):
        with contextlib.suppress(Exception):
            self.page.wait_for_load_state("domcontentloaded", timeout=10000)
        self.dismiss_overlays()

    def dismiss_overlays(self):
        """Hides a dev-server error overlay (it covers the page and takes every tap); its text stays a reported event."""
        if self.keep_overlay:
            return
        with contextlib.suppress(Exception):
            for text in self.page.evaluate(OVERLAY_JS):
                self.note(f"dev error overlay dismissed (it did not block testing): {text or 'no text'}")

    def login_wall(self, status):
        """True when the page is a login wall: a password field on a sign-in looking page, or the main document was 401/403."""
        if status in (401, 403):
            return True
        with contextlib.suppress(Exception):
            hint = self.page.evaluate(LOGIN_JS)
            return bool(hint["password"] and (hint["hint"] or self.page.url != self.start_url))
        return False

    def touch(self, points, hold=0.0):
        """Chromium only: real touch events through CDP, one finger along points [(x, y), ...]."""
        points = [self.to_input(x, y) for x, y in points]
        cdp = self.context.new_cdp_session(self.page)
        x, y = points[0]
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
        for x, y in points[1:]:
            cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": y}]})
            self.pump()
        self.pump(int(hold * 1000))
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        cdp.detach()

    def drag(self, points, hold=0.0):
        """WebKit has no touch input in Playwright beyond a tap: a pointer drag (pointer events, no native scroll)."""
        m = self.page.mouse
        m.move(*points[0])
        m.down()
        for x, y in points[1:]:
            m.move(x, y)
        self.pump(int(hold * 1000))
        m.up()

    # One method per command; each returns its JSON answer, or None for {"ok": true} once the page settled.
    def cmd_ping(self, a):
        return {"ok": True, "engine": self.engine, "has_touch": self.has_touch}

    def cmd_screen(self, a):
        if not a or not a[0].endswith(".png"):
            return {"error": "screen needs the path of a .png file"}
        self.settle()
        self.pump(300)
        self.late_nav()
        p = self.page
        state = p.evaluate(ELEMENTS_JS)
        doc_w = p.evaluate(
            "() => Math.max(document.documentElement ? document.documentElement.scrollWidth : 0, "
            "document.body ? document.body.scrollWidth : 0)"
        )
        p.screenshot(path=a[0], scale="css", timeout=30000)
        overflow_x = max(0, round(float(doc_w or 0) - float(state.get("w") or 0)))
        state.update(
            url=p.url,
            title=p.title(),
            tabs=len(self.pages),
            engine=self.engine,
            has_touch=self.has_touch,
            overflow_x=overflow_x,
            login_required=self.login_wall(self.doc_status.get(p.url)),
            auth=self.auth_status,
            events=self.events_out(),
            nav_steps=self.nav_steps,
            nav_budget=self.nav_budget,
            scrolls_on_page=self.scrolls.get(self.page_key(), 0),
            scroll_limit=self.scroll_limit,
        )
        self.tracer.on_screen(a[0], state)
        return state

    def cmd_tap(self, a):
        x, y = numbers(a[:2])
        self.dismiss_overlays()
        ix, iy = self.to_input(x, y)
        if self.has_touch:
            self.page.touchscreen.tap(ix, iy)
        else:
            self.page.mouse.click(ix, iy)

    def cmd_hover(self, a):
        x, y = numbers(a[:2])
        self.page.mouse.move(*self.to_input(x, y))

    def cmd_long_press(self, a):
        x, y = numbers(a[:2])
        if self.has_touch and self.engine == "chromium":
            self.touch([(x, y)], hold=1.0)
        else:
            self.drag([self.to_input(x, y)], hold=1.0)

    def cmd_swipe(self, a):
        x1, y1, x2, y2 = numbers(a[:4])
        steps = [(x1 + (x2 - x1) * i / 12, y1 + (y2 - y1) * i / 12) for i in range(13)]
        if not self.has_touch:
            self.drag([self.to_input(px, py) for px, py in steps])
        elif self.engine == "chromium":
            self.touch(steps)
        elif self.page.evaluate(PAN_JS, [x1, y1, x1 - x2, y1 - y2]) != "scrolled":
            self.drag(steps)  # the page handles the finger itself (touch-action), or nothing scrolls there

    def cmd_scroll(self, a):
        p = self.page
        w, h = p.viewport_size["width"], p.viewport_size["height"]
        dy = round(h * 0.6) * (-1 if a and a[0] == "up" else 1)
        if not self.has_touch:
            p.mouse.wheel(0, dy)
            return None
        if self.engine == "chromium":  # a real touch scroll from the middle of the screen
            x, y = self.to_input(w // 2, h // 2)
            cdp = self.context.new_cdp_session(p)
            cdp.send(
                "Input.synthesizeScrollGesture",
                {"x": x, "y": y, "yDistance": -dy, "gestureSourceType": "touch", "speed": 1200},
            )
            cdp.detach()
        elif p.evaluate(PAN_JS, [w // 2, h // 2, 0, dy]) == "blocked":  # WebKit: no touch scroll in Playwright
            self.settle()
            return {
                "ok": True,
                "note": "the page did not scroll: the element under the finger takes the touch "
                "(CSS touch-action), as on a phone",
            }
        return None

    def cmd_choose(self, a):
        x, y = numbers(a[:2])
        out = self.page.evaluate(CHOOSE_JS, [x, y, a[2] if len(a) > 2 else ""])
        self.settle()
        return out

    def cmd_back(self, a):
        p = self.page
        can = p.evaluate("() => window.navigation ? navigation.canGoBack : history.length > 1")
        if len(self.pages) > 1 and not can:
            p.close()  # a tab the site opened, at its first page: back closes it, like on a phone
            return None
        p.go_back(timeout=15000)
        if p is self.pages[0] and p.url == "about:blank":  # the browser's empty start, not a page of the site
            p.go_forward(timeout=15000)
            return {"ok": True, "note": "there is no page to go back to: the site was opened here"}
        return None

    def cmd_enter(self, a):
        self.page.keyboard.press("Enter")

    def cmd_save_auth(self, a):
        """Saves cookies and localStorage of this browser (after a manual sign-in in a WEB_HEADED run) to a file."""
        if not a:
            return {"error": "save-auth needs the path of a .json file"}
        self.context.storage_state(path=a[0])
        os.chmod(a[0], 0o600)
        return {"ok": True, "note": f"signed-in state saved to {a[0]}"}

    def cmd_storage(self, a):
        """Seeds localStorage of the current page from a JSON object (mock data/scenario switches), then reloads."""
        try:
            items = json.loads(a[0]) if a else {}
        except ValueError:
            return {"error": "storage takes a JSON object"}
        self.page.evaluate("(o) => { for (const k in o) localStorage.setItem(k, typeof o[k] === 'string' ? o[k] : JSON.stringify(o[k])); }", items)
        self.page.reload(timeout=30000)
        return None

    def cmd_check(self, a):
        """Checks the page against a JSON spec {text: [...], selector: [...], absent_text: [...]}: what is missing or wrongly there."""
        try:
            spec = json.loads(a[0]) if a else {}
        except ValueError:
            return {"error": "check takes a JSON object"}
        self.settle()
        self.pump(300)
        found = self.page.evaluate(
            "(s) => { const t = document.body ? document.body.innerText : ''; return {"
            "text: (s.text || []).filter(x => !t.includes(x)),"
            "selector: (s.selector || []).filter(x => { try { return !document.querySelector(x); } catch (e) { return true; } }),"
            "absent_text: (s.absent_text || []).filter(x => t.includes(x))}; }",
            spec,
        )
        return {"ok": True, "missing_text": found["text"], "missing_selector": found["selector"], "unexpected_text": found["absent_text"]}

    def cmd_reload(self, a):
        self.page.reload(timeout=30000)

    def cmd_url(self, a):
        if not a or urlsplit(a[0]).scheme not in ("http", "https"):
            return {"error": "url takes an http or https address"}
        site = self.home[4:] if self.home.startswith("www.") else self.home
        if not host_blocked(a[0], [site]):  # same check: this host or a subdomain of it
            return {"error": f"url opens pages of the site under test only ({site}); follow its links to go elsewhere"}
        self.page.goto(a[0], wait_until="domcontentloaded", timeout=30000)
        return None

    def cmd_type(self, a):
        p = self.page
        if not p.evaluate(SELECT_FOCUSED_JS):
            return {"ok": False, "focused": False}
        if a and a[0]:
            p.keyboard.insert_text(a[0])
        else:
            p.keyboard.press("Backspace")
        return {"ok": True, "focused": True}

    def page_key(self):
        base, sep, frag = self.page.url.partition("#")
        if sep and frag.startswith(("/", "!")):
            return f"{base}#{frag}"
        return base

    def dialog_open(self):
        with contextlib.suppress(Exception):
            return bool(self.page.evaluate(DIALOG_JS))
        return False

    def late_nav(self):
        """A page that changes its address after the action returned (a form that is sent, a router) is one step too."""
        key = self.page_key()
        if self.last_key is not None and key != self.last_key:
            if self.counted_last and self.nav_log:  # a redirect after a counted step is part of that step
                self.nav_log[-1]["to"] = key
                self.save_nav()
                self.last_key = key
                return
            self.nav_steps += 1
            self.nav_log.append({"n": self.nav_steps, "cmd": "late", "from": self.last_key, "to": key, "modal": False})
            self.save_nav()
        self.last_key = key

    def save_nav(self):
        if self.tracer.trace_dir:
            with contextlib.suppress(OSError):
                self.tracer.trace_dir.mkdir(parents=True, exist_ok=True)
                (self.tracer.trace_dir / "nav.json").write_text(
                    json.dumps({"nav_steps": self.nav_steps, "nav_budget": self.nav_budget, "steps": self.nav_log},
                               indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def do(self, cmd, args):
        method = getattr(self, "cmd_" + cmd.replace("-", "_"), None)
        if method is None:
            return {"error": f"unknown command: {cmd}"}
        self.close_empty_tabs()
        norm = cmd.replace("-", "_")
        vertical = norm == "scroll" or (
            norm == "swipe" and len(args) >= 4 and abs(float(args[3]) - float(args[1])) > abs(float(args[2]) - float(args[0])))
        if vertical:  # a page may be scrolled only so often: the flows matter, not the length of the page
            key = self.page_key()
            if self.scrolls.get(key, 0) >= self.scroll_limit:
                return {"error": f"scroll limit reached ({self.scroll_limit} per page): use the element list of the last "
                        "screen.py output, and go on with the next flow"}
            self.scrolls[key] = self.scrolls.get(key, 0) + 1
        self.late_nav()
        self.counted_last = False
        before = (self.page_key(), self.dialog_open())
        out = method(args)
        if out is None:
            self.settle()
            out = {"ok": True}
        if norm in ("tap", "choose", "enter", "back", "reload", "url") and not (isinstance(out, dict) and out.get("error")):
            after = (self.page_key(), self.dialog_open())
            if after[0] != before[0] or (after[1] and not before[1]):
                self.nav_steps += 1
                self.nav_log.append({"n": self.nav_steps, "cmd": norm, "from": before[0], "to": after[0],
                                     "modal": bool(after[1] and not before[1])})
                self.save_nav()
                self.counted_last = True
                self.scrolls.pop(after[0], None)  # arriving at a page again is a new visit
        self.last_key = self.page_key()
        if norm not in ("ping", "screen"):
            out = dict(out, nav_steps=self.nav_steps, nav_budget=self.nav_budget)
        if norm not in ("ping", "screen"):
            self.tracer.on_action(norm, args, out)
        self.close_empty_tabs()
        return out

    def close(self):
        self.context.close()  # writes the video, if any
        self.browser.close()


def handler(b, key, done):
    """The HTTP handler: checks the key, runs one command, answers with JSON."""

    class Handler(BaseHTTPRequestHandler):
        timeout = 10  # a request that never completes must not hold the browser

        def do_POST(self):
            # A page in the browser can send requests to 127.0.0.1 as well: no key, no command
            if not hmac.compare_digest(self.headers.get("X-Browser-Key", ""), key):
                self.send_error(403)
                return
            try:
                req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if req["do"] == "stop":
                    done.append(True)
                    out = {"ok": True}
                else:
                    out = b.do(req["do"], req.get("args", []))
            except (Exception, SystemExit) as e:  # the agent reads what went wrong and tries something else
                first = str(e).splitlines()[0][:200] if str(e) else ""
                out = {"error": f"{e.__class__.__name__}: {first}"}
            body = json.dumps(out).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    return Handler


def serve():
    from playwright.sync_api import sync_playwright

    server = HTTPServer(("127.0.0.1", PORT), BaseHTTPRequestHandler)  # first: a busy port stops here
    server.timeout = 0.05
    with sync_playwright() as pw:
        b, done, key = Browser(pw, os.environ), [], secrets.token_hex(16)
        server.RequestHandlerClass = handler(b, key, done)
        fd = os.open(key_file(), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(key)
        print(f"browser ready: {b.engine}, port {PORT}", flush=True)
        while not done:
            server.handle_request()
            b.pump()
        server.server_close()
        b.close()
        with contextlib.suppress(OSError):
            os.remove(key_file())


if __name__ == "__main__":
    if sys.argv[1:] == ["serve"]:
        serve()
    elif len(sys.argv) > 1:
        out = call(sys.argv[1], *sys.argv[2:])
        if out.get("error"):
            raise SystemExit(out["error"])
        if out.get("note") or out.get("chosen"):
            print(out.get("note") or f"chosen: {out['chosen']}")
        if "nav_steps" in out:
            budget = out.get("nav_budget") or 0
            print(f"nav steps: {out['nav_steps']}" + (f"/{budget}" if budget else "")
                  + (" - budget used up: finish the flow you are on, then write the report" if budget and out["nav_steps"] >= budget else ""))
    else:
        raise SystemExit(__doc__)
