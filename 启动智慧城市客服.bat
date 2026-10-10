@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
echo ==============================================
echo CityMind - Qwen2.5 智慧城市智能客服
 echo 官方 Hugging Face 模型源，无第三方镜像
 echo 启动地址: http://127.0.0.1:8765
 echo ==============================================
if exist ".venv\Scripts\python.exe" (
  set "PY=.venv\Scripts\python.exe"
) else (
  set "PY=python"
)
"%PY%" -c "import fastapi,uvicorn,transformers,torch" >nul 2>&1
if errorlevel 1 (
 echo.
 echo 检测到缺少 Python 依赖。安装依赖到当前 Python 环境...
 "%PY%" -m pip install -r requirements.txt
 if errorlevel 1 (
  echo 依赖安装失败，请检查网络或 Python 环境。
  pause
  exit /b 1
 )
)
"%PY%" run.py
if errorlevel 1 pause
