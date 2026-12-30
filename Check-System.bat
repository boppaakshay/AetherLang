@echo off
cd /d "%~dp0"
echo Checking Python...
where python
if errorlevel 1 echo Python was not found on PATH.
python --version
if errorlevel 1 echo Install Python 3.8 64-bit for Windows 7.
echo.
echo Checking required modules...
python -c "import tkinter, json, urllib.request; print('Standard-library modules: OK')"
if errorlevel 1 echo Tkinter or Python is not installed correctly.
pause
