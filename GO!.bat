@echo off

REM 设置颜色
echo [92m=============================================[0m
echo [92m        LIN协议数据处理系统启动器        [0m
echo [92m=============================================[0m
echo.

REM 检查并安装依赖
echo [94m[1/3] 正在检查并安装依赖...[0m
echo.

pip install -r requirements.txt

if %errorlevel% neq 0 (
    echo [91m依赖安装失败，请检查网络连接或Python环境！[0m
    pause
    exit /b 1
)

echo [92m依赖安装成功！[0m
echo.

REM 启动Flask应用程序
echo [94m[2/3] 正在启动Flask应用程序...[0m
echo.
echo [93m应用程序将在 http://127.0.0.1:5004 运行[0m
echo [93m按 Ctrl+C 停止应用程序[0m
echo.

REM 在后台启动应用程序
start "LIN CSV Handler" cmd /k "python app.py"

REM 等待应用程序启动
echo [94m[3/3] 正在打开浏览器...[0m
echo.
timeout /t 3 /nobreak >nul

REM 打开浏览器访问应用程序
start http://127.0.0.1:5004

echo [92m启动完成！浏览器应该已经自动打开。[0m
echo [92m如果浏览器没有自动打开，请手动访问 http://127.0.0.1:5004[0m
echo.
echo [93m提示：应用程序正在后台运行，关闭此窗口不会影响应用程序[0m
echo.

REM 保持窗口打开，显示提示信息
pause
