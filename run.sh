#!/usr/bin/env bash
# === Recipe Manager - macOS/Linux launcher ===
set -e
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  echo "[setup] Tạo virtual environment..."
  python3 -m venv .venv
fi

source .venv/bin/activate

echo "[setup] Cài dependencies..."
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt

if [ ! -f .env ]; then
  echo "[setup] Tạo .env từ .env.example..."
  cp .env.example .env
  echo ""
  echo "=== Hãy mở .env và điền API key cho Minimax (hoặc AI provider khác) ==="
  echo ""
fi

echo ""
echo "==============================================="
echo " Bếp Nhà đang chạy tại: http://localhost:8000"
echo " Từ iPhone (cùng Wi-Fi), tìm IP của máy bằng:"
echo "    ifconfig | grep 'inet '       (macOS/Linux)"
echo "==============================================="
echo ""

exec python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload
