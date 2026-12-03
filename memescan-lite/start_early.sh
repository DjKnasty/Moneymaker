#!/bin/bash
# Start the early-mover lane (SHADOW ONLY: logs to early_shadow.jsonl, no webhook, no trades).
# Separate from the live memescan-lite loop; does not touch scan_lite.pid / wrapper.pid.
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
PIDFILE="$DIR/early_lane.pid"
WPID="$DIR/early_wrapper.pid"
LOG="$DIR/early_lane.log"
PY="${PYTHON:-/usr/bin/python3}"
cd "$DIR"
if [[ -f "$WPID" ]] && kill -0 "$(cat "$WPID")" 2>/dev/null; then
  echo "early lane already running (wrapper pid $(cat "$WPID"))"; exit 0
fi
rm -f "$DIR/EARLY_STOP"
nohup bash -c "
  while true; do
    $PY -u '$DIR/early_lane.py' --loop >> '$LOG' 2>&1
    code=\$?
    if [[ -f '$DIR/EARLY_STOP' ]]; then rm -f '$DIR/EARLY_STOP'; exit 0; fi
    echo \"\$(date -Iseconds) early wrapper: loop exited \$code, restarting in 30s\" >> '$LOG'
    sleep 30
  done
" >> "$LOG" 2>&1 &
echo $! > "$WPID"
sleep 0.5
echo "started early lane wrapper pid $(cat "$WPID") log $LOG"
