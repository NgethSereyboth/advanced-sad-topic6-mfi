@echo off
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0launch_ccm_website.ps1" %*
if errorlevel 1 (
    echo.
    echo Launch failed. See error details above.
    pause
    exit /b 1
)
exit /b 0
