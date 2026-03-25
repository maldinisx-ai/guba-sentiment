@echo off
chcp 65001 >nul
echo ========================================
echo   MiroFish 依赖安装
echo ========================================
echo.

cd /d "%~dp0"

REM 检查是否已经安装过
pip show flask >nul 2>&1
if %errorlevel% equ 0 (
    echo.
    echo [提示] 依赖已经安装，无需重复安装
    echo.
    echo 如需重新安装，请先卸载:
    echo   pip uninstall flask networkx -y
    echo.
    pause
    exit /b 0
)

echo [1/4] 升级 pip...
python -m pip install --upgrade pip
echo.

echo [2/4] 安装基础依赖...
pip install -r requirements.txt
echo.

echo [3/4] 安装扩展依赖...
echo 安装 networkx（知识图谱需要）...
pip install networkx
echo.

echo [4/4] 可选依赖（FinBERT）...
echo.
echo 如需使用 FinBERT 深度学习情绪分析，请运行:
echo   pip install transformers torch
echo.

echo ========================================
echo   依赖安装完成!
echo ========================================
echo.
echo 运行测试: run_all_tests.bat
echo 启动 Web UI: start_web_ui.bat
echo.
pause
