# -*- coding: utf-8 -*-
"""色散共焦超景深显微镜 — 参数计算器 (基于 19.6x/0.44 色散物镜 + GPM174M).

用法:  python design_calc.py            # 打印全部参数表
输出:  design_report.md (同内容), 供文档引用
"""
import math

# ----------------------------------------------------------------------------
# 1. 硬件输入
# ----------------------------------------------------------------------------
OBJ = dict(M=19.6, NA=0.44, lam0=0.55, band=(0.450, 0.650), shift=199.0,
           field_half=0.100, wd=(1.783, 1.982))
CAM = dict(w=1920, h=1200, pix=5.86e-3, bits=12)          # mm
TUBE_F = 200.0                                             # mm, 镜筒管镜焦距(待核实)

# 由 Zemax 色焦移图数字化得到的 z(lambda), d = lambda_nm - 550
C3, C2, C1, C0 = 9.3199e-6, -0.00301373, 0.915038, -0.620951


def z_of_lam(lam_nm):
    d = lam_nm - 550.0
    return ((C3 * d + C2) * d + C1) * d + C0


def slope(lam_nm):
    d = lam_nm - 550.0
    return 3 * C3 * d * d + 2 * C2 * d + C1


# ----------------------------------------------------------------------------
# 2. 基础光学量
# ----------------------------------------------------------------------------
lam = OBJ["lam0"]
NA = OBJ["NA"]
M = OBJ["M"]
pix_obj = CAM["pix"] * 1000.0 / M                # µm
field_img = 2 * OBJ["field_half"] * M            # mm, 中间像面视场直径
fov_sensor = (CAM["w"] * CAM["pix"] / M, CAM["h"] * CAM["pix"] / M)
r_airy = 0.61 * lam / NA
dof_wave = lam / NA ** 2
dof_2 = 2 * lam / NA ** 2
rng = OBJ["shift"]
dzdl_mean = rng / ((OBJ["band"][1] - OBJ["band"][0]) * 1000)
img_shift = rng * 1e-3 * M ** 2


def rep():
    L = []
    A = L.append
    A("# 色散共焦超景深显微镜 · 参数计算报告\n")
    A("## 1 物镜与相机\n")
    A("| 量 | 符号 | 值 | 说明 |")
    A("|---|---|---|---|")
    A("| 放大倍率 | M | %.1f× | 物镜规格 |" % M)
    A("| 数值孔径 | NA | %.2f | 样品端 |" % NA)
    A("| 工作波段 | λ | 450–650 nm | 物镜设计波段 |")
    A("| 色焦移 | Δz | %.0f µm | 全波段焦点移动 |" % rng)
    A("| 工作距离 | WD | %.3f–%.3f mm | 随波长变化 |" % OBJ["wd"])
    A("| 样品端半视场 | — | %.0f µm | 全视场 Φ%.1f mm(物方) |"
      % (OBJ["field_half"] * 1000, 2 * OBJ["field_half"]))
    A("| 相机 | — | %d×%d, %.2f µm, %d bit | IMX249, 全局快门 |"
      % (CAM["w"], CAM["h"], CAM["pix"] * 1000, CAM["bits"]))
    A("")
    A("## 2 由硬件直接决定的分辨率与视场\n")
    A("| 量 | 公式 | 值 |")
    A("|---|---|---|")
    A("| 衍射极限半径 | 0.61λ/NA | %.3f µm |" % r_airy)
    A("| 艾里斑直径 | 1.22λ/NA | %.3f µm |" % (2 * r_airy))
    A("| 像元对应物方 | pix/M | %.3f µm |" % pix_obj)
    A("| 采样率 | 艾里直径/像元 | %.2f px/Airy |" % (2 * r_airy / pix_obj))
    A("| 中间像面视场 | 2×half×M | %.2f mm |" % field_img)
    A("| 相机可覆盖物方 | sensor/M | %.3f × %.3f mm |" % fov_sensor)
    A("| 有效视场像素 | field_img/pix | %.0f px |" % (field_img / CAM["pix"]))
    A("| 景深(波动) | λ/NA² | %.2f µm |" % dof_wave)
    A("| 景深(峰峰) | 2λ/NA² | %.2f µm |" % dof_2)
    A("| 色散行程/景深 | Δz/DOF | %.0f× (波动) / %.0f× (峰峰) |"
      % (rng / dof_wave, rng / dof_2))
    A("| 平均色散率 | Δz/Δλ | %.3f µm/nm |" % dzdl_mean)
    A("| 像方色焦移 | Δz·M² | %.1f mm |" % img_shift)
    A("")
    A("## 3 色散曲线 z(λ)（数字化自 Zemax 图，供设计用）\n")
    A("| λ/nm | z/µm | dz/dλ (µm/nm) |")
    A("|---|---|---|")
    for l in range(450, 651, 10):
        A("| %d | %+.1f | %.3f |" % (l, z_of_lam(l), slope(l)))
    A("")
    A("曲线三次拟合: z(λ)=%.4g·d³%+.4g·d²%+.4g·d%+.4g, d=λ−550 nm"
      % (C3, C2, C1, C0))
    A("端点: z(450)=%+.1f µm, z(650)=%+.1f µm, 跨度 %.1f µm"
      % (z_of_lam(450), z_of_lam(650), z_of_lam(650) - z_of_lam(450)))
    A("斜率变化: %.2f µm/nm @450 → %.2f µm/nm @650，非线性比 %.1f:1"
      % (slope(450), slope(650), slope(450) / slope(650)))
    A("")
    return "\n".join(L)


