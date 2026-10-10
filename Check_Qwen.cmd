@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Check_Qwen.ps1"
set "code=%ERRORLEVEL%"
echo.
echo Check_Qwen exit code: %code%
pause
exit /b %code%
