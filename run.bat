@echo off
title CodeAlpha Task 3 - Project Management Tool
echo.
echo ==============================================
echo   CodeAlpha Task 3 - Project Management Tool
echo ==============================================
echo.
where python >nul 2>nul
if errorlevel 1 (
    echo Python was not found. Install Python 3.10+ and try again.
    pause
    exit /b 1
)
if not exist "venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv venv
)
echo Installing required packages...
venv\Scripts\python.exe -m pip install -r requirements.txt
echo.
echo Starting application...
venv\Scripts\python.exe app.py
pause
