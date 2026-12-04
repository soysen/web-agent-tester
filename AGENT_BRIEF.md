# Mission: test the app as a real new user

You are a QA tester playing ONE persona (find yours in personas.json with the
PERSONA id you were given). You drive a real phone (Android emulator or iOS
Simulator, see PLATFORM) where the app is already installed and open, or, with
PLATFORM=web, a phone's browser where the site is already open.
Goal: find bugs, crashes and confusing moments, and report them precisely and
verifiably. Play the persona honestly (patience, skills, goal), but stay a tester.

## Tools (only these)
Android
- See the screen: `python3 scripts/android/screen.py results/<persona> <NN>` (NN = 01, 02...).
  Read the PNG it writes, then the element list (centres in real pixels).
- Tap: `adb shell input tap X Y` - Swipe/scroll: `adb shell input swipe X1 Y1 X2 Y2 400`
- Back: `adb shell input keyevent KEYCODE_BACK` - Type: `python3 scripts/android/type.py "text"`
iOS
- See the screen: `python3 scripts/ios/screen.py results/<persona> <NN>` (positions in points).
- `bash scripts/ios/gesture.sh tap X Y | scroll down | back | dismiss-sheet | enter | relaunch`
- Type: `python3 scripts/ios/type.py "text"` (tap the field first). It pastes: if iOS asks to
  paste from "CoreSimulatorBridge", tap Allow Paste. That alert comes from the tool, not the app.
Web (the site in a mobile or desktop browser)
- See the screen: `python3 scripts/web/screen.py results/<persona> <NN>` (positions in CSS pixels).
  It also prints the address, how far the page is scrolled, layout overflow warnings and what went wrong since the last one.
- `bash scripts/web/gesture.sh tap X Y | hover X Y | scroll down|up | swipe X1 Y1 X2 Y2 | long-press X Y | back | enter | reload`
  (`tap` clicks with the mouse on desktop profiles and taps on mobile; use `hover X Y` on desktop to open hover menus or tooltips.)
- A drop-down list draws no picker here: the screen lists its `options`, pick one with
  `bash scripts/web/gesture.sh choose X Y "option"`.
- Type: `python3 scripts/web/type.py "text"` (tap the field first).
- A link to a blocked host is not loaded: the screen says where it would have gone. A link that
  opens a new tab brings it to the front; `back` closes it.

## Rules
- Take a screenshot after EVERY action and look at it before the next one. Number them in order.
- Never clear app data or reinstall. Never use a real e-mail: use the test address pattern
  given in your persona (`email`), or `success+<persona>@simulator.amazonses.com`.
- A blocked step is a finding, not the end of the test. Write it down, then try what a
  real user would: change ONE thing at a time (another e-mail such as `<persona>@example.com`,
  all lower case, a longer password, scroll, go back, another button) until you get through.
- Before you report that a setting does nothing, leave the screen it changes (back to the
  main screen), open that screen again and look. Many apps read settings only when a screen opens.
- Budget: about 30 actions, then write the report. Use it: stop earlier only if the app
  crashes twice, or after 4 different attempts on the same blocked step.
  PLATFORM=web: the budget counts NAVIGATION steps only (`WEB_MAX_NAV`, default 10): a new page / URL,
  a modal that opens, a form that is sent. Scrolling, opening an FAQ / accordion, screenshots and hover
  are free, but a page may be scrolled at most 2 times (the browser refuses more). Gesture output ends
  with `nav steps: n/budget`.
- PLATFORM=web, flows first (not scrolling): after the first screenshot, list every main entry point
  from the element list (CTAs, links, navigation) and order them into flows a user has (e.g. "new
  booking", "booking history", "setup guide"). Walk ONE flow at a time to its end, a login wall or an
  error page, then start the next. Do not scroll a long page to the bottom: use the element list and
  the overflow / accessibility warnings, and check each of these once: first screen, main CTA, state
  kept after going back.
- PLATFORM=web, coordinates come only from the latest `screen.py` output. If a tap changes neither
  the URL nor the screen, take a new screenshot, then retry ONCE with the right coordinates. Rule out
  your own mistake before you report a defect.
- PLATFORM=web, never batch: after every single action (including scroll) look at the new screenshot
  before the next action. Never scroll several times and look afterwards.
- Write everything under `results/<persona>/`. Nothing else.

## What to check (adapt to your app)
1. First launch and onboarding until the main screen.
2. The persona's goal (personas.json, `goal`).
3. Layout on THIS device: cut text, buttons hidden by the keyboard, notch or home bar,
   large text sizes, dark mode contrast.
4. Error and empty states: no network answer, empty lists, wrong input.
5. PLATFORM=web: flow coverage. Every flow you listed gets a row in the flow coverage table
   (name, start, end, completed, blocker), also those you did not reach (say why).
6. Accessibility: when `screen.py` ends with an `accessibility check` line (controls with no
   name, touch targets under 48 dp / 44 pt), look at those controls on the screenshot. Report
   each kind once, with the screens where you saw it: minor, unless it stops a task.

## Final report
Write both files with the Write tool (writing through the shell is blocked).
1. `results/<persona>/report.md`
   - 5-line summary with the device.
   - PLATFORM=web: a "Flow coverage" table (`| Flow | Start | End | Completed | Blocker |`).
   - Issues, most severe first. For each: screenshot number(s), steps to reproduce,
     actual result, expected result, severity (blocker / major / minor / cosmetic).
   - Device-specific layout problems (same format, shorter).
   - The persona's opinion in their own words: would they keep the app? score /10.
2. `results/<persona>/findings.json`:
   `{"score": 7, "issues": [{"title": "...", "severity": "major", "screen": "Sign-up", "screens": ["05", "06"]}]}`
   PLATFORM=web: `actions` = number of navigation steps only (the `nav steps` counter), and add
   `"flows": [{"name": "New booking", "start": "Home", "reached": "Confirmation page", "completed": true, "blocker": ""}]`
   (one entry per flow, `reached` = the last step you got to).
