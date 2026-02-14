@echo off
echo ========================================
echo    MovieVerse - Starting Server
echo ========================================
echo.

REM Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found! Please install Python 3.8+
    pause
    exit /b 1
)

REM Install dependencies
echo [1/4] Installing dependencies...
pip install flask pandas numpy openpyxl >nul 2>&1

REM Initialize database
echo [2/4] Initializing database...
set FLASK_APP=app.py
flask init-db >nul 2>&1

REM Seed sample movies
echo [3/4] Seeding sample movies...
flask seed >nul 2>&1

REM Start server
echo [4/4] Starting server...
echo.
echo ========================================
echo    Server running at:
echo    http://127.0.0.1:5000
echo.
echo    Admin: Search "admin" in navbar
echo    Press Ctrl+C to stop
echo ========================================
echo.

python app.py

pause