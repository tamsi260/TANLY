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
    echo [图形界面] 启动 6/7 通道超景深与 3D 重建工作台...
    python app_gui.py
) else (
    echo [实拍模式] 正在处理文件夹（6 通道优化模式，屏蔽 CH4）: "%~1"
    python reconstruct_7ch_v2.py --input-dir "%~1"
    echo.
    if exist "output_v2\summary_result.png" (
        echo 已生成结果，正在打开汇总大图...
        start "" "output_v2\summary_result.png"
    )
    pause
)
