@echo off
chcp 65001 > nul
echo.
echo ==============================================================
echo.
echo              智能旅游助手 - 启动程序
echo.
echo ==============================================================
echo.

cd /d "%~dp0"

echo [1/4] 检查Python环境...
python3.8 --version
if errorlevel 1 (
    echo [错误] 未找到Python 3.8
    echo 请确保已安装Python 3.8
    pause
    exit /b 1
)
echo.

echo [2/4] 检查依赖...
python3.8 -c "import flask; import requests; import pandas; print('  Flask:', flask.__version__); print('  Requests: OK'); print('  Pandas: OK')"
if errorlevel 1 (
    echo [错误] 依赖缺失，请运行: python3.8 -m pip install -r requirements.txt
    pause
    exit /b 1
)
echo.

echo [3/4] 加载知识库...
python3.8 -c "from knowledge_qa import KnowledgeBase; kb = KnowledgeBase('./knowledge_base'); print('  知识库文档数:', kb.count())"
if errorlevel 1 (
    echo [错误] 知识库加载失败
    pause
    exit /b 1
)
echo.

echo [4/4] 检查千问模型配置...
python3.8 -c "from qianwen import QianwenModel; q = QianwenModel(); print('  API配置:', '已配置' if q.is_configured() else '未配置'); print('  模型:', q.model_name)"
echo.

echo ==============================================================
echo.
echo 准备启动Flask服务器...
echo 访问地址: http://localhost:5000
echo 按 Ctrl+C 可以停止服务器
echo.
echo ==============================================================
echo.
echo 启动中，请稍候...
echo.

python3.8 app.py

pause
