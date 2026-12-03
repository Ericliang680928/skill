@echo off
chcp 65001 >nul
cd /d "%~dp0"
python -m pip install pyinstaller
python -m PyInstaller --noconsole --onefile --name PresentMirror present_mirror.py
copy /Y config.json dist\config.json >nul
echo.
echo 完成：dist\PresentMirror.exe（請和 config.json 放在同一個資料夾）
pause
