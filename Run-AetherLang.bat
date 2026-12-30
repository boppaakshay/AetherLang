@echo off
cd /d "%~dp0"
if "%~1"=="" (
  echo Usage: Run-AetherLang.bat examples\welcome.ael
  pause
  exit /b 1
)
python aetherlang_cli.py run "%~1"
pause
