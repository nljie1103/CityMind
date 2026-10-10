@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0"
if errorlevel 1 (
  echo [ERROR] Cannot open the CityMind project directory.
  pause
  exit /b 1
)
if not exist "%~dp0Start_CityMind.ps1" (
  echo [ERROR] Start_CityMind.ps1 is missing. Extract all project files.
  pause
  exit /b 1
)
echo Starting CityMind with Windows PowerShell...
where powershell.exe >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Windows PowerShell was not found.
  pause
  exit /b 1
)
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Start_CityMind.ps1"
set "EXIT_CODE=%errorlevel%"
echo.
echo --------------------------------------------------------
echo CityMind stopped. Exit code: %EXIT_CODE%
echo Press any key to close this window.
pause >nul
exit /b %EXIT_CODE%
