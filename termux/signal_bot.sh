#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
session_name="pro-signals-vip"
run_command="cd '$project_root' && bash termux/signal_bot.sh foreground"

require_setup() {
  if [[ ! -f "$project_root/.env" || ! -x "$project_root/.venv/bin/python" ]]; then
    echo "Эхлээд bash termux/setup_signal_bot.sh ажиллуулна." >&2
    exit 1
  fi
}

run_foreground() {
  require_setup
  cd "$project_root"
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a

  if command -v termux-wake-lock >/dev/null 2>&1; then
    termux-wake-lock || true
  fi

  cleanup() {
    if command -v termux-wake-unlock >/dev/null 2>&1; then
      termux-wake-unlock || true
    fi
  }
  trap cleanup EXIT

  .venv/bin/python signal_service.py
}

case "${1:-status}" in
  start)
    require_setup
    if tmux has-session -t "$session_name" 2>/dev/null; then
      echo "Signal Bot аль хэдийн ажиллаж байна."
      exit 0
    fi
    tmux new-session -d -s "$session_name" "$run_command"
    sleep 2
    if tmux has-session -t "$session_name" 2>/dev/null; then
      echo "Signal Bot аслаа."
      echo "Log: bash termux/signal_bot.sh logs"
    else
      echo "Signal Bot асаж чадсангүй. Foreground горимоор алдааг шалгана уу:" >&2
      echo "  bash termux/signal_bot.sh foreground" >&2
      exit 1
    fi
    ;;
  stop)
    if tmux has-session -t "$session_name" 2>/dev/null; then
      tmux kill-session -t "$session_name"
      echo "Signal Bot зогслоо."
    else
      echo "Signal Bot ажиллахгүй байна."
    fi
    ;;
  restart)
    "$0" stop
    "$0" start
    ;;
  status)
    if tmux has-session -t "$session_name" 2>/dev/null; then
      echo "Signal Bot ажиллаж байна."
    else
      echo "Signal Bot зогссон байна."
      exit 1
    fi
    ;;
  logs)
    if ! tmux has-session -t "$session_name" 2>/dev/null; then
      echo "Signal Bot ажиллахгүй байна." >&2
      exit 1
    fi
    tmux attach-session -t "$session_name"
    ;;
  foreground)
    run_foreground
    ;;
  *)
    echo "Хэрэглээ: $0 {start|stop|restart|status|logs|foreground}" >&2
    exit 2
    ;;
esac
