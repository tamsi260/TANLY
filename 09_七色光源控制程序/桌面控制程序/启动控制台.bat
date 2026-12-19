@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo 未找到 python，请安装 Python 3.9+ 并勾选 tcl/tk。
  pause
  exit /b 1
)
python led_controller.py
if errorlevel 1 pause
