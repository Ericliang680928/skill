@echo off
chcp 65001 >nul
cd /d "%~dp0"
python -m pip install -r requirements.txt
echo.
echo 安裝完成。接著執行 check.bat 做環境檢查。
pause
