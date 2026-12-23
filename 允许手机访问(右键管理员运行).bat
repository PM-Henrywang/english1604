@echo off
chcp 936 >nul
title 允许手机访问「背单词1604」

net session >nul 2>&1
if errorlevel 1 (
  echo.
  echo   请先右键这个文件，选「以管理员身份运行」。
  echo.
  pause
  exit /b
)

echo 正在放行防火墙端口 8765……
netsh advfirewall firewall delete rule name="背单词1604" >nul 2>&1
netsh advfirewall firewall add rule name="背单词1604" dir=in action=allow protocol=TCP localport=8765 profile=any
echo 正在把当前 WiFi 的网络位置改成「专用」（专用网络才允许别的设备访问）……
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-NetConnectionProfile | Where-Object { $_.NetworkCategory -eq 'Public' } | ForEach-Object { Set-NetConnectionProfile -InterfaceIndex $_.InterfaceIndex -NetworkCategory Private }"
echo.
echo   完成。现在用手机打开  http://电脑IP:8765/ping  ，能看到 pong 就说明通了。
echo.
pause