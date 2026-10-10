@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul 2>&1
title CityMind - Qwen2.5 Local Web App

rem All text in this BAT file is ASCII; line endings MUST be CRLF.
rem This avoids cmd.exe UTF-8/line-ending parsing problems.
cd /d "%~dp0"
if errorlevel 1 goto err_dir

echo.
echo ========================================================
echo              CITYMIND - PROJECT 9
echo      Qwen2.5 Smart City Customer Service
echo ========================================================
echo URL: http://127.0.0.1:8765
echo.
echo [1/4] Checking extracted project files...
if not exist "run.py" goto err_files
if not exist "app.py" goto err_files
if not exist "web\index.html" goto err_files
if not exist "requirements-web.txt" goto err_files
if not exist "data" goto err_files

echo [2/4] Selecting Python...
set "PYTHON_EXE="
set "PYTHON_ARGS="
set "PYTHON_SOURCE="
if exist "python_path.txt" goto python_from_file
if defined CITYMIND_PYTHON goto python_from_env
if exist ".venv\Scripts\python.exe" goto python_from_venv
goto python_from_path

:python_from_file
set /p "PYTHON_EXE=" < "python_path.txt"
set "PYTHON_EXE=%PYTHON_EXE:"=%"
set "PYTHON_SOURCE=python_path.txt"
if not defined PYTHON_EXE goto err_python
if not exist "%PYTHON_EXE%" goto err_python
goto check_python

:python_from_env
set "PYTHON_EXE=%CITYMIND_PYTHON%"
set "PYTHON_SOURCE=CITYMIND_PYTHON"
goto check_python

:python_from_venv
set "PYTHON_EXE=%CD%\.venv\Scripts\python.exe"
set "PYTHON_SOURCE=project virtual environment"
goto check_python

:python_from_path
where python >nul 2>&1
if errorlevel 1 goto python_from_py
set "PYTHON_EXE=python"
set "PYTHON_SOURCE=PATH python"
goto check_python

:python_from_py
where py >nul 2>&1
if errorlevel 1 goto err_python
set "PYTHON_EXE=py"
set "PYTHON_ARGS=-3"
set "PYTHON_SOURCE=Python Launcher py -3"
goto check_python

:check_python
echo [INFO] Python candidate: %PYTHON_SOURCE%
"%PYTHON_EXE%" %PYTHON_ARGS% -c "import sys; print('Python executable:', sys.executable); print('Python version:', sys.version.split()[0]); sys.exit(0 if sys.version_info >= (3,10) else 3)"
if not errorlevel 1 goto check_web
if /I "%PYTHON_SOURCE%"=="PATH python" goto python_from_py
goto err_python

:check_web
echo.
echo [3/4] Checking FastAPI and Uvicorn...
"%PYTHON_EXE%" %PYTHON_ARGS% -c "import fastapi, uvicorn; print('FastAPI:', fastapi.__version__, 'Uvicorn:', uvicorn.__version__)"
if not errorlevel 1 goto check_ai
echo [INFO] Installing web dependencies from official PyPI...
"%PYTHON_EXE%" %PYTHON_ARGS% -m pip install --index-url https://pypi.org/simple -r "requirements-web.txt"
if errorlevel 1 goto err_pip
"%PYTHON_EXE%" %PYTHON_ARGS% -c "import fastapi, uvicorn"
if errorlevel 1 goto err_pip

:check_ai
echo.
echo [INFO] Checking optional Qwen dependencies...
"%PYTHON_EXE%" %PYTHON_ARGS% -c "import torch, transformers; print('PyTorch:', torch.__version__, 'Transformers:', transformers.__version__)"
if not errorlevel 1 goto launch
echo [WARN] PyTorch and/or Transformers missing from this Python.
echo [WARN] Knowledge-only mode works, but Qwen AI will not load.
echo [WARN] To use the Notebook Python, create python_path.txt here.
echo [WARN] Put the full path to that python.exe on the FIRST line.

:launch
echo.
echo [4/4] Starting CityMind server...
echo [INFO] Keep this terminal window open while using the app.
echo [INFO] Open http://127.0.0.1:8765 if browser stays closed.
echo [INFO] Use Ctrl+C to stop the server.
echo --------------------------------------------------------
"%PYTHON_EXE%" %PYTHON_ARGS% -u "run.py"
set "APP_EXIT=%errorlevel%"
echo.
echo [INFO] Server exited with code %APP_EXIT%.
if not "%APP_EXIT%"=="0" echo [ERROR] See the Python error message above.
goto finish

:err_dir
echo [ERROR] Cannot enter the launcher directory.
goto failed

:err_files
echo [ERROR] Files missing. Extract the WHOLE ZIP before running.
echo [ERROR] Keep launcher next to run.py, app.py, web and data folders.
goto failed

:err_python
echo [ERROR] No working Python 3.10+ was found.
echo [HELP] In your working Jupyter Notebook run:
echo         import sys; print(sys.executable)
echo [HELP] Save its full python.exe path in python_path.txt.
goto failed

:err_pip
echo [ERROR] FastAPI/Uvicorn installation failed.
echo [HELP] Check internet access to official PyPI and pip errors.
goto failed

:failed
set "APP_EXIT=1"
goto finish

:finish
echo.
echo ========================================================
echo Launch complete. Press any key to close this window.
echo ========================================================
pause >nul
endlocal
exit /b %APP_EXIT%
