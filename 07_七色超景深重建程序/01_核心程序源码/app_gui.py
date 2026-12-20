# -*- coding: utf-8 -*-
"""
七色分时色差编码超景深显微镜（V3.0）—— 图形化桌面软件（GUI）

功能：
  - 选择 7 张分色图文件夹，或一键使用内置 V3.0 仿真演示数据
  - 后台线程执行预处理、3% 径向色差校正、反卷积、DFD 测深、EDOF 融合与 3D 网格重建
  - 右侧多标签页实时交互查看：总览图 / 超景深图 / 伪彩深度图 / 可鼠标 360° 旋转的 3D 模型 / 7 通道原图
  - 一键打开输出目录（含 PNG / 16-bit TIFF / PLY 3D 模型 / CSV 截面数据）
"""

from __future__ import annotations

import os
import sys
import threading
import time
from pathlib import Path
from typing import Optional

import numpy as np
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
from matplotlib import cm

# 确保导入同目录的 reconstruct_7ch
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys._MEIPASS)
    APP_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent
    APP_DIR = BASE_DIR

sys.path.insert(0, str(BASE_DIR))

from reconstruct_7ch import (  # noqa: E402
    V3Config,
    ChannelSpec,
    load_channels,
    load_input_images,
    build_demo_sample,
    simulate_7ch_frames,
    preprocess_stack,
    reconstruct_edof_and_depth,
    save_outputs,
)

# v3 优化重建算法（多频段 DoG + 拉普拉斯金字塔融合）
from reconstruct_7ch_v2 import (  # noqa: E402
    V3Config as V2Config,
    detect_input_dir_and_channels,
    find_curve_csv,
    load_channels as v2_load_channels,
    load_input_images as v2_load_input_images,
    read_fits_pixel_um,
    save_align_check as v2_save_align_check,
    simulate as v2_simulate,
    reconstruct as v2_reconstruct,
    save_png_u16 as v2_save_png_u16,
)


