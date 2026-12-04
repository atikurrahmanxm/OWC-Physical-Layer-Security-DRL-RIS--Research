@echo off
setlocal
cd /d "%~dp0"
echo ==============================================================================
echo       Optical RIS + Friendly Jamming Physical Layer Security Simulator
echo                       Interactive Web Simulator (GUI)
echo ==============================================================================
echo.
echo Checking Python environment...
where python >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Python was not found in PATH.
    echo Please install Python 3.10+ or add Python to your system PATH.
    pause
    exit /b 1
)
echo Python found. Starting Optical RIS + DRL-FJ simulator and opening browser...
echo Press Ctrl+C in this window to stop the server.
echo.
python launch_supervisor_demo.py
if %ERRORLEVEL% neq 0 (
    echo.
    echo [NOTE] Simulator exited with code %ERRORLEVEL%.
    pause
)
