@echo off
REM ReturnIQ - Windows Quick Start Script

echo.
echo ========================================
echo    ReturnIQ - Return Fraud Detection
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.9+ from python.org
    pause
    exit /b 1
)

echo [OK] Python found
echo.

REM Install dependencies
echo [*] Installing dependencies...
pip install -r requirements_backend.txt
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies
    pause
    exit /b 1
)

echo [OK] Dependencies installed
echo.

REM Start backend
echo [*] Starting ReturnIQ Backend Server...
echo.
echo ========================================
echo  Backend running on http://localhost:8000
echo  Frontend: Open fraud_detection_system.html
echo ========================================
echo.

python backend.py

pause
