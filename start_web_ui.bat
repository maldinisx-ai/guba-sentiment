@echo off
chcp 65001 >nul
echo ========================================
echo   MiroFish Web UI Launcher
echo ========================================
echo.

REM 切换到项目目录
cd /d "%~dp0"

REM 检查 Python 是否安装
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] Python 未安装或不在 PATH 中
    echo 请先安装 Python 3.8+
    pause
    exit /b 1
)

echo [1/2] 检查依赖...
pip show flask >nul 2>&1
if %errorlevel% neq 0 (
    echo [提示] 首次运行，正在安装依赖...
    echo     这只需要执行一次
    echo.
    call install_dependencies.bat
)

echo [2/2] 启动 Web UI 服务器...
echo.
echo ========================================
echo   Web UI 正在启动
echo   请在浏览器中访问: http://localhost:5000
echo   按 Ctrl+C 停止服务器
echo ========================================
echo.

REM 启动 Flask 应用
cd web_ui
python app.py

REM 如果服务器异常退出
echo.
echo ========================================
echo   服务器已停止
echo ========================================
pause
