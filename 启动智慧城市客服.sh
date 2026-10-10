#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi
"$PY" -c 'import fastapi,uvicorn,transformers,torch' || "$PY" -m pip install -r requirements.txt
"$PY" run.py
