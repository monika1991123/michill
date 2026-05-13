#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
RUN_DIR="$ROOT_DIR/run"
LOG_DIR="$ROOT_DIR/logs"
MONITOR_PID_FILE="$RUN_DIR/monitor.pid"
EVOLUTION_PID_FILE="$RUN_DIR/evolution.pid"
MONITOR_LOG="$LOG_DIR/monitor.log"
EVOLUTION_LOG="$LOG_DIR/evolution.log"
SESSION_NAME="$(basename "$ROOT_DIR")"
MONITOR_INTERVAL="${MONITOR_INTERVAL_SECONDS:-600}"
EVOLUTION_INTERVAL="${EVOLUTION_INTERVAL_SECONDS:-86400}"
MONITOR_CMD="$ROOT_DIR/.venv/bin/python $ROOT_DIR/run_monitor.py --workdir $ROOT_DIR --interval $MONITOR_INTERVAL"
EVOLUTION_CMD="while true; do cd '$ROOT_DIR' && '$ROOT_DIR/.venv/bin/python' '$ROOT_DIR/daily_evolution.py' >> '$EVOLUTION_LOG' 2>&1; sleep '$EVOLUTION_INTERVAL'; done"

mkdir -p "$RUN_DIR" "$LOG_DIR"

if [[ ! -x "$ROOT_DIR/.venv/bin/python" ]]; then
  echo "missing virtualenv python: $ROOT_DIR/.venv/bin/python"
  exit 1
fi

if [[ ! -f "$ROOT_DIR/.env" ]]; then
  echo "missing env file: $ROOT_DIR/.env"
  exit 1
fi

if [[ ! -f "$ROOT_DIR/config.yaml" ]]; then
  echo "missing config file: $ROOT_DIR/config.yaml"
  exit 1
fi

find_existing_pid() {
  local pattern="$1"
  pgrep -f "$pattern" | head -n 1 || true
}

count_matching_pids() {
  local pattern="$1"
  local matches
  matches="$(pgrep -f "$pattern" || true)"
  printf '%s\n' "$matches" | awk 'NF' | wc -l
}

list_matching_pids() {
  local pattern="$1"
  pgrep -af "$pattern" || true
}

print_project_processes() {
  echo "project-related processes:"
  {
    list_matching_pids "$ROOT_DIR/run_monitor.py"
    list_matching_pids "$ROOT_DIR/daily_evolution.py"
    list_matching_pids "SCREEN -S $SESSION_NAME"
  } | awk 'NF && !seen[$0]++ {print}'
}

is_running_pid() {
  local pid="$1"
  [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null
}

resolve_pid() {
  local pid_file="$1"
  local pattern="$2"
  if [[ -f "$pid_file" ]]; then
    local pid
    pid="$(cat "$pid_file" 2>/dev/null || true)"
    if is_running_pid "$pid"; then
      echo "$pid"
      return 0
    fi
    rm -f "$pid_file"
  fi
  local existing
  existing="$(find_existing_pid "$pattern")"
  if is_running_pid "$existing"; then
    echo "$existing" > "$pid_file"
    echo "$existing"
    return 0
  fi
  return 1
}

start_monitor() {
  local existing
  local pattern="$ROOT_DIR/run_monitor.py --workdir $ROOT_DIR --interval"
  local count
  count="$(count_matching_pids "$pattern")"
  if [[ "$count" -gt 1 ]]; then
    echo "multiple monitor processes detected for this project:"
    list_matching_pids "$pattern"
    echo "please run $ROOT_DIR/stop_all.sh first"
    exit 1
  fi
  if existing="$(resolve_pid "$MONITOR_PID_FILE" "$pattern")"; then
    echo "monitor already running: pid=$existing"
    return 0
  fi
  nohup bash -lc "cd '$ROOT_DIR' && exec $MONITOR_CMD" >> "$MONITOR_LOG" 2>&1 &
  local pid=$!
  echo "$pid" > "$MONITOR_PID_FILE"
  sleep 1
  if ! is_running_pid "$pid"; then
    echo "failed to start monitor, see $MONITOR_LOG"
    exit 1
  fi
  echo "monitor started: pid=$pid log=$MONITOR_LOG"
}

start_evolution() {
  local existing
  local pattern="$ROOT_DIR/daily_evolution.py"
  local count
  count="$(count_matching_pids "$pattern")"
  if [[ "$count" -gt 1 ]]; then
    echo "multiple evolution processes detected for this project:"
    list_matching_pids "$pattern"
    echo "please run $ROOT_DIR/stop_all.sh first"
    exit 1
  fi
  if existing="$(resolve_pid "$EVOLUTION_PID_FILE" "$pattern")"; then
    echo "evolution already running: pid=$existing"
    return 0
  fi
  nohup bash -lc "$EVOLUTION_CMD" >/dev/null 2>&1 &
  local pid=$!
  echo "$pid" > "$EVOLUTION_PID_FILE"
  sleep 1
  if ! is_running_pid "$pid"; then
    echo "failed to start evolution loop, see $EVOLUTION_LOG"
    exit 1
  fi
  echo "evolution started: pid=$pid log=$EVOLUTION_LOG"
}

start_monitor
start_evolution

echo "all services started"
print_project_processes
