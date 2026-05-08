@echo off
chcp 65001 >nul
echo ==========================================
echo   智能旅游助手启动脚本
echo ==========================================

:: 检查环境变量
if "%DASHSCOPE_API_KEY%"=="" (
    echo [WARNING] 未检测到 DASHSCOPE_API_KEY 环境变量
    echo.
    echo 请选择配置方式：
    echo 1. 输入API密钥（仅本次有效）
    echo 2. 跳过（将使用仅检索模式，无LLM生成）
    echo.
    set /p choice="请选择 (1/2): "
    
    if "%choice%"=="1" (
        set /p api_key="请输入API密钥: "
        set DASHSCOPE_API_KEY=%api_key%
        echo [OK] API密钥已设置
    ) else (
        echo [INFO] 跳过API配置，将使用仅检索模式
    )
) else (
    echo [OK] 检测到 DASHSCOPE_API_KEY 环境变量
)

echo.
echo 正在启动应用...
echo ==========================================

C:\Users\lenovo\.workbuddy\binaries\python\versions\3.14.3\python.exe app.py

pause
