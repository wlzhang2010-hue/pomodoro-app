@echo off
chcp 65001 >nul
echo 🍅 正在启动番茄钟...
cd /d "%~dp0"
python pomodoro.py
pause
