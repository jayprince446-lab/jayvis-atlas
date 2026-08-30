#!/bin/bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=========================================================="
echo "    🚀 STARTING JAYVIS ATLAS OPERATIONS PLATFORM"
echo "=========================================================="

# Start backend
echo "▶ Starting FastAPI Backend on http://127.0.0.1:8000..."
cd "$DIR/backend"
source .venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!

# Start frontend
echo "▶ Starting Vite React Frontend on http://localhost:5173..."
cd "$DIR/frontend"
npm run dev -- --host &
FRONTEND_PID=$!

cleanup() {
    echo ""
    echo "Stopping Jayvis Atlas servers..."
    kill $BACKEND_PID 2>/dev/null || true
    kill $FRONTEND_PID 2>/dev/null || true
    exit 0
}

trap cleanup SIGINT SIGTERM

echo ""
echo "✅ JAYVIS ATLAS IS LIVE!"
echo "   - Web Interface: http://localhost:5173"
echo "   - API Docs:      http://127.0.0.1:8000/docs"
echo ""
echo "Press Ctrl+C to stop all services."

wait
