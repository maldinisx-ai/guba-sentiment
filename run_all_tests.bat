@echo off
chcp 65001 >nul
echo ========================================
echo   MiroFish Test Suite
echo ========================================
echo.

REM 切换到项目目录
cd /d "%~dp0"

REM 快速检查依赖
pip show flask >nul 2>&1
if %errorlevel% neq 0 (
    echo [提示] 依赖未安装，正在安装...
    call install_dependencies.bat
    echo.
)

echo [1/5] 测试情绪分析器...
python test_sentiment_analyzers.py
if %errorlevel% neq 0 (
    echo [失败] 情绪分析器测试失败
    pause
    exit /b 1
)
echo [OK] 情绪分析器测试通过
echo.

echo [2/5] 测试集成模块...
python test_integration.py
if %errorlevel% neq 0 (
    echo [失败] 集成测试失败
    pause
    exit /b 1
)
echo [OK] 集成测试通过
echo.

echo [3/5] 测试机构智能体...
python test_institute_agent.py
if %errorlevel% neq 0 (
    echo [失败] 机构智能体测试失败
    pause
    exit /b 1
)
echo [OK] 机构智能体测试通过
echo.

echo [4/5] 测试分析师智能体...
python test_analyst_agent.py
if %errorlevel% neq 0 (
    echo [失败] 分析师智能体测试失败
    pause
    exit /b 1
)
echo [OK] 分析师智能体测试通过
echo.

echo [5/5] 测试知识图谱...
python test_knowledge_graph.py
if %errorlevel% neq 0 (
    echo [失败] 知识图谱测试失败
    pause
    exit /b 1
)
echo [OK] 知识图谱测试通过
echo.

echo ========================================
echo   所有测试通过!
echo ========================================
pause
