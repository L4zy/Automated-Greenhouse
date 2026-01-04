#!/bin/bash
set -euo pipefail

# Base project directory
PROJECT_DIR="/home/projects/automated_greenhouse"
VENV_DIR="$PROJECT_DIR/venv/AG_venv"
LOG_FILE="$PROJECT_DIR/src/api/app.log"

echo "Activating virtual environment..."
source "$VENV_DIR/bin/activate"

echo "Starting API server..."
python "$PROJECT_DIR/src/api/app.py" > "$LOG_FILE" 2>&1 &

API_PID=$!
echo "API server started with PID $API_PID"

echo "Running monitor..."
export PYTHONPATH="$PROJECT_DIR/src"
python "$PROJECT_DIR/src/core/monitor.py"
