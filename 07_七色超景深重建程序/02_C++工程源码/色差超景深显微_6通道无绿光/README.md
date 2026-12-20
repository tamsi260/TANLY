# 七色分时色差超景深显微镜软件系统（V3）

面向 **19.6× 定制色散物镜（NA 0.44）+ 1× 同轴镜筒 + 图谱 GPM174M（IMX249 12-bit 全局快门）** 的跨平台超景深成像与三维形貌重建软件。

## 系统架构亮点

1. **光学物理防呆与 12-bit 全链路精度**：
   - 全链路保持 `uint16` / `float32`，杜绝提前量化为 8-bit 造成的深度信息损失。
   - **去反射率（Albedo-Invariant）预处理**：通过局部对比度归一化与梯度域特征，剥离 PCB 绿油/金属铜金等不同材质的光谱反射率差异，防止网络将“颜色吸收”误判为“离焦”。
   - **2D 亚像素畸变场（Warp LUT）+ Bicubic 重采样**：消除 3% 横向色差及边缘径向畸变残留。
2. **版本化 `.ccal` 标定包与 `.raw7` 离线回放**：
   - `.ccal` 内含暗场/平场、7 通道亚像素 Warp LUT、焦面响应曲线、每通道曝光配方以及 FNV-1a/CRC 完整性校验。
   - `.raw7` 支持无损录制与回放原始 7 通道 12-bit 数据，脱离真机即可全流程调试与回归测试。
3. **双算法引擎（传统物理基线 + AI 实时推理）**：
   - 传统基线：多尺度拉普拉斯/Tenengrad 聚焦响应 + Soft-argmax 亚像素 DFD + 置信度加权融合 + 边缘保持平滑。
   - AI 引擎：ONNX Runtime 跨平台封装（macOS ARM64 启用 CoreML EP 调用 M4 神经网络引擎，Windows 支持 CPU/DirectML），固定输入尺寸 `1×7×704×704`，支持启动预热（Warm-up）与数值一致性校验。
4. **计量级测量与导出**：
   - RANSAC + 最小二乘平面调平（抗台阶边缘与噪点干扰）。
   - ISO 5436-1 风格台阶高度测算（上下平台中位数/均值差 + 重复性标准差 ±σ）。
   - 任意截面轮廓提取与带真实物理比例尺的 PLY / CSV / 16-bit PGM 导出。

## 目录结构

- `include/edof/` & `src/`：C++20 核心库、HAL 硬件抽象、算法引擎与 Qt 6 桌面界面。
- `tests/test_pipeline.cpp`：端到端自动化测试与 80 µm 台阶黄金基准验证。
- `python/`：Windows 训练端工具链（基于 Zemax 色焦移曲线的 10,000 组物理仿真、双分支残差 U-Net 训练、ONNX 导出与 CoreML 算子/精度校验）。

## 构建方法

### Windows (MSVC + Qt 6.8.3)
```powershell
cmake -S . -B build -DCMAKE_PREFIX_PATH="C:/Qt/6.8.3/msvc2022_64"
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
```

### macOS (Apple Silicon M4 + ONNX Runtime CoreML)
```bash
cmake -S . -B build \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_PREFIX_PATH="/opt/homebrew/opt/qt" \
  -DEDOF_ENABLE_ONNXRUNTIME=ON \
  -DONNXRUNTIME_ROOT="/opt/homebrew/opt/onnxruntime" \
  -DEDOF_ENABLE_TOUPCAM=ON \
  -DTOUPCAM_ROOT="/path/to/toupcam_sdk"
cmake --build build -j
```

## Python 训练与 ONNX 导出（Windows RTX 4070 Ti SUPER）
```bash
cd python
pip install -r requirements.txt
python optics_sim.py --out_dir ./sim_data --num_samples 200
python train.py --data_dir ./sim_data --epochs 50 --out_ckpt ./edof_best.pt
python export_and_verify_onnx.py --ckpt ./edof_best.pt --out_onnx ./edof_depth_net.onnx
```
