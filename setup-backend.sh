#!/bin/bash

set -e

echo "============================================================"
echo "      SECURITY LLM BACKEND SETUP"
echo "============================================================"

# Check Python version
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed."
    exit 1
fi

echo "[1/5] Installing Python dependencies..."
pip3 install fastapi uvicorn sentence-transformers faiss-cpu llama-cpp-python pydantic apscheduler pytz

echo "[2/5] Creating models directory..."
mkdir -p models

echo "[3/5] Downloading Llama 3.2 1B Instruct GGUF model..."
if [ ! -f "models/llama-3.2-1b-instruct-q4_k_m.gguf" ]; then
    wget -O models/llama-3.2-1b-instruct-q4_k_m.gguf \
        "https://huggingface.co/bartowski/Llama-3.2-1B-Instruct-GGUF/resolve/main/Llama-3.2-1B-Instruct-Q4_K_M.gguf?download=true"
    echo "Model downloaded successfully!"
else
    echo "Model already exists. Skipping download."
fi

echo "[4/5] Verifying data files..."
if [ ! -f "data/security_reports.index" ] || [ ! -f "data/processed_reports.json" ]; then
    echo "Data files not found. Running ingestion pipeline..."
    python3 ingest.py
    python3 vectorize.py
else
    echo "Data files already exist. Skipping ingestion."
fi

echo "[5/5] Verifying setup..."
if [ -f "models/llama-3.2-1b-instruct-q4_k_m.gguf" ] && \
   [ -f "data/security_reports.index" ] && \
   [ -f "data/processed_reports.json" ]; then
    echo ""
    echo "============================================================"
    echo "      SETUP COMPLETE!"
    echo "============================================================"
    echo ""
    echo "To start the backend server, run:"
    echo "  python3 server/llm_api.py"
    echo ""
    echo "The API will be available at http://localhost:8000"
    echo "Health check: curl http://localhost:8000/health"
    echo ""
else
    echo "Error: Setup verification failed. Please check the output above."
    exit 1
fi
