@echo off
chcp 65001 >nul
net session >nul 2>&1
if errorlevel 1 (
  echo 請在這個檔案上按右鍵，選「以系統管理員身分執行」。
  pause
  exit /b 1
)
set "UXPLAY=C:\msys64\ucrt64\bin\uxplay.exe"
if not "%~1"=="" set "UXPLAY=%~1"
netsh advfirewall firewall delete rule name="UxPlay PresentMirror" >nul 2>&1
netsh advfirewall firewall add rule name="UxPlay PresentMirror" dir=in action=allow program="%UXPLAY%" enable=yes profile=any
echo 已允許 %UXPLAY% 通過防火牆（私人與公用網路）。
pause
