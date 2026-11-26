@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo [1/4] 创建虚拟环境...
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
)

echo [2/4] 安装依赖...
".venv\Scripts\python.exe" -m pip install -r requirements.txt

echo [3/4] 初始化数据库与演示数据...
".venv\Scripts\python.exe" manage.py migrate
".venv\Scripts\python.exe" manage.py seed_demo

echo [4/4] 启动 waitress（http://127.0.0.1:8000）...
".venv\Scripts\python.exe" run_waitress.py
pause