def filters(n, lo=450, hi=650, fwhm=10.0):
    """等波长间隔滤光片组，返回 (λ, z, Δz, 与DOF之比, 带宽对应轴向模糊)."""
    lam_s = [lo + (hi - lo) * i / (n - 1) for i in range(n)]
    rows = []
    for i, l in enumerate(lam_s):
        z = z_of_lam(l)
        dz = None if i == 0 else z - z_of_lam(lam_s[i - 1])
        rows.append((l, z, dz, None if dz is None else abs(dz) / dof_2,
                     fwhm * slope(l)))
    return rows


def rep_filters():
    L = ["## 4 滤光片组设计（等波长间隔）\n"]
    for n, lo, hi in ((12, 450, 570), (16, 450, 600), (21, 450, 650)):
        rows = filters(n, lo, hi)
        span = abs(rows[-1][1] - rows[0][1])
        steps = [r[3] for r in rows[1:]]
        A = L.append
        A("### %d 片，%d–%d nm（跨度 %.0f µm，平均步距 %.1f µm）\n"
          % (n, lo, hi, span, span / (n - 1)))
        A("| λ/nm | z/µm | 相邻Δz/µm | Δz/DOF(峰峰) | 10nm带宽轴向模糊/µm |")
        A("|---|---|---|---|---|")
        for r in rows:
            A("| %.0f | %+.1f | %s | %s | %.1f |"
              % (r[0], r[1], "—" if r[2] is None else "%+.1f" % r[2],
                 "—" if r[3] is None else "%.1f" % r[3], r[4]))
        A("")
        A("步距/DOF: 最小 %.1f，最大 %.1f；建议判据 ≤3 为可接受。\n"
          % (min(steps), max(steps)))
    return "\n".join(L)


def rep_precision():
    L = ["## 5 轴向精度估算\n"]
    A = L.append
    A("轴向定位不确定度 δz ≈ δλ_eff · |dz/dλ|，δλ_eff 为光谱定心精度（非带宽本身）；")
    A("按峰值定心可达带宽/10 ~ 带宽/50，取保守的 1/10：\n")
    A("| 波长选择方案 | 带宽 | 步数 | δλ_eff | 450nm处δz | 550nm处δz | 650nm处δz |")
    A("|---|---|---|---|---|---|---|")
    for name, bw, n in (("滤光轮 10 nm", 10, 16), ("单色仪 2 nm", 2, 100),
                        ("光谱仪 0.3 nm", 0.3, 1)):
        dl = bw / 10.0
        A("| %s | %.1f nm | %d | %.2f nm | %.2f µm | %.2f µm | %.2f µm |"
          % (name, bw, n, dl, dl * slope(450), dl * slope(550), dl * slope(650)))
    A("")
    A("焦栈法（清晰度峰）另受纹理与信噪比限制，实测通常 0.5–2 µm；")
    A("光谱峰值法不依赖纹理，光滑表面同样可用。\n")
    return "\n".join(L)


if __name__ == "__main__":
    txt = "\n".join([rep(), rep_filters(), rep_precision()])
    print(txt)
    with open("design_report.md", "w", encoding="utf-8") as f:
        f.write("<!-- 由 design_calc.py 生成 -->\n\n" + txt)
    print("\n[saved] design_report.md")
