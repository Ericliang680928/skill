@echo off
chcp 65001 >nul
cd /d "%~dp0"
python present_mirror.py --check
pause
