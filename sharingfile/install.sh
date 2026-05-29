#!/usr/bin/env bash
# File-Sharing-Man - instalasi VPS/Linux
# Jalankan: chmod +x install.sh && ./install.sh

set -euo pipefail
cd "$(dirname "$0")"
PROJECT_ROOT="$(pwd)"

echo "=== File-Sharing-Man | Instalasi VPS/Linux ==="

if ! command -v git >/dev/null 2>&1; then
  echo "ERROR: git belum terpasang."
  echo "Ubuntu/Debian: sudo apt update && sudo apt install -y git"
  exit 1
fi

PYTHON=""
for candidate in python3.11 python3; do
  if command -v "$candidate" >/dev/null 2>&1; then
    ver="$("$candidate" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
    if [ "$ver" = "3.11" ] || [ "$candidate" = "python3.11" ]; then
      PYTHON="$candidate"
      break
    fi
  fi
done

if [ -z "$PYTHON" ]; then
  echo "ERROR: Python 3.11 tidak ditemukan."
  echo "Ubuntu/Debian:"
  echo "  sudo apt update"
  echo "  sudo apt install -y python3.11 python3.11-venv python3-pip"
  exit 1
fi
echo "Python: $($PYTHON --version)"

if [ ! -d ".venv" ]; then
  echo "Membuat virtual environment..."
  "$PYTHON" -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip wheel setuptools
pip install -r requirements.txt

if [ ! -f config.env ]; then
  cp sample_config.env config.env
  echo "config.env dibuat dari sample_config.env"
else
  echo "config.env sudah ada, dilewati."
fi

chmod +x start run.sh 2>/dev/null || true

echo ""
echo "=== Instalasi selesai ==="
echo "1. Edit config.env"
echo "2. Jalankan bot: ./run.sh"
echo "3. (Opsional) systemd: lihat deploy/file-sharing-man.service"
echo ""
