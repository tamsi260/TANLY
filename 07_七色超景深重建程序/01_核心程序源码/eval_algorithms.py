# -*- coding: utf-8 -*-
r"""
算法对比评估：旧版（reconstruct_7ch.py） vs v2（reconstruct_7ch_v2.py）

对比四组：
  A  legacy-as-is      旧程序原样（通道焦面按 z 区间等分 7 段 → 通道表整体错位）
  B  legacy+table      旧程序 + 通道表改为按设计波长取 Zemax 焦面（只修 bug）
  C  v2                新版（PSF 响应对照表匹配 + 代价裕度置信度 + 引导滤波）

真值：合成数据 aux/depth_um.png（uint16 编码 v/256 + (-114.5)），即生成端使用的
      hybrid 深度模型，是这批数据唯一可用的公共基准。

用法：
  python eval_algorithms.py --root "E:\比赛\挑战杯\08_七色合成数据\output_7ch" --n 8
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import time
from pathlib import Path

import numpy as np
from PIL import Image

import reconstruct_7ch as L
import reconstruct_7ch_v2 as V

GT_SCALE, GT_OFFSET = 256.0, -114.5


def load_field(d: Path, n: int = 7):
    imgs = []
    for i in range(1, n + 1):
        p = d / f"CH{i}.png"
        if not p.exists():
            raise FileNotFoundError(p)
        imgs.append(V.read_gray_float(p))
    raw = np.stack(imgs, 0)
    gt = None
    gp = d / "aux" / "depth_um.png"
    if gp.exists():
        gt = np.asarray(Image.open(gp)).astype(np.float32) / GT_SCALE + GT_OFFSET
    return raw, gt


def metrics(depth: np.ndarray, gt: np.ndarray, mask: np.ndarray | None = None) -> dict:
    e = depth - gt
    if mask is not None:
        e = e[mask]
    if e.size == 0:
        return dict(mae=float("nan"), rmse=float("nan"), bias=float("nan"),
                    p95=float("nan"), bad3=float("nan"), bad10=float("nan"))
    return dict(
        mae=float(np.mean(np.abs(e))),
        rmse=float(np.sqrt(np.mean(e ** 2))),
        bias=float(np.mean(e)),
        p95=float(np.percentile(np.abs(e), 95)),
        bad3=float(np.mean(np.abs(e) > 3.0)),
        bad10=float(np.mean(np.abs(e) > 10.0)),
    )


def texture_mask(raw: np.ndarray, ratio: float = 2.2) -> np.ndarray:
    """
    「DFD 可解」掩膜：只用输入图像自身判断，与待评算法无关。

    判据 = 绝对结构能量，而不是通道间相对对比度：
    逐通道取 3 px 带通 → 5×5 均值能量 E_i，取跨通道最大值 emax（=「若该处有结构，
    至少有一个通道是锐的」），再以 emax 的中位数的 ratio 倍为门限。
    背景噪声底在各通道都差不多，相对对比度也能超过阈值（实测会给出 96% 覆盖率的假掩膜），
    但绝对能量过不了门限，所以必须用绝对量。
    """
    n = raw.shape[0]
    E = np.stack([V._box_filter(np.abs(raw[i] - V.gaussian_blur(raw[i], 3.0)), 5) for i in range(n)], 0)
    emax = E.max(axis=0)
    return emax > ratio * float(np.median(emax))


def rough_metrics(depth: np.ndarray, gt: np.ndarray, block: int = 24) -> dict:
    """块均值误差：滤掉逐像素噪声，只看是否是系统性错位。"""
    h, w = gt.shape
    h2, w2 = h // block * block, w // block * block
    a = depth[:h2, :w2].reshape(h2 // block, block, w2 // block, block).mean(axis=(1, 3))
    b = gt[:h2, :w2].reshape(h2 // block, block, w2 // block, block).mean(axis=(1, 3))
    e = a - b
    return dict(blk_mae=float(np.mean(np.abs(e))), blk_rmse=float(np.sqrt(np.mean(e ** 2))),
                blk_bias=float(np.mean(e)))


def edof_stats(edof: np.ndarray) -> dict:
    gy, gx = np.gradient(edof)
    return dict(sharp=float(np.mean(np.hypot(gx, gy))), clip=float(np.mean(edof > 0.999)),
                mean=float(np.mean(edof)))


def design_channels(csv_path: Path, cfgL):
    """按设计波长取焦面，仍用旧程序的 ChannelSpec 结构（用于 B 组）。"""
    cfgs = V.V3Config()
    vch = V.load_channels(csv_path, cfgs, mode="design")
    out = []
    for c in vch:
        dz = 28.4
        out.append(L.ChannelSpec(idx=c.idx, lam_min=c.lam_center - 10.0, lam_max=c.lam_center + 10.0,
                                 lam_center=c.lam_center, z_min=c.z_center - dz / 2,
                                 z_max=c.z_center + dz / 2, z_center=c.z_center,
                                 mag_scale=c.mag_scale))
    return out


def run_legacy(raw, channels, cfgL):
    aligned = L.preprocess_stack(raw, channels)
    edof, depth, conf = L.reconstruct_edof_and_depth(aligned, channels, cfgL)
    return edof, depth, conf


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent.parent / "05_数据集" / "七色合成与反向标定" / "output_7ch"))
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    base = Path(__file__).resolve().parent
    out = Path(args.out) if args.out else base / "eval_out"
    out.mkdir(parents=True, exist_ok=True)
    csv_path = base / "zemax_axial_curve.csv"

    fields = sorted([p for p in Path(args.root).glob("**/CH1.png")])[: args.n]
    if not fields:
        print("未找到视场")
        return 1

    cfgL = L.V3Config()
    cfgs = V.V3Config()
    ch_bin = L.load_channels(csv_path, cfgL)              # 旧行为
    ch_des = design_channels(csv_path, cfgL)              # 修正通道表
    ch_v2 = V.load_channels(csv_path, cfgs, mode="design")

    rows: list[dict] = []
    for k, f in enumerate(fields, 1):
        d = f.parent
        raw, gt = load_field(d)
        if gt is None:
            continue
        rec: dict = dict(field=str(d.relative_to(args.root)),
                         label=str(d.relative_to(args.root)).split("\\")[0])
        tm = texture_mask(raw)
        rec["tex_ratio"] = float(tm.mean())

        runs = {}
        t0 = time.time()
        runs["A"] = run_legacy(raw, ch_bin, cfgL)
        rec["A_time"] = time.time() - t0
        t0 = time.time()
        runs["B"] = run_legacy(raw, ch_des, cfgL)
        rec["B_time"] = time.time() - t0
        t0 = time.time()
        res = V.reconstruct(raw, ch_v2, cfgs, pixel_um=cfgs.obj_pixel_um)
        rec["C_time"] = time.time() - t0
        runs["C"] = (res["edof"], res["depth"], res["conf"])

        for p, (edof, depth, _conf) in runs.items():
            rec.update({f"{p}_{k}": v for k, v in metrics(depth, gt).items()})
            rec.update({f"{p}t_{k}": v for k, v in metrics(depth, gt, tm).items()})
            rec.update({f"{p}blk_{k}": v for k, v in rough_metrics(depth, gt).items()})
            rec.update({f"{p}edof_{k}": v for k, v in edof_stats(edof).items()})

        rows.append(rec)
        print(f"[{k}/{len(fields)}] {rec['field']}  纹理占比={rec['tex_ratio'] * 100:.1f}%\n"
              f"   A 全域MAE={rec['A_mae']:6.2f} bias={rec['A_bias']:+6.2f} | 纹理区MAE={rec['At_mae']:6.2f} bad>10={rec['At_bad10'] * 100:5.1f}%\n"
              f"   B 全域MAE={rec['B_mae']:6.2f} bias={rec['B_bias']:+6.2f} | 纹理区MAE={rec['Bt_mae']:6.2f} bad>10={rec['Bt_bad10'] * 100:5.1f}%\n"
              f"   C 全域MAE={rec['C_mae']:6.2f} bias={rec['C_bias']:+6.2f} | 纹理区MAE={rec['Ct_mae']:6.2f} bad>10={rec['Ct_bad10'] * 100:5.1f}%")

        if k == 1:
            np.savez(out / "first_field.npz", gt=gt, tex=tm,
                     a=runs["A"][1], b=runs["B"][1], c=runs["C"][1],
                     edof_a=runs["A"][0], edof_b=runs["B"][0], edof_c=runs["C"][0], conf=res["conf"])
            Image.fromarray((raw[3] * 255).astype(np.uint8)).save(out / "first_field_ch4.png")

    with open(out / "eval_metrics.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    def agg(prefix, key):
        vals = [r[f"{prefix}_{key}"] for r in rows if f"{prefix}_{key}" in r]
        return float(np.mean(vals)) if vals else float("nan")

    summary = {}
    for p in ("A", "B", "C"):
        summary[p] = {k: agg(p, k) for k in ("mae", "rmse", "bias", "p95", "bad3", "bad10",
                                             "blk_mae", "blk_bias")}
        summary[p].update({f"t_{k}": agg(f"{p}t", k) for k in ("mae", "rmse", "bias", "p95", "bad3", "bad10")})
    summary["tex_ratio"] = float(np.mean([r["tex_ratio"] for r in rows]))
    summary["edof"] = {p: {k: float(np.mean([r[f"{p}edof_{k}"] for r in rows]))
                           for k in ("sharp", "clip", "mean")} for p in ("A", "B", "C")}
    summary["time"] = {p: float(np.mean([r[f"{p}_time"] for r in rows])) for p in ("A", "B", "C")}
    (out / "eval_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    names = {"A": "旧版原样", "B": "旧版+通道表", "C": "v2"}
    print("\n===== 平均（{} 个视场，纹理区占比 {:.1f}%） =====".format(len(rows), summary["tex_ratio"] * 100))
    print(f"{'方案':<14}{'全域MAE':>9}{'全域bias':>10}{'纹理MAE':>10}{'纹理RMSE':>10}"
          f"{'纹理p95':>9}{'bad>10':>8}{'耗时s':>8}")
    for p in ("A", "B", "C"):
        s = summary[p]
        print(f"{names[p]:<14}{s['mae']:>9.2f}{s['bias']:>+10.2f}{s['t_mae']:>10.2f}{s['t_rmse']:>10.2f}"
              f"{s['t_p95']:>9.2f}{s['t_bad10'] * 100:>7.1f}%{summary['time'][p]:>8.2f}")
    print("\nEDOF: " + " | ".join(
        f"{names[p]} 锐度={summary['edof'][p]['sharp']:.4f} 截顶={summary['edof'][p]['clip'] * 100:.1f}% "
        f"均值={summary['edof'][p]['mean']:.3f}" for p in ("A", "B", "C")))
    print(f"\n输出目录: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
