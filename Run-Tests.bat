@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found on PATH.
  echo Install Python 3.8 64-bit with Tcl/Tk, then try again.
  pause
  exit /b 1
)
python -m unittest discover -s tests -v
set TEST_RESULT=%ERRORLEVEL%
echo.
if "%TEST_RESULT%"=="0" (
  echo All AetherLang tests passed.
) else (
  echo One or more tests failed. Copy the output when reporting a bug.
)
pause
exit /b %TEST_RESULT%
