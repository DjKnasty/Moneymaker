#!/bin/bash
# Stop only the early-mover lane. Never touches the live scan_lite loop.
set -uo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
touch "$DIR/EARLY_STOP"
for f in early_wrapper.pid early_lane.pid; do
  if [[ -f "$DIR/$f" ]]; then
    PID="$(cat "$DIR/$f" 2>/dev/null || true)"
    if [[ -n "${PID:-}" ]] && kill -0 "$PID" 2>/dev/null; then
      kill "$PID" 2>/dev/null || true; sleep 1; kill -9 "$PID" 2>/dev/null || true
      echo "stopped $f pid $PID"
    fi
    rm -f "$DIR/$f"
  fi
done
rm -f "$DIR/EARLY_STOP"
echo "early lane stopped"