class EDOF3DApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("多光谱分时色差超景深显微镜 V3.1 — 超景深与 3D 重建软件（支持 6/7 通道）")
        self.geometry("1280x800")
        self.minsize(1060, 680)
        self.configure(bg="#F3F5F8")

        self.cfg = V3Config()
        self.channels = load_channels(BASE_DIR / "zemax_axial_curve.csv", self.cfg)

        self.input_dir_var = tk.StringVar(value="")
        self.curve_csv_var = tk.StringVar(value="")
        self.output_dir_var = tk.StringVar(value=str(APP_DIR / "output"))
        self.use_demo_var = tk.BooleanVar(value=True)
        self.fix_ca_var = tk.BooleanVar(value=True)
        self.use_v2_var = tk.BooleanVar(value=True)
        self.six_ch_var = tk.BooleanVar(value=True)
        self.real_mode_var = tk.BooleanVar(value=True)
        self.demo_size_var = tk.IntVar(value=512)
        self.status_var = tk.StringVar(value="就绪：可直接点击“开始合成”体验演示，或选择 6 通道（屏蔽 CH4）/ 7 通道分色图文件夹。")

        self.is_running = False
        self.last_out_dir: Optional[Path] = None

        self._setup_style()
        self._build_ui()

    def _setup_style(self) -> None:
        style = ttk.Style(self)
        for theme in ("vista", "clam", "default"):
            if theme in style.theme_names():
                style.theme_use(theme)
                break
        style.configure("TFrame", background="#F3F5F8")
        style.configure("Card.TFrame", background="#FFFFFF")
        style.configure("TLabel", background="#F3F5F8", font=("Microsoft YaHei", 9))
        style.configure("Card.TLabel", background="#FFFFFF", font=("Microsoft YaHei", 9))
        style.configure("Header.TLabel", background="#1F3864", foreground="#FFFFFF",
                        font=("Microsoft YaHei", 12, "bold"), padding=(14, 10))
        style.configure("Section.TLabel", background="#FFFFFF", foreground="#1F3864",
                        font=("Microsoft YaHei", 10, "bold"))
        style.configure("Accent.TButton", font=("Microsoft YaHei", 10, "bold"), padding=(10, 8))
        style.configure("TCheckbutton", background="#FFFFFF", font=("Microsoft YaHei", 9))
        style.configure("TRadiobutton", background="#FFFFFF", font=("Microsoft YaHei", 9))

    def _build_ui(self) -> None:
        # 顶部标题栏
        header = ttk.Label(
            self,
            text="多光谱分时色差编码超景深显微镜（V3.1）  |  6/7 通道超景深图与 3D 模型合成工作台",
            style="Header.TLabel",
            anchor="w",
        )
        header.pack(fill="x", side="top")

        # 主体左右分栏
        main = ttk.Frame(self, padding=10)
        main.pack(fill="both", expand=True)

        # ---------------- 左侧控制区 ----------------
        left = ttk.Frame(main, width=320, style="Card.TFrame", padding=12)
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)

        ttk.Label(left, text="1. 输入源设置", style="Section.TLabel").pack(anchor="w", pady=(0, 6))
        ttk.Radiobutton(
            left, text="内置 V3.1 仿真演示（自动生成 6/7 通道）",
            variable=self.use_demo_var, value=True, command=self._on_mode_change
        ).pack(anchor="w", pady=2)
        ttk.Radiobutton(
            left, text="实拍 6/7 通道分色图片文件夹（CH1–CH7）",
            variable=self.use_demo_var, value=False, command=self._on_mode_change
        ).pack(anchor="w", pady=2)

        in_row = ttk.Frame(left, style="Card.TFrame")
        in_row.pack(fill="x", pady=(6, 4))
        self.entry_in = ttk.Entry(in_row, textvariable=self.input_dir_var)
        self.entry_in.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.btn_browse_in = ttk.Button(in_row, text="选择...", width=7, command=self._choose_input_dir)
        self.btn_browse_in.pack(side="right")

        ttk.Separator(left, orient="horizontal").pack(fill="x", pady=10)

        ttk.Label(left, text="2. 重建参数", style="Section.TLabel").pack(anchor="w", pady=(0, 6))
        ttk.Checkbutton(
            left, text="启用 3% 径向横向色差校正（推荐）", variable=self.fix_ca_var
        ).pack(anchor="w", pady=2)
        ttk.Checkbutton(
            left, text="使用 v3 优化算法（多频段 DoG + 金字塔融合，推荐）", variable=self.use_v2_var
        ).pack(anchor="w", pady=2)
        ttk.Checkbutton(
            left, text="6 通道优化模式（屏蔽 CH4 · 524 nm，默认）", variable=self.six_ch_var
        ).pack(anchor="w", pady=2)
        ttk.Checkbutton(
            left, text="实拍增强模式（自动配准/去过曝/匀光，FITS 自动启用）", variable=self.real_mode_var
        ).pack(anchor="w", pady=2)

        size_row = ttk.Frame(left, style="Card.TFrame")
        size_row.pack(fill="x", pady=(6, 2))
        ttk.Label(size_row, text="演示图像尺寸：", style="Card.TLabel").pack(side="left")
        self.combo_size = ttk.Combobox(
            size_row, textvariable=self.demo_size_var, values=[256, 384, 512, 768],
            width=8, state="readonly"
        )
        self.combo_size.pack(side="left", padx=4)
        ttk.Label(size_row, text="px", style="Card.TLabel").pack(side="left")

        ttk.Label(left, text="焦移标定 CSV（留空自动识别）：", style="Card.TLabel").pack(anchor="w", pady=(6, 2))
        csv_row = ttk.Frame(left, style="Card.TFrame")
        csv_row.pack(fill="x", pady=(0, 4))
        ttk.Entry(csv_row, textvariable=self.curve_csv_var).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(csv_row, text="选择...", width=7, command=self._choose_curve_csv).pack(side="right")

        ttk.Label(left, text="输出目录：", style="Card.TLabel").pack(anchor="w", pady=(6, 2))
        out_row = ttk.Frame(left, style="Card.TFrame")
        out_row.pack(fill="x", pady=(0, 4))
        ttk.Entry(out_row, textvariable=self.output_dir_var).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(out_row, text="更改...", width=7, command=self._choose_output_dir).pack(side="right")

        ttk.Separator(left, orient="horizontal").pack(fill="x", pady=10)

        # 操作按钮
        self.btn_run = ttk.Button(
            left, text="▶ 开始合成超景深图与 3D 模型", style="Accent.TButton",
            command=self._start_reconstruction
        )
        self.btn_run.pack(fill="x", pady=(2, 6))

        self.progress = ttk.Progressbar(left, mode="indeterminate")
        self.progress.pack(fill="x", pady=(0, 8))

        btn_row2 = ttk.Frame(left, style="Card.TFrame")
        btn_row2.pack(fill="x", pady=(0, 8))
        self.btn_open_out = ttk.Button(btn_row2, text="打开输出文件夹", command=self._open_output_dir)
        self.btn_open_out.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.btn_open_summary = ttk.Button(btn_row2, text="查看汇总大图", command=self._open_summary_png)
        self.btn_open_summary.pack(side="right", fill="x", expand=True, padx=(4, 0))

        ttk.Separator(left, orient="horizontal").pack(fill="x", pady=8)

        ttk.Label(left, text="3. 运行日志", style="Section.TLabel").pack(anchor="w", pady=(0, 4))
        self.log_box = tk.Text(
            left, height=14, wrap="word", font=("Consolas", 9),
            bg="#F8FAFC", fg="#1E293B", relief="solid", borderwidth=1
        )
        self.log_box.pack(fill="both", expand=True)

        # ---------------- 右侧多标签可视区 ----------------
        right = ttk.Frame(main, style="Card.TFrame", padding=6)
        right.pack(side="right", fill="both", expand=True)

        self.notebook = ttk.Notebook(right)
        self.notebook.pack(fill="both", expand=True)

        self.tabs: dict[str, tuple[ttk.Frame, Figure, FigureCanvasTkAgg]] = {}
        tab_specs = [
            ("summary", "汇总总览"),
            ("edof", "超景深图 (EDOF)"),
            ("depth", "连续深度图 (µm)"),
            ("mesh3d", "交互式 3D 模型（可拖拽旋转）"),
            ("frames", "分色原图 (6/7 通道)"),
        ]
        for key, label in tab_specs:
            frame = ttk.Frame(self.notebook, style="Card.TFrame")
            self.notebook.add(frame, text=label)
            fig = Figure(figsize=(8.0, 6.0), dpi=110)
            fig.patch.set_facecolor("#FFFFFF")
            canvas = FigureCanvasTkAgg(fig, master=frame)
            toolbar = NavigationToolbar2Tk(canvas, frame)
            toolbar.update()
            toolbar.pack(side="top", fill="x")
            canvas.get_tk_widget().pack(side="top", fill="both", expand=True)
            self.tabs[key] = (frame, fig, canvas)

        # 底部状态栏
        status_bar = ttk.Label(self, textvariable=self.status_var, relief="sunken", anchor="w", padding=(8, 4))
        status_bar.pack(fill="x", side="bottom")

        self._on_mode_change()
        self._draw_placeholder()

    def _draw_placeholder(self) -> None:
        _, fig, canvas = self.tabs["summary"]
        fig.clear()
        ax = fig.add_subplot(111)
        ax.axis("off")
        ax.text(
            0.5, 0.54,
            "点击左侧【▶ 开始合成超景深图与 3D 模型】\n\n"
            "• 默认可直接运行内置 V3.1 仿真演示（6 通道模式，屏蔽 CH4）\n"
            "• 如已有实拍分色图片，请切换为“实拍文件夹”并选中 6 张（CH1/2/3/5/6/7）或 7 张图目录",
            ha="center", va="center", fontsize=11.5, color="#475569", linespacing=1.7
        )
        canvas.draw_idle()

    def _on_mode_change(self) -> None:
        is_demo = self.use_demo_var.get()
        state_in = "disabled" if is_demo else "normal"
        self.entry_in.configure(state=state_in)
        self.btn_browse_in.configure(state=state_in)
        self.combo_size.configure(state="readonly" if is_demo else "disabled")

    def _choose_input_dir(self) -> None:
        d = filedialog.askdirectory(title="选择包含 6 张或 7 张分色图片的文件夹")
        if d:
            self.input_dir_var.set(d)
            self.use_demo_var.set(False)
            self._on_mode_change()
            self._log(f"已选输入目录: {d}")

    def _choose_curve_csv(self) -> None:
        p = filedialog.askopenfilename(
            title="选择焦移标定 CSV（留空自动识别）",
            filetypes=[("CSV 文件", "*.csv"), ("所有文件", "*.*")],
        )
        if p:
            self.curve_csv_var.set(p)
            self._log(f"已选焦移标定 CSV: {p}")

    def _choose_output_dir(self) -> None:
        d = filedialog.askdirectory(title="选择结果输出文件夹")
        if d:
            self.output_dir_var.set(d)

    def _log(self, msg: str) -> None:
        def append() -> None:
            self.log_box.insert("end", msg + "\n")
            self.log_box.see("end")
        self.after(0, append)

    def _set_status(self, msg: str) -> None:
        self.after(0, lambda: self.status_var.set(msg))

    def _start_reconstruction(self) -> None:
        if self.is_running:
            return
        use_demo = self.use_demo_var.get()
        input_dir = self.input_dir_var.get().strip()
        if not use_demo and not input_dir:
            messagebox.showwarning("提示", "请先选择包含 6 张或 7 张分色图片的文件夹，或切换到“内置仿真演示”。")
            return

        out_dir = Path(self.output_dir_var.get().strip() or (APP_DIR / "output"))
        self.is_running = True
        self.btn_run.configure(state="disabled")
        self.progress.start(12)
        self.log_box.delete("1.0", "end")
        self._set_status("正在计算中，请稍候...")

        worker = threading.Thread(
            target=self._run_worker,
            args=(use_demo, input_dir, out_dir, self.fix_ca_var.get(), self.demo_size_var.get()),
            daemon=True,
        )
        worker.start()

    def _run_worker(
        self, use_demo: bool, input_dir: str, out_dir: Path, fix_ca: bool, demo_size: int
    ) -> None:
        try:
            t0 = time.perf_counter()
            gt_tex, gt_depth = None, None
            preferred_chs = (1, 2, 3, 5, 6, 7) if self.six_ch_var.get() else (1, 2, 3, 4, 5, 6, 7)
            default_csv = BASE_DIR / "zemax_axial_curve.csv"
            custom_csv = self.curve_csv_var.get().strip()

            if use_demo:
                active_chs = preferred_chs
                curve_path = Path(custom_csv) if custom_csv else default_csv
                cfgs = V2Config(active_channels=active_chs)
                chans_v2 = v2_load_channels(curve_path, cfgs, "design")
                active_chans = chans_v2 if self.use_v2_var.get() else [
                    c for c in self.channels if (c.idx + 1) in active_chs
                ]
                self._log(f"[1/4] 生成 V3.1 仿真 {len(active_chans)} 通道图像栈 {active_chs} ({demo_size}×{demo_size})...")
                gt_tex, gt_depth = build_demo_sample(size=demo_size, seed=42)
                if self.use_v2_var.get():
                    raw_stack = v2_simulate(gt_tex, gt_depth, chans_v2, cfgs, seed=7)
                else:
                    raw_stack = simulate_7ch_frames(gt_tex, gt_depth, active_chans, self.cfg, seed=7)
                pixel_um = self.cfg.obj_pixel_um * (self.cfg.roi / float(demo_size))
            else:
                resolved_dir, active_chs = detect_input_dir_and_channels(Path(input_dir), preferred=preferred_chs)
                if resolved_dir != Path(input_dir):
                    self._log(f"      自动定位分色图子目录: {resolved_dir}")
                if active_chs != preferred_chs:
                    self._log(f"      自动适配目录通道: {active_chs}")
                curve_path = Path(custom_csv) if custom_csv else find_curve_csv(resolved_dir, default_csv)
                self._log(f"      焦移标定曲线: {curve_path.name}")

                cfgs = V2Config(active_channels=active_chs)
                chans_v2 = v2_load_channels(curve_path, cfgs, "design")
                active_chans = chans_v2 if self.use_v2_var.get() else [
                    c for c in self.channels if (c.idx + 1) in active_chs
                ]
                self._log(f"[1/4] 读取实拍 {len(active_chans)} 张分色图 {active_chs}: {resolved_dir}")
                raw_stack, names = v2_load_input_images(resolved_dir, cfgs.n_channels, active_channels=active_chs)
                self._log("      已匹配: " + ", ".join(names))
                fits_px = read_fits_pixel_um(resolved_dir, cfgs)
                is_fits = any(n.lower().endswith((".fit", ".fits")) for n in names)
                pixel_um = fits_px if fits_px else self.cfg.obj_pixel_um * (self.cfg.roi / float(raw_stack.shape[1]))
                if fits_px:
                    self._log(f"      FITS 物方像元: {fits_px:.4f} µm/px")

            self._log("[2/4] 物理预处理...")
            use_real = (not use_demo) and self.use_v2_var.get() and (self.real_mode_var.get() or (not use_demo and any(n.lower().endswith((".fit", ".fits")) for n in names)))
            if self.use_v2_var.get():
                if use_real:
                    self._log("[3/4] v3 实拍增强：去过曝 + 掩膜配准 + 平场匀光 + DoG 测深 + 金字塔 EDOF...")
                else:
                    self._log("[3/4] v3：多频段衍射匹配 DoG + 调和膜补全 + 金字塔 EDOF 融合...")
                res = v2_reconstruct(raw_stack, chans_v2, cfgs, pixel_um=pixel_um, correct_lateral_ca=fix_ca, real_mode=use_real)
                edof, depth_um, conf = res["edof"], res["depth"], res["conf"]
                self._log(f"      v3 有效深度覆盖率 {100 * float(res['valid'].mean()):.1f}%"
                          f"（低置信像素已用调和膜补全，仅用于显示）")
                if use_real and "reg_report" in res:
                    raw_for_check = raw_stack
                    raw_stack = res["measured"]
            else:
                aligned = preprocess_stack(raw_stack, active_chans, correct_lateral_ca=fix_ca)
                self._log("[3/4] 正则化反卷积 + DFD 连续测深 + 超景深融合...")
                edof, depth_um, conf = reconstruct_edof_and_depth(aligned, active_chans, self.cfg)

            self._log(f"[4/4] 保存 PNG / TIFF / PLY 3D 模型 / CSV 到:\n      {out_dir}")
            save_outputs(out_dir, raw_stack, edof, depth_um, conf, active_chans, pixel_um, gt_tex, gt_depth)
            if self.use_v2_var.get():
                from PIL import Image as _PILImage
                _PILImage.fromarray((res["color"] * 255).astype(np.uint8)).save(out_dir / "color_rgb.png")
                v2_save_png_u16(out_dir / "confidence.png", conf)
                if use_real and "reg_report" in res:
                    v2_save_align_check(out_dir / "align_check.png", raw_for_check, res["measured"], res["reg_report"])

            elapsed = time.perf_counter() - t0
            self.last_out_dir = out_dir
            self._log(f"\n✔ 全部完成！耗时 {elapsed:.2f} s")
            self._log(f"  深度范围: {depth_um.min():.1f} ~ {depth_um.max():.1f} µm")
            self._log(f"  已生成: edof.png / depth_colormap.png / model_3d.ply / summary_result.png")

            self.after(0, lambda: self._render_all_tabs(raw_stack, edof, depth_um, pixel_um, elapsed, active_chans))
        except Exception as exc:
            self._log(f"\n✘ 运行出错: {exc}")
            self.after(0, lambda e=exc: messagebox.showerror("运行出错", str(e)))
            self._set_status("运行出错，请查看左侧日志。")
        finally:
            self.after(0, self._finish_ui)

    def _finish_ui(self) -> None:
        self.is_running = False
        self.progress.stop()
        self.btn_run.configure(state="normal")

    def _render_all_tabs(
        self,
        raw_stack: np.ndarray,
        edof: np.ndarray,
        depth_um: np.ndarray,
        pixel_um: float,
        elapsed: float,
        active_chans=None,
    ) -> None:
        chans = active_chans or self.channels
        n_ch = len(chans)
        h, w = edof.shape
        dmin = float(np.percentile(depth_um, 1))
        dmax = float(np.percentile(depth_um, 99))

        # 准备 3D 网格采样数据（用于交互式旋转流畅度）
        s3 = max(1, h // 110)
        d3 = depth_um[::s3, ::s3]
        e3 = edof[::s3, ::s3]
        yy3, xx3 = np.mgrid[0:d3.shape[0], 0:d3.shape[1]]
        X3 = xx3 * (pixel_um * s3)
        Y3 = yy3 * (pixel_um * s3)
        c_height = cm.turbo(np.clip((d3 - dmin) / max(dmax - dmin, 1e-6), 0, 1))
        shade = 0.45 + 0.55 * np.clip(e3, 0, 1)[..., None]
        facecolors = np.clip(c_height[..., :3] * shade, 0, 1)

        # Tab 1: 汇总总览
        _, fig, canvas = self.tabs["summary"]
        fig.clear()
        gs = fig.add_gridspec(2, n_ch, height_ratios=[1.0, 2.3], hspace=0.28, wspace=0.14)
        for i, c in enumerate(chans):
            ax = fig.add_subplot(gs[0, i])
            ax.imshow(raw_stack[i], cmap="gray", vmin=0, vmax=1)
            ax.set_title(f"{c.name}\n{c.lam_center:.0f}nm", fontsize=7.5)
            ax.axis("off")
        c1_end = max(2, n_ch // 3)
        c2_end = max(c1_end + 2, (2 * n_ch) // 3)
        ax1 = fig.add_subplot(gs[1, 0:c1_end])
        ax1.imshow(edof, cmap="gray", vmin=0, vmax=1)
        ax1.set_title("合成超景深图 (EDOF)", fontsize=9.5, fontweight="bold")
        ax1.axis("off")

        ax2 = fig.add_subplot(gs[1, c1_end:c2_end])
        im2 = ax2.imshow(depth_um, cmap="turbo", vmin=dmin, vmax=dmax)
        ax2.set_title("连续深度图 (µm)", fontsize=9.5, fontweight="bold")
        ax2.axis("off")
        fig.colorbar(im2, ax=ax2, fraction=0.046, pad=0.04)

        ax3 = fig.add_subplot(gs[1, c2_end:n_ch], projection="3d")
        ax3.plot_surface(X3, Y3, d3, facecolors=facecolors, rstride=1, cstride=1,
                         linewidth=0, antialiased=False, shade=False)
        ax3.set_title("3D 表面形貌预览", fontsize=9.5, fontweight="bold")
        ax3.set_xlabel("X (µm)", fontsize=7.5)
        ax3.set_ylabel("Y (µm)", fontsize=7.5)
        ax3.set_zlabel("Z (µm)", fontsize=7.5)
        ax3.view_init(elev=32, azim=-52)
        canvas.draw_idle()

        # Tab 2: 超景深图
        _, fig, canvas = self.tabs["edof"]
        fig.clear()
        ax = fig.add_subplot(111)
        ax.imshow(edof, cmap="gray", vmin=0, vmax=1, extent=[0, w * pixel_um, h * pixel_um, 0])
        ax.set_title("全清晰超景深图像（EDOF）", fontsize=11, fontweight="bold")
        ax.set_xlabel("X (µm)")
        ax.set_ylabel("Y (µm)")
        fig.tight_layout()
        canvas.draw_idle()

        # Tab 3: 连续深度图
        _, fig, canvas = self.tabs["depth"]
        fig.clear()
        ax = fig.add_subplot(111)
        im = ax.imshow(depth_um, cmap="turbo", vmin=dmin, vmax=dmax,
                       extent=[0, w * pixel_um, h * pixel_um, 0])
        ax.set_title("连续深度图（单位：µm）", fontsize=11, fontweight="bold")
        ax.set_xlabel("X (µm)")
        ax.set_ylabel("Y (µm)")
        cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        cb.set_label("高度 Z (µm)")
        fig.tight_layout()
        canvas.draw_idle()

        # Tab 4: 交互式 3D 模型（可鼠标拖拽旋转、滚轮缩放）
        _, fig, canvas = self.tabs["mesh3d"]
        fig.clear()
        ax = fig.add_subplot(111, projection="3d")
        ax.plot_surface(X3, Y3, d3, facecolors=facecolors, rstride=1, cstride=1,
                        linewidth=0, antialiased=False, shade=False)
        ax.set_title("交互式 3D 模型（左键拖拽旋转 · 右键缩放）", fontsize=11, fontweight="bold")
        ax.set_xlabel("X (µm)")
        ax.set_ylabel("Y (µm)")
        ax.set_zlabel("深度 Z (µm)")
        ax.view_init(elev=32, azim=-52)
        mappable = cm.ScalarMappable(cmap=cm.turbo)
        mappable.set_array([dmin, dmax])
        fig.colorbar(mappable, ax=ax, shrink=0.65, pad=0.08, label="高度 Z (µm)")
        fig.tight_layout()
        canvas.draw_idle()

        # Tab 5: N 通道原图
        frame_tab, fig, canvas = self.tabs["frames"]
        self.notebook.tab(frame_tab, text=f"{n_ch} 通道原图")
        fig.clear()
        cols = 3 if n_ch <= 6 else 4
        for i, c in enumerate(chans):
            ax = fig.add_subplot(2, cols, i + 1)
            ax.imshow(raw_stack[i], cmap="gray", vmin=0, vmax=1)
            ax.set_title(f"{c.name} ({c.lam_center:.0f} nm | {c.z_center:+.0f} µm)", fontsize=8.5)
            ax.axis("off")
        fig.tight_layout()
        canvas.draw_idle()

        self._set_status(f"合成完成（耗时 {elapsed:.2f} s）| 结果已保存至 {self.last_out_dir}")

    def _open_output_dir(self) -> None:
        target = self.last_out_dir or Path(self.output_dir_var.get().strip() or (APP_DIR / "output"))
        target.mkdir(parents=True, exist_ok=True)
        os.startfile(str(target))

    def _open_summary_png(self) -> None:
        target = (self.last_out_dir or Path(self.output_dir_var.get().strip() or (APP_DIR / "output"))) / "summary_result.png"
        if target.exists():
            os.startfile(str(target))
        else:
            messagebox.showinfo("提示", "尚未生成汇总大图，请先点击“开始合成”。")


def main() -> None:
    app = EDOF3DApp()
    if len(sys.argv) > 1:
        arg_path = Path(sys.argv[1].strip('"'))
        if arg_path.exists() and arg_path.is_dir():
            app.input_dir_var.set(str(arg_path))
            app.use_demo_var.set(False)
            app._on_mode_change()
            app._log(f"已从启动参数加载目录: {arg_path}")
    app.mainloop()


if __name__ == "__main__":
    main()
