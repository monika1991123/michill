#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUN_DIR="$ROOT_DIR/run"
MONITOR_PID_FILE="$RUN_DIR/monitor.pid"
EVOLUTION_PID_FILE="$RUN_DIR/evolution.pid"
SESSION_NAME="$(basename "$ROOT_DIR")"

is_running_pid() {
  local pid="$1"
  [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null
}

wait_for_exit() {
  local pid="$1"
  local attempts="${2:-5}"
  for _ in $(seq 1 "$attempts"); do
    if ! is_running_pid "$pid"; then
      return 0
    fi
    sleep 1
  done
  return 1
}

stop_pid() {
  local name="$1"
  local pid="$2"
  if [[ -z "$pid" ]]; then
    return 1
  fi
  if ! is_running_pid "$pid"; then
    return 1
  fi
  kill "$pid" 2>/dev/null || true
  if ! wait_for_exit "$pid" 5; then
    kill -9 "$pid" 2>/dev/null || true
    wait_for_exit "$pid" 2 || true
  fi
  echo "$name stopped: pid=$pid"
  return 0
}

collect_ancestor_pids() {
  local pid="$$"
  while [[ -n "$pid" && "$pid" != "0" ]]; do
    echo "$pid"
    pid="$(ps -o ppid= -p "$pid" 2>/dev/null | tr -d ' ' || true)"
  done
}

collect_pattern_pids() {
  local pattern="$1"
  pgrep -f -- "$pattern" 2>/dev/null || true
}

collect_project_pids() {
  {
    collect_pattern_pids "$ROOT_DIR/run_monitor.py"
    collect_pattern_pids "$ROOT_DIR/daily_evolution.py"
    collect_pattern_pids "$ROOT_DIR/.venv/bin/python"
    collect_pattern_pids "$ROOT_DIR/logs/evolution.log"
    collect_pattern_pids "SCREEN -S $SESSION_NAME"
  } | awk 'NF' | sort -u
}

stop_screen_session() {
  if command -v screen >/dev/null 2>&1; then
    screen -S "$SESSION_NAME" -X quit >/dev/null 2>&1 || true
  fi
}

stop_pid_file() {
  local name="$1"
  local pid_file="$2"
  if [[ ! -f "$pid_file" ]]; then
    echo "$name not running (no pid file)"
    return 0
  fi
  local pid
  pid="$(cat "$pid_file" 2>/dev/null || true)"
  if [[ -z "$pid" ]]; then
    rm -f "$pid_file"
    echo "$name not running (empty pid file)"
    return 0
  fi
  if stop_pid "$name" "$pid"; then
    :
  else
    echo "$name not running: stale pid=$pid"
  fi
  rm -f "$pid_file"
}

stop_pid_file "monitor" "$MONITOR_PID_FILE"
stop_pid_file "evolution" "$EVOLUTION_PID_FILE"

stop_screen_session

mapfile -t ANCESTOR_PIDS < <(collect_ancestor_pids)
mapfile -t PROJECT_PIDS < <(collect_project_pids)

for pid in "${PROJECT_PIDS[@]}"; do
  [[ -n "$pid" ]] || continue
  skip="0"
  for ancestor in "${ANCESTOR_PIDS[@]}"; do
    if [[ "$pid" == "$ancestor" ]]; then
      skip="1"
      break
    fi
  done
  if [[ "$skip" == "0" ]]; then
    stop_pid "project process" "$pid" || true
  fi
done

mapfile -t REMAINING_PIDS < <(collect_project_pids)
for pid in "${REMAINING_PIDS[@]}"; do
  [[ -n "$pid" ]] || continue
  skip="0"
  for ancestor in "${ANCESTOR_PIDS[@]}"; do
    if [[ "$pid" == "$ancestor" ]]; then
      skip="1"
      break
    fi
  done
  if [[ "$skip" == "0" ]]; then
    kill -9 "$pid" 2>/dev/null || true
    echo "project process force-stopped: pid=$pid"
  fi
done

rm -f "$MONITOR_PID_FILE" "$EVOLUTION_PID_FILE"

echo "all services stopped"
