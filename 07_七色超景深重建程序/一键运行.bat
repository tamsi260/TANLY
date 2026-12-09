@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
echo ==========================================================
echo   七色分时超景深显微镜 —— 超景深图与 3D 模型一键合成
echo   （v2 算法；旧版可用 python reconstruct_7ch.py 单独运行）
echo ==========================================================
echo.
if "%~1"=="" (
    echo [演示模式] 未拖入图片文件夹，自动生成 7 张 V3.0 仿真图并合成...
    python reconstruct_7ch_v2.py
) else (
    echo [实拍模式] 正在处理文件夹: "%~1"
    python reconstruct_7ch_v2.py --input-dir "%~1"
)
echo.
if exist "output_v2\summary_result.png" (
    echo 已生成结果，正在打开输出目录...
    start "" "output_v2\summary_result.png"
)
pause
