@echo off
chcp 936 >nul
title 背单词 1604
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo.
  echo 没找到 Python。请先到 python.org 下载安装 Python 3，
  echo 安装时记得勾选 "Add Python to PATH"，装完再双击本文件。
  echo.
  pause
  exit /b
)

echo 正在启动「背单词 1604」……
start "背单词1604-服务(别关这个窗口)" /min cmd /c "python app\server.py"
timeout /t 2 /nobreak >nul
start "" http://127.0.0.1:8765/

echo.
echo 电脑上已经打开页面。
echo 手机要连同一个 WiFi，输入上面窗口里显示的「手机」地址，或者扫二维码。
echo 关掉那个服务窗口（或直接关机）就停止服务，数据不会丢。
echo.
pause