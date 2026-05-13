#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUN_DIR="$ROOT_DIR/run"
LOG_DIR="$ROOT_DIR/logs"
MONITOR_PID_FILE="$RUN_DIR/monitor.pid"
EVOLUTION_PID_FILE="$RUN_DIR/evolution.pid"
MONITOR_LOG="$LOG_DIR/monitor.log"
EVOLUTION_LOG="$LOG_DIR/evolution.log"

print_status() {
  local name="$1"
  local pid_file="$2"
  local log_file="$3"
  if [[ ! -f "$pid_file" ]]; then
    echo "$name: stopped"
    echo "  pid_file: $pid_file"
    echo "  log_file: $log_file"
    return 0
  fi
  local pid
  pid="$(cat "$pid_file" 2>/dev/null || true)"
  if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
    echo "$name: running"
    echo "  pid: $pid"
    echo "  pid_file: $pid_file"
    echo "  log_file: $log_file"
    return 0
  fi
  echo "$name: stopped (stale pid file)"
  echo "  pid_file: $pid_file"
  echo "  log_file: $log_file"
}

print_status "monitor" "$MONITOR_PID_FILE" "$MONITOR_LOG"
print_status "evolution" "$EVOLUTION_PID_FILE" "$EVOLUTION_LOG"
