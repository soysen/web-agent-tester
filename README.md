# WebAgentTester

A locally-run web testing dashboard. Point it at a URL, pick personas/devices and a plan, and AI "testers" browse the site, take screenshots, and report bugs and UX problems. Everything runs on your machine; the dashboard (Studio) is served at <http://127.0.0.1:8787/>.

## Requirements

- macOS (the native app) or any OS for the terminal workflow
- Python 3 with a project `.venv` and Playwright (`.venv/bin/pip install playwright && .venv/bin/playwright install chromium`)
- Node/npm (only to run the `npm run` scripts)
- Optional: `gh` (authenticated) for the GitHub vision agent; a desktop AI that can run shell commands for Desktop AI mode

## Run

```bash
npm run studio        # starts scripts/studio.py on 127.0.0.1:8787
```

Open the page, enter the URL, choose devices and a plan, then start.

## Engines

- **極速巡檢 (robot)** – default; scripted crawl, no AI account needed.
- **GitHub 視覺代理 (gh_models)** – vision model via `gh` auth; retries on rate limits and shows HTTP errors.
- **Desktop AI（複製提示詞）** – see below.
- Agent CLIs (Copilot / Claude / Antigravity) appear only when detected; unavailable engines are disabled with a reason.

Options via environment variables:

- `WEB_STORAGE_STATE` – Playwright storage-state file, to test pages behind a login.
- `WEB_SCENARIOS` – scenario file describing flows to exercise.

Runs are stored under `runs/<id>/`; reports are available as HTML/PDF from the dashboard.

## macOS app

Double-click instead of running `studio.py` by hand. The app starts the Studio server on `127.0.0.1:8787` (or reuses it if already running), shows it in a native window, and stops the server it started when you quit.

```bash
npm run app:build     # builds dist/WebAgentTester.app (needs Xcode command line tools)
npm run app:open      # launch it
npm run app:install   # build + copy to /Applications
npm run studio        # or just run the server in a terminal
```

The app finds the checkout via `STUDIO_PROJECT_DIR`, else the path baked in at build time, else `~/projects/mobile-agent-testers`, and uses its `.venv`. Env vars such as `WEB_STORAGE_STATE` / `WEB_SCENARIOS` are passed to the server (launch with `open --env VAR=value ...` or set via `launchctl setenv`). Server log: `~/Library/Logs/WebAgentTester.log`. Re-run the build script after moving the repo.

**Desktop AI mode.** Pick 「Desktop AI（複製提示詞）」 in the engine list: Studio creates the run and shows a ready-to-paste prompt (repo path, URL, devices, plan, how to drive `scripts/web/browser.py`, where to write results, final `summarize.py` step). Paste it into any desktop AI that can run shell commands in this checkout; the page switches 等待中 → 進行中 → 已完成 as results appear. 「重新產生提示詞」 rebuilds it (e.g. after setting `WEB_STORAGE_STATE` / `WEB_SCENARIOS`). 極速巡檢 is the default engine.

## Layout

`studio/` dashboard UI · `scripts/studio.py` server · `scripts/web/` browser driver and engines · `scripts/summarize.py` report builder · `scripts/app/` + `scripts/build_app.sh` macOS shell · `briefs/`, `AGENT_BRIEF.md` tester briefs · `tests/` unit tests.

## License

MIT. See `LICENSE` and `NOTICE` (derived from pierridotite/mobile-agent-testers, © Pierre Raffalli).
