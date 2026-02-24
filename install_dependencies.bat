@echo off
title Installing Media Studio Pro Dependencies
echo Checking for Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Python is not installed or not in PATH.
    pause
    exit /b
)

echo.
echo Installing PyQt6...
python -m pip install --upgrade pip
pip install PyQt6

echo.
echo Setup Complete!
pause