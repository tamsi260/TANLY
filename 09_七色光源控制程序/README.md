# 七色 LED 光源控制程序（STM32 固件 + 桌面控制台）

配套硬件：`03_硬件资料/03_光源与PCB设计/` 里的 **LED 驱动板**（Board2 控制板 + Board1 光源板）。
控制链路：`STM32F103C8T6 (BluePill)` --I2C--> `MCP4725` (V_DAC) --> `TLV9064 ×2 恒流环` --> `AOD4184A ×7` --> 光源板 7 路（CH1–CH7）；
`STM32` --GPIO--> `74HC4051` (S0/S1/S2/E) 分时选通；`USART1` 经 `CH340N` 接 USB；`PA0/PA1` 接相机触发 `J_TRIG`。

```
09_七色光源控制程序/
├─ STM32固件/                裸机 HAL 工程（Makefile + arm-none-eabi-gcc）
│  ├─ Core/Inc|Src/          app_config.h / mcp4725 / led_ctl / protocol / main / stm32f1xx_it
│  ├─ Drivers/               STM32F1xx HAL + CMSIS
│  ├─ startup_stm32f103xb.s  STM32F103C8TX_FLASH.ld
│  └─ Makefile
└─ 桌面控制程序/
   ├─ led_controller.py      Tkinter 图形界面
   ├─ serial/                 内嵌 pyserial 3.5（免 pip）
   └─ 启动控制台.bat
```

## 一、引脚分配（与 Board2 控制板网表一致）

| 功能 | STM32 引脚 | 网络 | 说明 |
|---|---|---|---|
| 74HC4051 S0/S1/S2 | PB0 / PB1 / PB10 | MUX_S0/S1/S2 | 选通 CH1–CH7（Y0–Y6） |
| 74HC4051 E | PB11 | MUX_EN_N | **低有效**；板上 R3 上拉到 3V3，上电默认关断 |
| MCP4725 SCL/SDA | PB6 / PB7 | I2C_SCL / I2C_SDA | I2C1，400 kHz，7 位地址 0x60 |
| MCP4725 输出 | — | V_DAC | 0–0.5 V 对应 0–1.0 A |
| 串口 TX/RX | PA9 / PA10 | USART1_TX / USART1_RX | USART1，115200 8N1，经 RRX1 / RTX1 接 CH340N |
| 触发输出 | PA0 | TRIG_OUT | TIM2_CH1，接 J_TRIG-1（相机外触发） |
| 触发输入 | PA1 | TRIG_IN | EXTI1 上升沿，接 J_TRIG-2 |
| 心跳 | PC13 | — | BluePill 板载 LED（低有效） |

> **当前固件仅适用于右排插座已纠正的新版 PCB2。** 旧打样板的右排插座方向相反，不能直接使用这份固件。
> 蓝丸由 J_MCU_R 第 18 脚的 5 V 供电，第 19 脚接地，两个 3V3 脚悬空。
> 新增 C13（100 nF，0805，C49678）接在 U7 第 5 脚 USB_VBUS 和 GND 之间，保留 CH340_V3 上的 C12。

**电流关系**：`I_LED(A) = V_DAC / 0.5 Ω`，`V_DAC = code / 4096 × 3.3 V`，`code = mA × 2048 / 3300`
（固件把 code 限幅在 `621 = 0.500 V → 1.000 A`；`LED_MAX_MA` 可改）。

**软件热限幅**（12 V 直供、MOSFET 线性耗散；`app_config.h` 的 `LED_AVG_MA_MAX = 300`）：
按 `I × duty ≤ 300 mA` 折算，超出请求会被固件自动钳位并在 `OK` 回复与 `STATUS` 的 `m1..m7` 里回报实际值。

| 模式 | 每路占空比 | 允许电流上限 |
|---|---|---|
| `ON`（常亮） | 100% | **300 mA** |
| `BLINK` | duty% | `30000 / duty` mA（50% → 600 mA；10% → 1000 mA） |
| `SEQ` 内部定时 | 1/使能通道数 | `300 × 路数` mA（7 路 → 1000 mA；1 路 → 300 mA） |
| `SEQ` 外部触发 | 触发暂停时保持当前通道 | **300 mA** |

