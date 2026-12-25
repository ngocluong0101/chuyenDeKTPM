#!/usr/bin/env bash
# Chạy web demo: bash webdemo/start.sh  -> mở http://localhost:8001
# Đổi cổng: PORT=8080 bash webdemo/start.sh
set -e
PORT="${PORT:-8001}"
cd "$(dirname "$0")"

[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt

(
  cd frontend
  [ -d node_modules ] || npm install --no-audit --no-fund
  npm run build --silent
)

if ! curl -s -m 3 http://localhost:11434/api/tags >/dev/null; then
  echo "Cảnh báo: Ollama chưa chạy (mở terminal khác: ollama serve). Planner cần Ollama; Executor + Plan đã duyệt sẵn vẫn dùng được."
fi

echo "Mở http://localhost:$PORT"
exec .venv/bin/uvicorn backend.app:app --host 127.0.0.1 --port "$PORT"
