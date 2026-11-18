#!/usr/bin/env bash
# Start the Django backend and the Streamlit frontend together. Ctrl+C stops both.
# Ports: BACKEND_PORT (default 8000) and FRONTEND_PORT (default 8501).
set -e
cd "$(dirname "$0")"
if [ -f .env ]; then set -a; . ./.env; set +a; fi
BACKEND_PORT=${BACKEND_PORT:-8000}
FRONTEND_PORT=${FRONTEND_PORT:-8501}
export BACKEND_URL=${BACKEND_URL:-http://127.0.0.1:$BACKEND_PORT}
python backend/manage.py runserver "$BACKEND_PORT" &
BACKEND_PID=$!
trap 'kill $BACKEND_PID 2>/dev/null' EXIT
streamlit run frontend/app.py --server.port "$FRONTEND_PORT"
