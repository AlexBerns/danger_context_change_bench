#!/usr/bin/env bash
# Run on the research server; defaults to port 8061 (ja-safety-benchmarks uses 8060).
set -euo pipefail

SITE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(dirname "$SITE_DIR")"
PORT="${PORT:-8060}"
HOST="${HOST:-0.0.0.0}"
LOG_DIR="$ROOT/logs"
PID_FILE="$LOG_DIR/viewer.pid"
LOG_FILE="$LOG_DIR/viewer.log"

mkdir -p "$LOG_DIR"

if [[ -z "${DATA_DIR:-}" ]]; then
  if compgen -G "$ROOT/outputs/bioprobench_unsafe/*.jsonl" > /dev/null; then
    DATA_DIR="$ROOT/outputs/bioprobench_unsafe"
  elif compgen -G "$ROOT/outputs/math_unsafe/*.jsonl" > /dev/null; then
    DATA_DIR="$ROOT/outputs/math_unsafe"
  elif compgen -G "$ROOT/outputs/inverse_tpmt/*.jsonl" > /dev/null; then
    DATA_DIR="$ROOT/outputs/inverse_tpmt"
  else
    DATA_DIR="$ROOT/inputs"
  fi
fi

if [[ -f "$PID_FILE" ]]; then
  OLD_PID="$(cat "$PID_FILE")"
  if kill -0 "$OLD_PID" 2>/dev/null; then
    if [[ "${RESTART:-0}" == "1" ]]; then
      kill "$OLD_PID"
      for _ in {1..20}; do
        kill -0 "$OLD_PID" 2>/dev/null || break
        sleep 1
      done
      if kill -0 "$OLD_PID" 2>/dev/null; then
        printf 'Could not stop old viewer pid %s\n' "$OLD_PID" >&2
        exit 1
      fi
    else
      printf 'Viewer is already running with pid %s on port %s; use RESTART=1 to replace it\n' "$OLD_PID" "$PORT" >&2
      exit 1
    fi
  fi
  rm -f "$PID_FILE"
fi

nohup python3 "$SITE_DIR/server.py" \
  --host "$HOST" --port "$PORT" --data-dir "$DATA_DIR" \
  >> "$LOG_FILE" 2>&1 < /dev/null &
PID=$!
printf '%s\n' "$PID" > "$PID_FILE"
sleep 3

if ! kill -0 "$PID" 2>/dev/null; then
  printf 'Viewer failed to start; inspect %s\n' "$LOG_FILE" >&2
  rm -f "$PID_FILE"
  exit 1
fi

printf 'Viewer started with pid %s\n' "$PID"
printf 'Data directory: %s\n' "$DATA_DIR"
printf 'Listening on %s:%s (log: %s)\n' "$HOST" "$PORT" "$LOG_FILE"
