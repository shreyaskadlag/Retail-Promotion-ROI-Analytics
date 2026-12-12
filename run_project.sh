#!/usr/bin/env bash
set -e
echo "============================================================================"
echo "  RETAIL PROMOTION ROI & MARGIN LIFT ENGINE - ONE-CLICK MAC/LINUX LAUNCHER"
echo "============================================================================"

if [ ! -d ".venv" ]; then
    echo "[1/4] Creating virtual environment (.venv)..."
    python3 -m venv .venv
fi

echo "[2/4] Installing dependencies..."
source .venv/bin/activate
pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet

echo "[3/4] Running cleaning and statistical modeling..."
python src/ingest_and_clean.py
python src/analysis_and_modeling.py

echo "[4/4] Launching live dashboard at http://localhost:8501 ..."
streamlit run src/app.py
