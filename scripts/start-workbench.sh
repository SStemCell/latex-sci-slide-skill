#!/usr/bin/env bash
# Start the layout workbench on a demo project (creates demo/ if missing).
set -e
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEMO="$ROOT/demo"
PY="${PYTHON:-python3}"

command -v "$PY" >/dev/null 2>&1 || { echo "[x] $PY not found"; exit 1; }

if [ ! -f "$DEMO/deck.json" ]; then
  echo "[*] Creating demo project at $DEMO ..."
  "$PY" "$ROOT/deck.py" init "$DEMO"
fi

PORT="${1:-8772}"
echo "[*] Workbench: http://127.0.0.1:$PORT/"
exec "$PY" -u "$ROOT/deck.py" serve "$DEMO" "$PORT"
