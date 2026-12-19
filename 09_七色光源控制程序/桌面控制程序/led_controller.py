# -*- coding: utf-8 -*-
"""
七色 LED 光源控制台（桌面控制程序）
====================================
配套固件：STM32F103C8T6 + MCP4725 恒流 + 74HC4051 分时选通
通信协议：USART1 115200 8N1 文本命令行（见固件 protocol.c / 项目 README）

功能：
  * 自动识别 CH340 USB 串口并连接
  * 7 个通道独立恒流设定（0–1000 mA，V_DAC 硬限幅 ≤0.5V -> 1A）
  * 单路常亮 / 单路闪烁（频率 + 占空比）/ 七色分时（帧频可调，210 Hz 等）
  * 相机触发输出（每时隙 / 每帧，脉宽可调）与外部触发输入模式
  * 指令日志、状态刷新、配置自动保存

运行：python led_controller.py
（pyserial 已随程序目录提供，无需 pip 安装）
"""
from __future__ import annotations

import json
import queue
import sys
import threading
import time
import traceback
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import tkinter as tk
from tkinter import messagebox, ttk

try:
    import serial
    from serial.tools import list_ports
    SERIAL_OK = True
    SERIAL_ERR = ""
except Exception as exc:  # pragma: no cover
    serial = None
    list_ports = None
    SERIAL_OK = False
    SERIAL_ERR = str(exc)

APP_TITLE = "七色LED光源控制台 · TANLY"
FW_VERSION = "LEDCTL 1.0"
BAUDRATE = 115200
SEQ_SLOT_MIN_US = 250.0    # 与固件 SEQ_SLOT_MIN_US 一致
MAX_MA = 1000
AVG_MA_MAX = 300           # 与固件 LED_AVG_MA_MAX 一致：常亮等效平均电流上限

# (通道号, 名称, 波长/颜色, 显示名, 颜色)
CHANNELS = [
    (1, "CH1", "455 nm", "宝蓝", "#1d4ed8"),
    (2, "CH2", "475 nm", "蓝",   "#2563eb"),
    (3, "CH3", "500 nm", "青",   "#0891b2"),
    (4, "CH4", "525 nm", "绿",   "#16a34a"),
    (5, "CH5", "Lime",   "黄绿", "#84cc16"),
    (6, "CH6", "PC-Amber", "琥珀", "#f59e0b"),
    (7, "CH7", "630+660 nm", "红", "#dc2626"),
]

DEFAULT_SETTINGS = {
    "port": "",
    "ma": [700, 700, 700, 700, 700, 700, 700],
    "mask": [True, True, True, True, True, True, True],
    "seq_hz": 210.0,
    "blink_ch": 1,
    "blink_hz": 1.0,
    "blink_duty": 50,
    "trig_mode": 0,
    "trig_width_us": 100,
    "ext_trig": False,
}


def load_settings() -> dict:
    cfg = json.loads(json.dumps(DEFAULT_SETTINGS))  # deep copy
    path = APP_DIR / "led_settings.json"
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                for k in cfg:
                    if k in data:
                        cfg[k] = data[k]
                if isinstance(cfg.get("ma"), list) and len(cfg["ma"]) == 7:
                    cfg["ma"] = [max(0, min(MAX_MA, int(v))) for v in cfg["ma"]]
                else:
                    cfg["ma"] = list(DEFAULT_SETTINGS["ma"])
                if isinstance(cfg.get("mask"), list) and len(cfg["mask"]) == 7:
                    cfg["mask"] = [bool(v) for v in cfg["mask"]]
                else:
                    cfg["mask"] = list(DEFAULT_SETTINGS["mask"])
    except Exception:
        pass
    return cfg


def save_settings(cfg: dict) -> None:
    path = APP_DIR / "led_settings.json"
    try:
        path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


