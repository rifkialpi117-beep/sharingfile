#!/usr/bin/env bash
# File-Sharing-Man - jalankan bot di VPS/Linux
# Jalankan: chmod +x run.sh && ./run.sh

set -euo pipefail
cd "$(dirname "$0")"

if [ ! -f .venv/bin/python ]; then
  echo "ERROR: .venv belum ada. Jalankan ./install.sh dulu."
  exit 1
fi

if [ ! -f config.env ]; then
  echo "ERROR: config.env belum ada. Jalankan ./install.sh dulu."
  exit 1
fi

# shellcheck disable=SC1091
source .venv/bin/activate
exec python main.py
