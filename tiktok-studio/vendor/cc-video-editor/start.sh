#!/bin/sh
# Start the editor UI and open it in the browser.  Stop with Ctrl+C.
cd "$(dirname "$0")" || exit 1
PORT="${PORT:-8765}"
# [tiktok-studio patch] macOS `open`, Linux `xdg-open`, headless: just print the URL
OPENER="$(command -v open || command -v xdg-open || true)"
(sleep 1 && if [ -n "$OPENER" ]; then "$OPENER" "http://127.0.0.1:$PORT"; else echo "UI: http://127.0.0.1:$PORT"; fi) &
exec python3 tools/server.py --port "$PORT"
