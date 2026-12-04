#!/usr/bin/env bash
# Gestures in the mobile or desktop browser, positions in CSS pixels (as read on screen.py images).
#   gesture.sh tap X Y | hover X Y | long-press X Y | swipe X1 Y1 X2 Y2 | scroll down|up
#   gesture.sh choose X Y "option" (a drop-down list) | back (closes a tab the site opened) | enter | reload | url URL
# Mobile browsers use touch events; desktop profiles use mouse click, hover and wheel automatically.
set -euo pipefail
case "${1:-}" in
  tap|hover|long-press|swipe|scroll|choose|back|enter|reload|url) ;;
  *) echo "unknown gesture: ${1:-}"; exit 2 ;;
esac
python3 "$(dirname "$0")/browser.py" "$@"
sleep 1
echo "done: $*"
