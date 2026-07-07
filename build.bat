@echo off
echo ========== 构建 Local LLM Chat ==========
echo.

cd /d "%~dp0"

echo [1/3] 安装依赖...
call python -m pip install -r requirements.txt -q

echo [2/3] 清理旧构建...
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build

echo [3/3] 打包为单文件 EXE...
call python -m PyInstaller --onefile --windowed ^
    --name "LLM聊天工具" ^
    --icon NONE ^
    --add-data "core;core" ^
    --add-data "ui;ui" ^
    --hidden-import PySide6.QtCore ^
    --hidden-import PySide6.QtWidgets ^
    --hidden-import PySide6.QtGui ^
    --hidden-import httpx ^
    --hidden-import markdown ^
    --hidden-import pygments ^
    --hidden-import pygments.lexers ^
    --hidden-import pygments.styles ^
    --hidden-import pygments.formatters ^
    main.py

echo.
echo ========== 构建完成! ==========
echo 输出文件: dist\LLM聊天工具.exe
echo.
pause
