@echo off
chcp 65001 >nul
cls
echo.
echo     ╔════════════════════════════════════════╗
echo     ║                                        ║
echo     ║      MiroFish 项目启动器              ║
echo     ║                                        ║
echo     ║   多智能体股票舆情预测系统              ║
echo     ║                                        ║
echo     ╚════════════════════════════════════════╝
echo.
echo     请选择操作:
echo.
echo     [1] 安装依赖
echo     [2] 运行所有测试
echo     [3] 启动 Web UI
echo     [4] 查看项目状态
echo     [0] 退出
echo.
echo     ========================================
echo.

set /p choice="请输入选项 [0-4]: "

if "%choice%"=="1" goto install
if "%choice%"=="2" goto tests
if "%choice%"=="3" goto webui
if "%choice%"=="4" goto status
if "%choice%"=="0" goto end

:install
call install_dependencies.bat
goto menu

:tests
call run_all_tests.bat
goto menu

:webui
call start_web_ui.bat
goto menu

:status
cls
echo.
echo     ========================================
echo     项目状态报告
echo     ========================================
echo.
echo     已完成的模块:
echo     [OK] FinBERT 集成
echo     [OK] 数据结构化完善
echo     [OK] 数据去噪增强
echo     [OK] InstituteAgent
echo     [OK] AnalystAgent
echo     [OK] 智能体间交流机制
echo     [OK] GraphRAG 知识图谱
echo     [OK] Web UI 可视化界面
echo.
echo     项目文件:
dir /b src\agents\*.py
echo.
echo     测试文件:
dir /b test_*.py
echo.
pause
goto menu

:end
echo.
echo     感谢使用 MiroFish!
echo.
timeout /t 3 >nul
exit
