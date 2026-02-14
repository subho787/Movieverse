#!/bin/bash

echo "========================================"
echo "   MovieVerse - Starting Server"
echo "========================================"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python3 not found! Please install Python 3.8+"
    exit 1
fi

# Install dependencies
echo "[1/4] Installing dependencies..."
pip3 install flask pandas numpy openpyxl > /dev/null 2>&1

# Initialize database
echo "[2/4] Initializing database..."
export FLASK_APP=app.py
flask init-db > /dev/null 2>&1

# Seed sample movies
echo "[3/4] Seeding sample movies..."
flask seed > /dev/null 2>&1

# Start server
echo "[4/4] Starting server..."
echo ""
echo "========================================"
echo "   Server running at:"
echo "   http://127.0.0.1:5000"
echo ""
echo "   Admin: Search 'admin' in navbar"
echo "   Press Ctrl+C to stop"
echo "========================================"
echo ""

python3 app.py