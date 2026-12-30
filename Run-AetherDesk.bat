@echo off
cd /d "%~dp0"
title AetherDesk
where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found.
  echo Install Python 3.8 64-bit for Windows 7, then run this file again.
  pause
  exit /b 1
)
python --version
python aetherdesk.py
if errorlevel 1 (
  echo.
  echo AetherDesk closed with an error. Read the message above.
  pause
)
