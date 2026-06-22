#!/usr/bin/env bash
set -e

echo "=============================="
echo "  ResearchAI Setup"
echo "=============================="

ROOT="$(cd "$(dirname "$0")" && pwd)"

# ── Python AI Engine ──────────────────────────────────
echo ""
echo "[1/4] Creating Python virtual environment..."
cd "$ROOT/ai-engine"
python3 -m venv .venv

echo ""
echo "[2/4] Installing Python dependencies..."
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt

echo ""
echo "[3/4] Fetching arXiv dataset (optional — uses fallback if offline)..."
.venv/bin/python data/fetch_arxiv.py || echo "  arXiv fetch skipped — will use bundled fallback dataset."

echo ""
echo "[4/4] Training models..."
.venv/bin/python train.py

# ── Node.js Backend ───────────────────────────────────
echo ""
echo "[5a/5] Installing backend dependencies..."
cd "$ROOT/backend"
cp -n .env.example .env 2>/dev/null || true
npm install

# ── React Frontend ────────────────────────────────────
echo ""
echo "[5b/5] Installing frontend dependencies..."
cd "$ROOT/frontend"
npm install

# ── Done ──────────────────────────────────────────────
echo ""
echo "=============================="
echo "  Setup complete!"
echo "=============================="
echo ""
echo "Start each service in a separate terminal:"
echo ""
echo "  AI Engine:  cd ai-engine && .venv/bin/uvicorn main:app --port 8000 --reload"
echo "  Backend:    cd backend   && npm run dev"
echo "  Frontend:   cd frontend  && npm run dev"
echo ""
echo "Then open:  http://localhost:3000"