切换到 `TRIGIN 1` 后立即按常亮上限限制分时电流。切回 `TRIGIN 0` 后保留限幅值，如需提高电流须重新发送 `SEQ` 或 `CUR`。

桌面程序在每次 `ON/BLINK/SEQ/CUR` 后自动发 `STATUS`，把滑块同步为固件实际生效值。

**通道颜色**（固件/界面一致）：CH1 宝蓝 455 nm (D9,D10) · CH2 蓝 475 nm (D11,D12) · CH3 青 500 nm (D13,D14) ·
CH4 绿 525 nm (D15,D16) · CH5 Lime/黄绿 (D1,D2) · CH6 PC-Amber/琥珀 (D3,D4) · CH7 深红 660+630 nm (D5–D8 四串)。

> ⚠ **硬件注意（来自原理图/PCB 审查）**
> 1. 新版 PCB2 的 CH4 基准网 `VREF_4` 已连接 U4-12、U5-12 和 RPD4-1。仍需装板后验证绿光通道。
> 2. 光源板 LED 极性：2026-12-15 已用万用表二极管档实测 D9 / D13，实物方向正常、无需返修；两个 LED 封装/符号库的引脚命名（1=K 与 1=A）不一致属库文档问题，下一版统一即可。
> 3. `R_s = 0.5 Ω`；首次上电先用小电流（如 `ON 1 100`）测 `V_DAC ≈ 0.050 V` 与回路电流，确认后再加大。

## 二、固件编译与烧录

需要 `arm-none-eabi-gcc`（xPack 15.2.1 已验证），`make`（Git Bash / MSYS2 均可）或直接使用自带的 `build.py`（无需 make）。

```bash
cd STM32固件
python build.py            # 生成 build/led_ctl.elf / .bin / .hex
python build.py flash      # 调用 STM32_Programmer_CLI（SWD：SWDIO/SWCLK/GND/3V3，BOOT0=0）
# 或者：make / make flash
```
也可用 STM32CubeProgrammer 手动烧写 `build/led_ctl.bin` 到 `0x08000000`。

> ⚠ 工具链不要放在含中文的路径下（Windows 下 gcc 会把自身路径按 ANSI 编码，链接时找不到 `lib/gcc` 的 crt/libc）。
> 本项目工作区路径含中文，本次编译是把 xPack 工具链放到纯 ASCII 路径（如 `C:\armtc\...`）并加入 PATH 完成的。

## 三、串口协议（USART1，115200 8N1，文本行，`\n` 结尾）

回复均为 `OK ...` / `ERR ARG|RANGE|UNKNOWN|DAC`。`hz_x10 = 频率 × 10`（210 Hz → `2100`）。

| 指令 | 说明 | 示例 |
|---|---|---|
| `PING` | 握手 | `PING` → `OK PONG LEDCTL 1.0` |
| `HELP` | 指令表 | |
| `OFF` | 全部关断（关 MUX、DAC=0、停 TIM2） | `OFF` |
| `ON <ch> <ma>` | 单通道常亮，ch=1..7，ma=0..1000 | `ON 3 700` |
| `BLINK <ch> <ma> <hz10> <duty>` | 单路闪烁，hz10=1..500（0.1–50 Hz），duty=1..99 % | `BLINK 1 500 10 50`（1 Hz） |
| `SEQ <hz10> <mask> <m1>..<m7>` | 分时，mask 位 0..6 对应 CH1..CH7（支持 `0x7F`） | `SEQ 2100 0x7F 700 700 700 700 700 700 700` |
| `CUR <ch> <ma>` | 修改某通道电流；ON/BLINK 立即生效，SEQ 下一时隙生效 | `CUR 5 600` |
| `FREQ <hz10>` | 修改当前 SEQ 帧频或 BLINK 频率 | `FREQ 4000`（400 Hz） |
| `TRIG <mode> [width_us]` | 触发输出：0 关 / 1 每时隙 / 2 每帧；width 1..100000 µs | `TRIG 1 100` |
| `TRIGIN <0\|1>` | 1 = 由 TRIG_IN 上升沿逐时隙推进（关闭内部定时） | `TRIGIN 1` |
| `STATUS` | 状态回显：`mode hz10 slot_us mask ch trig width ext m1..m7` | |

