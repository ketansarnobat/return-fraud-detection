#!/bin/bash

# ReturnIQ - Mac/Linux Quick Start Script

echo ""
echo "========================================"
echo "    ReturnIQ - Return Fraud Detection"
echo "========================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python 3 is not installed"
    echo "Please install Python 3.9+ using:"
    echo "  macOS: brew install python@3.11"
    echo "  Linux: sudo apt-get install python3.11"
    exit 1
fi

echo "[OK] Python found"
echo ""

# Install dependencies
echo "[*] Installing dependencies..."
pip3 install -r requirements_backend.txt
if [ $? -ne 0 ]; then
    echo "[ERROR] Failed to install dependencies"
    exit 1
fi

echo "[OK] Dependencies installed"
echo ""

# Start backend
echo "[*] Starting ReturnIQ Backend Server..."
echo ""
echo "========================================"
echo " Backend running on http://localhost:8000"
echo " Frontend: Open fraud_detection_system.html"
echo "========================================"
echo ""

python3 backend.py
