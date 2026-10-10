@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul 2>&1
title CityMind - Project 9 Launcher
cd /d "%~dp0"
if errorlevel 1 goto bad_directory

echo.
echo ======================================================
echo   CityMind - Qwen2.5 智慧城市智能客服
echo   http://127.0.0.1:8765
echo ======================================================
echo.
echo [1/4] 检查项目文件...
if not exist "run.py" goto missing_files
if not exist "app.py" goto missing_files
if not exist "web\index.html" goto missing_files
if not exist "data\智慧城市知识库.txt" goto missing_files

echo [2/4] 查找 Python 环境...
rem 优先级：python_path.txt > CITYMIND_PYTHON > 项目 .venv > PATH python > py -3
if exist "python_path.txt" goto from_file
if defined CITYMIND_PYTHON goto from_env
if exist ".venv\Scripts\python.exe" goto from_venv
where python >nul 2>&1
if not errorlevel 1 goto from_path
where py >nul 2>&1
if not errorlevel 1 goto from_launcher
goto no_python

:from_file
set /p "PYTHON_BIN=" < "python_path.txt"
set "PYTHON_BIN=%PYTHON_BIN:"=%"
if not defined PYTHON_BIN goto invalid_python
if not exist "%PYTHON_BIN%" goto invalid_python
set "PYTHON_ARGS="
echo [INFO] 使用 python_path.txt 指定的 Python。
goto check_python

:from_env
set "PYTHON_BIN=%CITYMIND_PYTHON%"
set "PYTHON_ARGS="
echo [INFO] 使用 CITYMIND_PYTHON 指定的 Python。
goto check_python

:from_venv
set "PYTHON_BIN=%CD%\.venv\Scripts\python.exe"
set "PYTHON_ARGS="
echo [INFO] 使用项目 .venv 环境。
goto check_python

:from_path
set "PYTHON_BIN=python"
set "PYTHON_ARGS="
echo [INFO] 使用 PATH 中的 python。
goto check_python

:from_launcher
set "PYTHON_BIN=py"
set "PYTHON_ARGS=-3"
echo [INFO] 使用 Windows Python 启动器 py -3。
goto check_python

:check_python
"%PYTHON_BIN%" %PYTHON_ARGS% -c "import sys; print('    Executable:',sys.executable); print('    Version:',sys.version.split()[0]); sys.exit(0 if sys.version_info >= (3,10) else 2)"
if errorlevel 1 goto invalid_python

echo.
echo [3/4] 检查 Web 服务依赖...
"%PYTHON_BIN%" %PYTHON_ARGS% -c "import fastapi, uvicorn; print('    FastAPI:',fastapi.__version__, ' Uvicorn:',uvicorn.__version__)"
if errorlevel 1 goto install_web
goto check_ai

:install_web
echo [INFO] FastAPI 或 Uvicorn 缺失，准备从官方 PyPI 安装。
"%PYTHON_BIN%" %PYTHON_ARGS% -m pip install --index-url https://pypi.org/simple -r "requirements-web.txt"
if errorlevel 1 goto dependency_failed
"%PYTHON_BIN%" %PYTHON_ARGS% -c "import fastapi, uvicorn"
if errorlevel 1 goto dependency_failed
goto check_ai

:check_ai
"%PYTHON_BIN%" %PYTHON_ARGS% -c "import torch, transformers; print('    PyTorch:',torch.__version__, ' Transformers:',transformers.__version__)"
if errorlevel 1 goto ai_missing
goto launch

:ai_missing
echo.
echo [WARN] 当前 Python 无法同时导入 torch 和 transformers。
echo [WARN] Web 页面及知识库模式仍可以启动，但 Qwen AI 模式可能无法使用。
echo [WARN] 建议使用你在 Notebook 中运行 print(sys.executable) 得到的 Python 路径。
echo [WARN] 请参阅 README 中的“启动问题诊断”部分。
goto launch

:launch
echo.
echo [4/4] 启动本地服务（此窗口需要保持打开）...
echo [INFO] 浏览器地址: http://127.0.0.1:8765
echo [INFO] 手动停止: 按 Ctrl+C，之后按任意键关闭窗口。
echo ------------------------------------------------------
"%PYTHON_BIN%" %PYTHON_ARGS% -u "run.py"
set "EXITCODE=%errorlevel%"
echo.
echo ======================================================
echo [INFO] CityMind 服务已退出，退出代码: %EXITCODE%
echo [INFO] 如非手动退出，请查看上面的 Python 错误信息。
echo ======================================================
goto finish

:bad_directory
echo [ERROR] 无法进入脚本所在目录。
goto fail

:missing_files
echo [ERROR] 未找到完整项目文件！
echo [ERROR] 请先把整个 ZIP 压缩包“全部解压”，不要在压缩包预览中直接双击 BAT。
echo [ERROR] 此脚本必须与 run.py、app.py、web、data 文件夹放在一起。
goto fail

:no_python
echo [ERROR] 未找到可用的 Python 命令。
echo [ERROR] 请先在 Notebook 执行 import sys; print(sys.executable)
echo [ERROR] 将输出的完整 python.exe 路径写到本目录 python_path.txt 第一行。
goto fail

:invalid_python
echo [ERROR] 指定的 Python 无法运行，或版本低于 3.10。
echo [ERROR] 可通过 python_path.txt 指定此前运行 Notebook 的 python.exe 完整路径。
goto fail

:dependency_failed
echo [ERROR] Web 依赖安装失败。
echo [ERROR] 检查以上错误；使用 Notebook 对应 Python 环境通常更容易成功。
goto fail

:fail
set "EXITCODE=1"
goto finish

:finish
echo.
echo [INFO] 按任意键关闭这个窗口（不会自动消失）...
pause >nul
endlocal
exit /b %EXITCODE%
