#!/bin/bash
# run_server.sh - Backend server startup script for Query Interpretation ReAct Agent

set -e  # Exit on error

echo "[Rion] Starting backend server setup..."
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "[Rion] Creating virtual environment..."
    python3 -m venv venv || { echo "[Rion] ERROR: Failed to create venv"; exit 1; }
    echo "[Rion] Virtual environment created successfully"
else
    echo "[Rion] Virtual environment already exists"
fi

echo ""

# Activate virtual environment
echo "[Rion] Activating virtual environment..."
source venv/bin/activate || { echo "[Rion] ERROR: Failed to activate venv"; exit 1; }
echo "[Rion] Virtual environment activated"

echo ""

# Upgrade pip
echo "[Rion] Upgrading pip..."
pip install --upgrade pip --quiet

echo ""

# Install dependencies
echo "[Rion] Installing dependencies from requirements.txt..."
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt || { echo "[Rion] ERROR: Failed to install requirements"; exit 1; }
    echo "[Rion] Dependencies installed successfully"
else
    echo "[Rion] ERROR: requirements.txt not found"
    exit 1
fi

echo ""

# Check if database exists
if [ ! -f "app.db" ]; then
    echo "[Rion] Database not found. Initializing database..."
    python scripts/init_database.py || echo "[Rion] WARNING: Database initialization had issues, continuing..."
    echo ""
    
    # Load telecom dictionary
    echo "[Rion] Loading telecom entity dictionary..."
    python scripts/load_dictionary.py || echo "[Rion] WARNING: Dictionary loading had issues, continuing..."
    echo ""
else
    echo "[Rion] Database already exists (app.db found)"
    echo ""
fi

# Check for .env file
if [ ! -f ".env" ]; then
    echo "[Rion] WARNING: .env file not found. Using default settings."
    echo "[Rion] Copy .env.example to .env and configure API keys if needed."
    echo ""
fi

# Verify Python imports work
echo "[Rion] Verifying Python imports..."
python -c "import src.models.database; import api.main" || {
    echo "[Rion] ERROR: Python imports failed. Check for syntax errors."
    exit 1
}
echo "[Rion] Python imports verified successfully"

echo ""
echo "============================================================"
echo "[Rion] Starting FastAPI server on port 4100..."
echo "============================================================"
echo ""
echo "Server will be accessible at:"
echo "  - API: http://localhost:4100"
echo "  - Docs: http://localhost:4100/api/v1/docs"
echo "  - OpenAPI: http://localhost:4100/api/v1/openapi.json"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Start the server
uvicorn api.main:app --reload --host 0.0.0.0 --port 4100
