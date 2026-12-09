# 七色分时色差 · 合成训练数据（CCCID_V2 逆向）

从 **CCCID_V2（宫颈细胞学 TCT，CC BY-NC 4.0）** 的 11 层焦栈逆向生成 V3 方案
（七色分时色差超景深显微镜）会在探测器上拍到的 **7 张单色通道图**，用于多通道融合 / 深度反演网络的训练与验证。

- 生成脚本：[gen_7ch_from_cccid.py](gen_7ch_from_cccid.py)
- 输出目录：`output_7ch/`
- 清单：`output_7ch/manifest.csv`（每个视场一行）
- 审查用联系表：`output_7ch/preview_contact_sheet.jpg`

## 1. 源数据

`05_数据集/CCCID_V2_20807462/`

| 项目 | 值 |
|---|---|
| 压缩包 | `CCCID_V2_HSIL.zip`（161 视场）、`CCCID_V2_LSIL.zip`（约 161 视场） |
| 命名 | `<病例>_(<x>,<y>,<焦面号>).jpeg`，焦面号 0–10 |
| 单视场 | 11 张 384×384 RGB，**官方 README：acquired at 1 µm focus intervals**（轴向 10 µm） |
| 类别目录 | `10. Superficial-type_Dysplastic_Cells`、`14. Deep-layer_Dysplastic_Cells`、`15. Carcinoma_in_Situ_Cells` 等 |

## 2. 逆向模型（物理链路）

```
11 层焦栈 ──聚焦评价──► 焦栈深度 d_focus
    └──EDOF──► 光学密度(1−亮度) ──► 形貌深度 d_density ──┐
                                                          ├─ hybrid(0.7/0.3) ─► 深度场 z(x,y) ∈ [z_lo, z_hi]
深度场 ─► 7 个波段的轴向焦移 z_i（读 07_七色超景深重建程序/zemax_axial_curve.csv）
    └─► 逐层几何离焦模糊 σ = hypot(0.21·0.55/NA, 0.32·NA·|z − z_i|)/像元
        └─► 横向色差 3% ─► 逐通道自动曝光 ─► 视场渐晕 + 读出噪声 ─► CH1..CH7
```

| 参数 | 默认值 | 说明 |
|---|---|---|
| `NA` | 0.44 | V3 物镜数值孔径 |
| `mag` | 19.6 | 放大倍率 |
| `fov_um` / `size` | 142 µm / 960 px | 384 px 原图视场映射到 960×960，像元 0.148 µm |
| 波段 | 459 / 478 / 500 / 524 / 551 / 584 / 626 nm | 与 Zemax 采样点一致 |
| 通道焦移 z_i | −114.5, −87.4, −57.5, −29.0, −1.0, +28.2, +57.0 µm | 由 Zemax 曲线插值 |
| 深度量程 | z_lo=−114.5 → z_hi=+57.0 µm（171.5 µm） | 即 **轴向放大 k≈17.2×** |
| 深度模型 | `hybrid` | 0.7×光学密度厚度场 + 0.3×焦栈深度 |

> ⚠️ **轴向放大 k 是训练用的仿真设定**：真实宫颈涂片细胞厚度仅 3–8 µm，远小于本系统 28 µm 的通道间距。
> 若按 1:1 映射，7 个通道几乎全部同焦（分层不可见、网络学不到通道—深度对应关系）。
> 用 `--z-span-um 10` 可得到“物高真实、但分层极弱”的对照数据。

### 与真实系统的差异（域间隙，务必在论文里写明）

1. **光谱**：源图是 RGB 亮场染色像，不是 7 条窄带光谱；脚本用 sRGB 三原色的高斯响应做光谱代理（短波偏蓝、长波偏红），并按通道做自动曝光归一化。
2. **深度**：优先用光学密度当作“厚度场”（核最厚、胞质次之、背景最薄），焦栈只贡献 30% 的起伏；这不是实测三维形貌。
3. **像差**：只模拟了离焦 + 3% 径向横向色差，未模拟球差、场曲、杂散光、染色批次差异。

## 3. 输出结构

```
output_7ch/
├─ manifest.csv                     # dataset,class,case,x,y,dir,n_planes,depth_mode
├─ preview_contact_sheet.jpg        # 抽样审查表：7ch | depth | CH1 | CH4 | CH7
├─ HSIL/15. Carcinoma_in_Situ_Cells/001_1234_5678/   ← 一个视场一个文件夹
│  ├─ CH1.png  …  CH7.png           # 16 bit 灰度，960×960，按波长顺序
│  ├─ meta.json                     # 本视场全部参数
│  └─ aux/
│     ├─ edof.png                   # 全清晰参考（16 bit）
│     ├─ depth_um.png               # 深度真值（16 bit）
│     ├─ depth_colormap.png         # 深度伪彩
│     └─ composite_7ch.png          # 七通道逐波长伪彩叠加
└─ LSIL/…
```

每个视场文件夹内**只有 `CH1.png`–`CH7.png` 七个文件**（外加 `meta.json` 与 `aux/`），
直接 `glob("CH*.png")` 排序即得通道序列，不会被 EDOF / 深度图干扰。

**深度真值编码**：`uint16`，`depth_um = v/256 − 114.5`（1 LSB = 1/256 µm ≈ 3.9 nm）。

## 4. 用法

```powershell
$py = "C:\Users\mm\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
$env:PYTHONIOENCODING = "utf-8"
cd E:\比赛\挑战杯\08_七色合成数据

# 抽样 8 个视场 + 联系表
& $py gen_7ch_from_cccid.py --limit 8 --demo

# 全量（322 视场，约 20–30 分钟，约 4 GB）
& $py gen_7ch_from_cccid.py --demo

# 变体：更真实的薄层物高
& $py gen_7ch_from_cccid.py --z-span-um 10 --out output_7ch_span10

# 变体：只用焦栈估深 / 只用密度分层
& $py gen_7ch_from_cccid.py --depth-mode focus --out output_7ch_focus
& $py gen_7ch_from_cccid.py --depth-mode density --out output_7ch_density
```

依赖仅 `numpy` + `PIL`（本机 dsh 运行时无 scipy / matplotlib）。

## 5. 接到重建流水线

`07_七色超景深重建程序/reconstruct_7ch.py` 的输入约定与本输出一致：
7 张同尺寸灰度图（>255 时按 65535 归一化）、`960×960`、像元 0.148 µm、通道顺序 CH1→CH7。
把某视场目录下的 `CH1.png`…`CH7.png` 按文件名排序喂给它的 `load`/`reconstruct` 路径即可；
深度真值 `aux/depth_um.png` 可直接作为 DFD 误差评估的 ground truth。

## 6. 许可

源数据 CC BY-NC 4.0（非商业，需署名）。本目录生成物属**衍生数据**，同样仅可用于非商业研究与竞赛用途，对外发表/参赛须标注 CCCID_V2 出处。