MCP4725 使用两字节 Fast Write，不写入 EEPROM。使用 `ON 1 100` 时码值为 62，发送 `00 3E`。若写入失败，固件关断 MUX 并停止定时。命令执行期间写入失败返回 `ERR DAC`，分时中断内写入失败后 `STATUS` 显示 `mode=OFF`。

约束：`slot_us = 10_000_000 / (hz10 × 使能通道数)`，固件要求 **250 µs ≤ slot_us ≤ 4 s**。
7 路全开时最大帧频 `1e6/(250×7) ≈ 571 Hz`；桌面程序会自动把超限频率钳到上限。

## 四、桌面控制台

```bash
cd 桌面控制程序
python led_controller.py       # 或双击 启动控制台.bat
```
- 串口下拉自动列出 CH340；点【连接】→ 自动 `PING` 并同步触发设置。
- 每路：电流滑块/输入框（mA）、分时使能勾选、【点亮】。
- 【■ 全部关闭】、单路闪烁面板、七色分时面板（帧频率 + 自动计算每时隙 µs）、触发面板、手动指令、刷新状态、通信日志。
- 配置自动保存到同目录 `led_settings.json`；关闭窗口/断开时发送 `OFF` 再关串口。

## 五、文件说明

| 文件 | 内容 |
|---|---|
| `Core/Inc/app_config.h` | 全部引脚、限幅、常量 |
| `Core/Src/mcp4725.c` | I2C1 硬件发送、启动时总线恢复及电流换算 |
| `Core/Src/led_ctl.c` | 状态机：OFF/ON/BLINK/SEQ；TIM2 时隙中断；EXTI 外触发；触发脉冲 |
| `Core/Src/protocol.c` | 行协议解析与回复 |
| `Core/Src/main.c` | 时钟 72 MHz、GPIO、TIM2、I2C1/USART1、主循环心跳 |
| `Core/Src/stm32f1xx_it.c` | SysTick / TIM2 / USART1 / EXTI1 中断入口 |
| `build.py` | 无 make 的构建/烧录脚本（`python build.py [build|clean|flash]`） |
| `Makefile` | 等价 make 构建（`make` / `make flash`） |
| `桌面控制程序/led_controller.py` | 图形界面与串口收发 |
| `桌面控制程序/启动控制台.bat` | 双击启动（调用 python） |

## 六、上电与调试建议

1. 先不接光源板，确认控制板和蓝丸已供电，再连接 USB，串口发 `PING` 应回 `OK PONG LEDCTL 1.0`。
2. 发 `ON 1 100`，用万用表测 `V_DAC ≈ 0.050 V`。接好光源板后测 RS1 两端压降，按 0.5 Ω 换算回路电流。
3. 发送 `TRIG 1 100` 后启动内部定时分时，用示波器核对 PA0 的脉宽及其与实际光输出的相对时序。
4. 桌面端点【启动七色分时】默认 210 Hz，对应帧周期 4.76 ms，供 7 色共轴显微成像同步采集。

## 七、已知限制

- BLINK 最低 0.1 Hz、最高 50 Hz（TIM2 1 ms 节拍）；超过 50 Hz 请用 SEQ 或外部触发。
- 外部触发（TRIGIN=1）时每来一个上升沿推进一个时隙；触发输出由 TIM2 一次性脉冲产生，脉宽为 `TRIG width`。
- 内部定时分时在 DAC 更新后发出触发脉冲，脉宽最多为该时隙剩余时间。I2C 写入占用部分时隙，实际点亮时间短于时隙长度。
- 当前版本已完成交叉编译及 ARM 模拟测试，尚未在新版实板上测量串口、I2C 波形、回路电流或相机触发时序。
