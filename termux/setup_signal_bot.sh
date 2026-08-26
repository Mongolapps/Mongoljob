#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$project_root"

if [[ "${PREFIX:-}" != *com.termux* ]]; then
  echo "Энэ setup скриптийг Termux дотроос ажиллуулна." >&2
  exit 1
fi

echo "[1/4] Termux package суулгаж байна..."
pkg update -y
pkg install -y python git tmux

echo "[2/4] Python орчин бэлдэж байна..."
python -m venv --clear .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements-termux.txt

echo "[3/4] Telegram тохиргоо оруулна. BOT_TOKEN дэлгэцэнд харагдахгүй."
read -r -s -p "BOT_TOKEN: " bot_token
echo
read -r -p "ADMIN_ID (өөрийн Telegram numeric ID): " admin_ids
read -r -p "PUBLIC_CHANNEL_ID (@username эсвэл -100...; байхгүй бол хоосон): " public_channel_id
read -r -p "VIP_CHANNEL_ID (private channel -100...): " vip_channel_id

if [[ ! "$bot_token" =~ ^[0-9]+:[A-Za-z0-9_-]{20,}$ ]]; then
  echo "BOT_TOKEN формат буруу байна." >&2
  exit 1
fi
if [[ ! "$admin_ids" =~ ^[0-9]+(,[0-9]+)*$ ]]; then
  echo "ADMIN_ID нь зөвхөн тоо байна. Олон админыг таслалаар тусгаарлана." >&2
  exit 1
fi
if [[ -n "$public_channel_id" && ! "$public_channel_id" =~ ^(@[A-Za-z0-9_]{5,}|-100[0-9]+)$ ]]; then
  echo "PUBLIC_CHANNEL_ID формат буруу байна." >&2
  exit 1
fi
if [[ ! "$vip_channel_id" =~ ^-100[0-9]+$ ]]; then
  echo "VIP_CHANNEL_ID нь -100-аар эхэлсэн private channel ID байна." >&2
  exit 1
fi

mkdir -p data
if [[ -f .env ]]; then
  backup_name=".env.backup.$(date +%Y%m%d-%H%M%S)"
  cp .env "$backup_name"
  echo "Хуучин .env файлыг $backup_name нэрээр хадгаллаа."
fi

umask 077
{
  printf 'BOT_TOKEN="%s"\n' "$bot_token"
  printf 'ADMIN_IDS="%s"\n' "$admin_ids"
  printf 'PUBLIC_CHANNEL_ID="%s"\n' "$public_channel_id"
  printf 'VIP_CHANNEL_ID="%s"\n' "$vip_channel_id"
  printf 'REFERRAL_URL="https://expertoption-track.com/149423508"\n'
  printf 'DAILY_SIGNAL_LIMIT="3"\n'
  printf 'VIP_INVITE_HOURS="1"\n'
  printf 'SIGNAL_DATABASE_PATH="%s/data/signal_bot.db"\n' "$project_root"
  printf 'PORT="8000"\n'
  printf 'LOG_LEVEL="INFO"\n'
} > .env
chmod 600 .env

echo "[4/4] Тохиргоо болон database-ийг шалгаж байна..."
set -a
# shellcheck disable=SC1091
. ./.env
set +a
.venv/bin/python -c 'import signal_bot; signal_bot.validate_config(); import signal_database as db; db.init_db(); print("Signal Bot тохиргоо зөв байна.")'

echo
echo "Суулгалт дууслаа. Асаах команд:"
echo "  bash termux/signal_bot.sh start"
echo "Log харах:"
echo "  bash termux/signal_bot.sh logs"
