#!/bin/bash
set -e
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null || ! python3 -c 'import sys;assert sys.version_info >= (3,10)' 2>/dev/null; then
  echo 'Python 3.10 以上版本未就绪，请先安装 Python 3.12。'
  exit 1
fi
if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
if ! .venv/bin/python -c 'import numpy,fastapi,uvicorn,pydantic; assert int(pydantic.VERSION.split(".")[0]) >= 2' 2>/dev/null; then
  echo '首次使用需要联网安装项目依赖到当前文件夹。'
  if ! .venv/bin/python -m pip install -r requirements.txt; then
    echo '安装失败，请检查网络后再试。'
    exit 1
  fi
fi
exec .venv/bin/python app.py