class SerialLink:
    """串口读写 + 读线程"""

    def __init__(self, rx_queue: "queue.Queue[str]") -> None:
        self.port = None
        self.rxq = rx_queue
        self._stop = threading.Event()
        self._thread = None
        self._lock = threading.Lock()

    @property
    def connected(self) -> bool:
        return self.port is not None and getattr(self.port, "is_open", False)

    def open(self, device: str, baudrate: int = BAUDRATE) -> None:
        if not SERIAL_OK:
            raise RuntimeError("pyserial 不可用: " + SERIAL_ERR)
        self.close()
        self.port = serial.Serial(device, baudrate=baudrate, timeout=0.05,
                                  write_timeout=0.5, exclusive=True)
        self._stop.clear()
        self._thread = threading.Thread(target=self._reader, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._stop.set()
        try:
            if self.port is not None:
                self.port.close()
        except Exception:
            pass
        self.port = None
        self._thread = None

    def write_line(self, line: str) -> None:
        if not self.connected:
            raise RuntimeError("串口未连接")
        payload = (line.rstrip("\r\n") + "\n").encode("ascii", errors="replace")
        with self._lock:
            self.port.write(payload)
            self.port.flush()

    def _reader(self) -> None:
        while not self._stop.is_set():
            port = self.port
            if port is None or not getattr(port, "is_open", False):
                break
            try:
                raw = port.readline()
            except Exception as exc:
                if not self._stop.is_set():
                    self.rxq.put(f"[串口错误] {exc}")
                break
            if raw:
                try:
                    text = raw.decode("utf-8", errors="replace").strip()
                except Exception:
                    text = str(raw)
                if text:
                    self.rxq.put(text)


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1040x800")
        self.minsize(980, 720)

        self.cfg = load_settings()
        self.rxq: "queue.Queue[str]" = queue.Queue()
        self.link = SerialLink(self.rxq)
        self._connected = False
        self._last_rx = ""

        # 变量
        self.var_port = tk.StringVar(value=self.cfg.get("port", ""))
        self.var_conn = tk.StringVar(value="未连接")
        self.var_status = tk.StringVar(value="状态：未连接")
        self.var_mode = tk.StringVar(value="OFF")
        self.var_ma = [tk.IntVar(value=int(v)) for v in self.cfg["ma"]]
        self.var_mask = [tk.BooleanVar(value=bool(v)) for v in self.cfg["mask"]]
        self.var_seq_hz = tk.DoubleVar(value=float(self.cfg["seq_hz"]))
        self.var_slotTip = tk.StringVar(value="")
        self.var_blink_ch = tk.IntVar(value=int(self.cfg["blink_ch"]))
        self.var_blink_hz = tk.DoubleVar(value=float(self.cfg["blink_hz"]))
        self.var_blink_duty = tk.IntVar(value=int(self.cfg["blink_duty"]))
        self.var_trig_mode = tk.IntVar(value=int(self.cfg["trig_mode"]))
        self.var_trig_width = tk.IntVar(value=int(self.cfg["trig_width_us"]))
        self.var_ext_trig = tk.BooleanVar(value=bool(self.cfg["ext_trig"]))
        self.var_manual = tk.StringVar(value="")

        self._build_style()
        self._build_ui()
        self._refresh_ports()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(60, self._poll_rx)
        self._update_slot_tip()

    # ---------------- 样式 ----------------
    def _build_style(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("Title.TLabel", font=("Microsoft YaHei UI", 15, "bold"))
        style.configure("Sub.TLabel", font=("Microsoft YaHei UI", 9), foreground="#555555")
        style.configure("ChName.TLabel", font=("Microsoft YaHei UI", 10, "bold"))
        style.configure("Big.TButton", font=("Microsoft YaHei UI", 10, "bold"))
        style.configure("Act.TButton", font=("Microsoft YaHei UI", 10, "bold"))
        style.configure("Off.TButton", font=("Microsoft YaHei UI", 11, "bold"), foreground="#b91c1c")

    # ---------------- 界面 ----------------
    def _build_ui(self) -> None:
        pad = {"padx": 8, "pady": 5}

        # 顶部连接栏
        top = ttk.Frame(self)
        top.pack(fill="x", padx=10, pady=(8, 2))
        ttk.Label(top, text="七色LED光源控制台", style="Title.TLabel").pack(side="left")
        ttk.Label(top, text=f"  STM32F103C8T6 · MCP4725 · 74HC4051 · 固件 {FW_VERSION}",
                  style="Sub.TLabel").pack(side="left", padx=(8, 0))

        conn = ttk.LabelFrame(self, text="串口连接（CH340 USB，115200 8N1）")
        conn.pack(fill="x", padx=10, pady=4)
        ttk.Label(conn, text="端口:").pack(side="left", padx=(8, 2))
        self.cmb_port = ttk.Combobox(conn, textvariable=self.var_port, width=24, state="readonly")
        self.cmb_port.pack(side="left", padx=2)
        self.btn_refresh = ttk.Button(conn, text="刷新", command=self._refresh_ports)
        self.btn_refresh.pack(side="left", padx=2)
        self.btn_conn = ttk.Button(conn, text="连接", width=10, style="Act.TButton",
                                   command=self._toggle_connect)
        self.btn_conn.pack(side="left", padx=(10, 2))
        self.lbl_conn = ttk.Label(conn, textvariable=self.var_conn, foreground="#b91c1c")
        self.lbl_conn.pack(side="left", padx=8)

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=10, pady=2)

        # ===== 左列：通道电流表 =====
        left = ttk.LabelFrame(body, text="通道恒流设定（I = V_DAC / 0.5Ω；纯限 1000 mA，常亮软限 300 mA，分时按占空比放宽）")
        left.pack(side="left", fill="both", expand=True, padx=(0, 6))

        hdr = ttk.Frame(left)
        hdr.pack(fill="x", padx=4, pady=(4, 2))
        ttk.Label(hdr, text="通道", width=18).pack(side="left")
        ttk.Label(hdr, text="电流（mA）", width=29).pack(side="left")
        ttk.Label(hdr, text="分时使能", width=12).pack(side="left")
        ttk.Label(hdr, text="单路点亮", width=10).pack(side="left")

        self.ma_sliders = []
        self.ma_entries = []
        for i, (ch, name, wl, cn, color) in enumerate(CHANNELS):
            row = ttk.Frame(left)
            row.pack(fill="x", padx=4, pady=3)

            sw = tk.Canvas(row, width=22, height=20, highlightthickness=1,
                           highlightbackground="#999999", bg=color)
            sw.pack(side="left", padx=(0, 6))

            ttk.Label(row, text=f"{name} {wl} {cn}", style="ChName.TLabel", width=18).pack(side="left")

            slider = ttk.Scale(row, from_=0, to=MAX_MA, orient="horizontal", length=200,
                               variable=self.var_ma[i],
                               command=lambda v, idx=i: self._on_slider(idx, v))
            slider.pack(side="left", padx=(2, 4))

            ent = tk.Spinbox(row, from_=0, to=MAX_MA, increment=50, width=6,
                             textvariable=self.var_ma[i], justify="right",
                             command=lambda idx=i: self._on_entry(idx))
            ent.pack(side="left")
            ent.bind("<Return>", lambda e, idx=i: self._on_entry(idx))
            ent.bind("<FocusOut>", lambda e, idx=i: self._on_entry(idx))
            self.ma_sliders.append(slider)
            self.ma_entries.append(ent)

            cb = ttk.Checkbutton(row, variable=self.var_mask[i],
                                 command=self._update_slot_tip)
            cb.pack(side="left", padx=(16, 0))
            btn = ttk.Button(row, text="点亮", width=7,
                             command=lambda idx=i: self._on_single(idx))
            btn.pack(side="left", padx=(11, 0))

        ttk.Separator(left).pack(fill="x", padx=6, pady=6)
        alloff = ttk.Button(left, text="■ 全部关闭（OFF）", style="Off.TButton",
                            command=self._cmd_off)
        alloff.pack(fill="x", padx=6, pady=(0, 6))

        # ===== 右列：模式面板 =====
        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=False)

        # ---- 单路闪烁 ----
        f_blink = ttk.LabelFrame(right, text="单路闪烁（亮 / 灭，低频率）")
        f_blink.pack(fill="x", padx=2, pady=4)
        g = ttk.Frame(f_blink)
        g.pack(fill="x", padx=6, pady=4)
        ttk.Label(g, text="通道:").grid(row=0, column=0, sticky="w")
        ttk.Combobox(g, textvariable=self.var_blink_ch, width=8, state="readonly",
                     values=list(range(1, 8))).grid(row=0, column=1, padx=(2, 10))
        ttk.Label(g, text="频率(Hz):").grid(row=0, column=2, sticky="w")
        tk.Spinbox(g, from_=0.1, to=50.0, increment=0.1, width=7,
                   textvariable=self.var_blink_hz, justify="right").grid(row=0, column=3, padx=(2, 10))
        ttk.Label(g, text="占空比(%):").grid(row=0, column=4, sticky="w")
        tk.Spinbox(g, from_=1, to=99, increment=5, width=5,
                   textvariable=self.var_blink_duty, justify="right").grid(row=0, column=5, padx=(2, 4))
        ttk.Button(f_blink, text="▶ 开始闪烁", style="Act.TButton",
                   command=self._cmd_blink).pack(fill="x", padx=6, pady=(0, 6))

        # ---- 七色分时 ----
        f_seq = ttk.LabelFrame(right, text="七色分时（TIME DIVISION，逐通道点亮）")
        f_seq.pack(fill="x", padx=2, pady=4)
        g2 = ttk.Frame(f_seq)
        g2.pack(fill="x", padx=6, pady=4)
        ttk.Label(g2, text="帧频率(Hz):").grid(row=0, column=0, sticky="w")
        sb_hz = tk.Spinbox(g2, from_=1.0, to=1000.0, increment=10.0, width=8,
                           textvariable=self.var_seq_hz, justify="right",
                           command=self._update_slot_tip)
        sb_hz.grid(row=0, column=1, padx=(2, 10))
        sb_hz.bind("<Return>", lambda e: self._update_slot_tip())
        sb_hz.bind("<FocusOut>", lambda e: self._update_slot_tip())
        ttk.Label(g2, text="序号对应通道 1..7 的 mA", style="Sub.TLabel").grid(row=0, column=2, sticky="w")
        ttk.Label(f_seq, textvariable=self.var_slotTip, style="Sub.TLabel").pack(anchor="w", padx=8)
        ttk.Button(f_seq, text="▶ 启动六色分时", style="Act.TButton",
                   command=self._cmd_seq).pack(fill="x", padx=6, pady=(2, 6))
        ttk.Button(f_seq, text="应用当前帧频率", command=self._cmd_freq).pack(fill="x", padx=6, pady=(0, 6))

        # ---- 触发 ----
        f_trig = ttk.LabelFrame(right, text="相机触发（J_TRIG：PA0 输出 / PA1 输入）")
        f_trig.pack(fill="x", padx=2, pady=4)
        g3 = ttk.Frame(f_trig)
        g3.pack(fill="x", padx=6, pady=4)
        ttk.Label(g3, text="触发输出:").grid(row=0, column=0, sticky="w")
        ttk.Combobox(g3, textvariable=self.var_trig_mode, width=9, state="readonly",
                     values=[0, 1, 2]).grid(row=0, column=1, padx=(2, 10))
        ttk.Label(g3, text="0关 1每时隙 2每帧", style="Sub.TLabel").grid(row=0, column=2, sticky="w")
        ttk.Label(g3, text="脉宽(us):").grid(row=1, column=0, sticky="w", pady=(4, 0))
        tk.Spinbox(g3, from_=1, to=100000, increment=10, width=8,
                   textvariable=self.var_trig_width, justify="right").grid(row=1, column=1, padx=(2, 10), pady=(4, 0))
        ttk.Checkbutton(g3, text="外部触发 TRIG_IN 推进时隙", variable=self.var_ext_trig).grid(
            row=1, column=2, columnspan=2, sticky="w", pady=(4, 0))
        ttk.Button(f_trig, text="应用触发设置", command=self._cmd_trig).pack(fill="x", padx=6, pady=(0, 6))

        # ---- 手动指令 ----
        f_man = ttk.LabelFrame(right, text="手动指令（调试）")
        f_man.pack(fill="x", padx=2, pady=4)
        gm = ttk.Frame(f_man)
        gm.pack(fill="x", padx=6, pady=4)
        ttk.Entry(gm, textvariable=self.var_manual, width=28).pack(side="left", fill="x", expand=True)
        ttk.Button(gm, text="发送", command=self._cmd_manual).pack(side="left", padx=(4, 0))
        ttk.Button(f_man, text="刷新状态", command=self._cmd_status).pack(fill="x", padx=6, pady=(0, 6))

        # ===== 底部日志/状态 =====
        bottom = ttk.Frame(self)
        bottom.pack(fill="both", expand=True, padx=10, pady=(2, 8))
        statusbar = ttk.Frame(bottom)
        statusbar.pack(fill="x")
        ttk.Label(statusbar, textvariable=self.var_status, style="Sub.TLabel").pack(side="left")
        log_frame = ttk.LabelFrame(bottom, text="通信日志")
        log_frame.pack(fill="both", expand=True, pady=(2, 0))
        self.txt_log = tk.Text(log_frame, height=10, font=("Consolas", 9), wrap="word",
                               state="disabled", background="#fafafa")
        self.txt_log.pack(fill="both", expand=True, padx=4, pady=4)
        scr = ttk.Scrollbar(log_frame, orient="vertical", command=self.txt_log.yview)
        scr.place(in_=self.txt_log, relx=1.0, rely=0.0, relheight=1.0, anchor="ne")
        self.txt_log.configure(yscrollcommand=scr.set)

        self._log("系统就绪。选择 CH340 串口并点击【连接】；固件需为 LEDCTL 1.0。")

    # ---------------- 日志 ----------------
    def _log(self, msg: str, tag: str = "") -> None:
        ts = time.strftime("%H:%M:%S")
        line = f"[{ts}] {msg}\n"
        self.txt_log.configure(state="normal")
        self.txt_log.insert("end", line)
        self.txt_log.see("end")
        self.txt_log.configure(state="disabled")

    # ---------------- 串口 ----------------
    def _refresh_ports(self) -> None:
        if not SERIAL_OK:
            self.cmb_port["values"] = []
            self._log(f"pyserial 不可用: {SERIAL_ERR}")
            return
        ports = []
        try:
            for p in list_ports.comports():
                desc = p.description or ""
                dev = p.device
                hint = ""
                if "CH340" in desc.upper() or "USB-SERIAL" in desc.upper() or "USB 串行" in desc:
                    hint = "  ← CH340"
                ports.append(f"{dev}")
                self._log(f"发现端口: {dev}  {desc}{hint}")
        except Exception as exc:
            self._log(f"枚举串口失败: {exc}")
        self.cmb_port["values"] = ports
        if ports:
            if self.var_port.get() not in ports:
                self.var_port.set(self.cfg.get("port", "") if self.cfg.get("port", "") in ports else ports[0])
        else:
            self.var_port.set("")
            self._log("未发现串口：请确认 USB 线、CH340 驱动（设备管理器 → 端口 COMx）。")

    def _toggle_connect(self) -> None:
        if self._connected:
            try:
                self.link.write_line("OFF")
            except Exception:
                pass
            self.link.close()
            self._connected = False
            self.btn_conn.configure(text="连接")
            self.var_conn.set("未连接")
            self.lbl_conn.configure(foreground="#b91c1c")
            self._log("已断开串口（已发送 OFF）")
            return
        dev = self.var_port.get()
        if not dev:
            messagebox.showwarning("未选择端口", "请先刷新并选择串口（USB 插入后通常为 COM3/COM4…）。")
            return
        try:
            self.link.open(dev)
        except Exception as exc:
            messagebox.showerror("串口打开失败", f"{dev}\n{exc}\n\n请检查：端口是否被其它程序占用、CH340 驱动是否安装。")
            self._log(f"打开串口失败: {exc}")
            return
        self._connected = True
        self.cfg["port"] = dev
        save_settings(self.cfg)
        self.btn_conn.configure(text="断开")
        self.var_conn.set(f"已连接 {dev}")
        self.lbl_conn.configure(foreground="#15803d")
        self._log(f"串口已打开 {dev} @ {BAUDRATE}")
        self._send("PING")
        self.after(400, self._apply_all_settings)

    def _apply_all_settings(self) -> None:
        """连接后同步 GUI 当前配置到固件（触发设置 + 状态刷新）。"""
        if not self._connected:
            return
        self._send_trig_only()

    # ---------------- 发送 ----------------
    def _send(self, cmd: str) -> None:
        if not self._connected:
            self._log(f"未连接，忽略指令: {cmd}")
            return
        try:
            self.link.write_line(cmd)
            self._log(f"TX  {cmd}")
        except Exception as exc:
            self._log(f"发送失败: {exc}")

    def _on_slider(self, idx: int, value: str) -> None:
        try:
            v = int(round(float(value)))
        except Exception:
            return
        self.var_ma[idx].set(v)
        self._on_entry(idx, send=False)

    def _on_entry(self, idx: int, send: bool = True) -> None:
        try:
            v = int(self.var_ma[idx].get())
        except Exception:
            v = 0
        v = max(0, min(MAX_MA, v))
        self.var_ma[idx].set(v)
        self.cfg["ma"][idx] = v
        if send and self._connected:
            self._send(f"CUR {idx + 1} {v}")
            self.after(120, self._cmd_status)
        save_settings(self.cfg)

    def _cmd_off(self) -> None:
        self.var_mode.set("OFF")
        self._send("OFF")
        save_settings(self.cfg)

    def _on_single(self, idx: int) -> None:
        self._on_entry(idx, send=False)
        ma = self.var_ma[idx].get()
        self._send(f"ON {idx + 1} {ma}")
        self.var_mode.set("ON")
        save_settings(self.cfg)
        self.after(120, self._cmd_status)

    def _cmd_blink(self) -> None:
        idx = int(self.var_blink_ch.get()) - 1
        if not (0 <= idx < 7):
            return
        self._on_entry(idx, send=False)
        ma = self.var_ma[idx].get()
        try:
            hz = max(0.1, min(50.0, float(self.var_blink_hz.get())))
            duty = max(1, min(99, int(self.var_blink_duty.get())))
        except Exception:
            messagebox.showwarning("参数错误", "闪烁频率/占空比格式不正确")
            return
        self.var_blink_hz.set(hz)
        self.var_blink_duty.set(duty)
        self.cfg["blink_ch"] = idx + 1
        self.cfg["blink_hz"] = hz
        self.cfg["blink_duty"] = duty
        save_settings(self.cfg)
        hz10 = int(round(hz * 10))
        self._send(f"BLINK {idx + 1} {ma} {hz10} {duty}")
        self.var_mode.set("BLINK")
        self.after(120, self._cmd_status)

    def _seq_params(self):
        mask = 0
        for i, b in enumerate(self.var_mask):
            if b.get():
                mask |= (1 << i)
        ma = [int(self.var_ma[i].get()) for i in range(7)]
        try:
            hz = float(self.var_seq_hz.get())
        except Exception:
            hz = 210.0
        return mask, ma, hz

    def _update_slot_tip(self) -> None:
        mask, _ma, hz = self._seq_params()
        slots = bin(mask).count("1")
        if slots == 0:
            self.var_slotTip.set("请至少勾选一个分时使能通道")
            return
        hz = max(0.1, hz)
        slot_us = 1_000_000.0 / (hz * slots)
        max_hz = 1_000_000.0 / (SEQ_SLOT_MIN_US * slots)
        tip = (f"使能 {slots} 路 → 每时隙 {slot_us:.0f} µs；"
               f"该路数最大帧频 {max_hz:.1f} Hz（固件要求时隙≥{SEQ_SLOT_MIN_US:.0f}µs）")
        if slot_us < SEQ_SLOT_MIN_US:
            tip += "  ⚠ 当前帧频率过高，启动时将被限制"
        self.var_slotTip.set(tip)

    def _cmd_seq(self) -> None:
        mask, ma, hz = self._seq_params()
        if mask == 0:
            messagebox.showwarning("通道未选择", "请在通道列表右侧勾选要参与分时的通道（至少 1 个）。")
            return
        slots = bin(mask).count("1")
        max_hz = 1_000_000.0 / (SEQ_SLOT_MIN_US * slots)
        if hz > max_hz:
            hz = max_hz
            self.var_seq_hz.set(round(hz, 2))
            self._log(f"帧频率超过固件上限，已限制为 {hz:.2f} Hz")
        if hz < 1.0:
            hz = 1.0
            self.var_seq_hz.set(1.0)
        hz10 = int(round(hz * 10))
        self.cfg["seq_hz"] = hz
        self.cfg["mask"] = [bool(b.get()) for b in self.var_mask]
        self.cfg["ma"] = ma
        save_settings(self.cfg)
        args = " ".join(str(v) for v in ma)
        self._send(f"SEQ {hz10} 0x{mask:02X} {args}")
        self.var_mode.set("SEQ")
        self._update_slot_tip()
        self.after(120, self._cmd_status)

    def _cmd_freq(self) -> None:
        mask, _ma, hz = self._seq_params()
        slots = bin(mask).count("1")
        if slots == 0:
            messagebox.showwarning("通道未选择", "请至少勾选一个分时使能通道。")
            return
        max_hz = 1_000_000.0 / (SEQ_SLOT_MIN_US * slots)
        hz = max(0.1, min(float(hz), max_hz))
        self.var_seq_hz.set(round(hz, 2))
        self.cfg["seq_hz"] = hz
        save_settings(self.cfg)
        self._send(f"FREQ {int(round(hz * 10))}")
        self._update_slot_tip()

    def _send_trig_only(self) -> None:
        mode = int(self.var_trig_mode.get())
        width = max(1, min(100000, int(self.var_trig_width.get())))
        ext = 1 if self.var_ext_trig.get() else 0
        self.cfg["trig_mode"] = mode
        self.cfg["trig_width_us"] = width
        self.cfg["ext_trig"] = bool(ext)
        save_settings(self.cfg)
        self._send(f"TRIG {mode} {width}")
        self._send(f"TRIGIN {ext}")

    def _cmd_trig(self) -> None:
        self._send_trig_only()

    def _cmd_status(self) -> None:
        self._send("STATUS")

    def _cmd_manual(self) -> None:
        cmd = self.var_manual.get().strip()
        if cmd:
            self._send(cmd)

    # ---------------- 接收处理 ----------------
    def _poll_rx(self) -> None:
        try:
            while True:
                line = self.rxq.get_nowait()
                self._handle_rx(line)
        except queue.Empty:
            pass
        self.after(60, self._poll_rx)

    def _handle_rx(self, line: str) -> None:
        self._last_rx = line
        self._log(f"RX  {line}")
        if line.startswith("ERR"):
            self.var_status.set(f"状态：设备返回错误 {line}")
            return
        if line.startswith("OK STATUS "):
            parts = line[len("OK STATUS "):].split()
            info = {}
            for p in parts:
                if "=" in p:
                    k, v = p.split("=", 1)
                    info[k] = v
            mode = info.get("mode", "?")
            hz10 = int(info.get("hz10", "0") or 0)
            slot_us = info.get("slot_us", "0")
            self.var_status.set(f"状态：{mode}  hz={hz10 / 10.0:.1f}Hz  slot={slot_us}µs  "
                                f"trig={info.get('trig', '?')}  ext={info.get('ext', '?')}")
            for i in range(7):
                k = f"m{i + 1}"
                if k in info:
                    try:
                        v = int(info[k])
                    except ValueError:
                        continue
                    if 0 <= v <= MAX_MA:
                        cur = int(self.var_ma[i].get())
                        if v != cur:
                            self._log(f"通道 {i + 1} 软件限幅：{cur} → {v} mA")
                        self.var_ma[i].set(v)
                        self.cfg["ma"][i] = v
            save_settings(self.cfg)
        elif line.startswith("OK PONG"):
            self.var_status.set(f"状态：已连接（固件 {line[len('OK PONG '):]}）")

    # ---------------- 关闭 ----------------
    def _save_ui_state(self) -> None:
        try:
            self.cfg["seq_hz"] = float(self.var_seq_hz.get())
            self.cfg["blink_ch"] = int(self.var_blink_ch.get())
            self.cfg["blink_hz"] = float(self.var_blink_hz.get())
            self.cfg["blink_duty"] = int(self.var_blink_duty.get())
            self.cfg["trig_mode"] = int(self.var_trig_mode.get())
            self.cfg["trig_width_us"] = int(self.var_trig_width.get())
            self.cfg["ext_trig"] = bool(self.var_ext_trig.get())
            self.cfg["mask"] = [bool(b.get()) for b in self.var_mask]
            self.cfg["ma"] = [int(v.get()) for v in self.var_ma]
            save_settings(self.cfg)
        except Exception:
            pass

    def _on_close(self) -> None:
        self._save_ui_state()
        try:
            if self._connected:
                self.link.write_line("OFF")
        except Exception:
            pass
        try:
            self.link.close()
        except Exception:
            pass
        self.destroy()


def main() -> None:
    try:
        app = App()
        app.mainloop()
    except Exception:
        traceback.print_exc()
        try:
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("程序异常", traceback.format_exc())
            root.destroy()
        except Exception:
            pass
        raise


if __name__ == "__main__":
    main()
