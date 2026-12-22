# -*- coding: utf-8 -*-
"""
七色 LED 控制板固件构建脚本（无需 make）
用法：
  python build.py            编译 -> build/led_ctl.elf .bin .hex
  python build.py clean      清理 build/
  python build.py flash      调用 STM32_Programmer_CLI 烧录 build/led_ctl.bin
环境：arm-none-eabi-gcc 在 PATH 中，或设置环境变量 GCC_BIN 指向其 bin 目录。
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
TARGET = "led_ctl"

CC = "arm-none-eabi-gcc"
OBJCOPY = "arm-none-eabi-objcopy"
SIZE = "arm-none-eabi-size"
CLI = "STM32_Programmer_CLI"

# 在 Windows 上避免 GCC 在系统临时目录创建中间文件。
CFLAGS = [
    "-pipe",
    "-mcpu=cortex-m3", "-mthumb", "-mfloat-abi=soft",
    "-DSTM32F103xB", "-DUSE_HAL_DRIVER",
    "-Os", "-g3", "-Wall", "-Wextra", "-Wno-unused-parameter",
    "-ffunction-sections", "-fdata-sections",
    f"-I{ROOT / 'Core' / 'Inc'}",
    f"-I{ROOT / 'Drivers' / 'STM32F1xx_HAL_Driver' / 'Inc'}",
    f"-I{ROOT / 'Drivers' / 'CMSIS' / 'Include'}",
    f"-I{ROOT / 'Drivers' / 'CMSIS' / 'Device' / 'ST' / 'STM32F1xx' / 'Include'}",
]
LDFLAGS = [
    "-save-temps=obj",
    "-mcpu=cortex-m3", "-mthumb", "-mfloat-abi=soft",
    "-T", str(ROOT / "STM32F103C8TX_FLASH.ld"),
    "-Wl,--gc-sections", "-Wl,-Map=" + str(BUILD / "led_ctl.map"),
    "-specs=nano.specs", "-specs=nosys.specs",
]

C_SOURCES = [
    ROOT / "Core" / "Src" / "main.c",
    ROOT / "Core" / "Src" / "mcp4725.c",
    ROOT / "Core" / "Src" / "led_ctl.c",
    ROOT / "Core" / "Src" / "protocol.c",
    ROOT / "Core" / "Src" / "stm32f1xx_it.c",
    ROOT / "Drivers" / "CMSIS" / "Device" / "ST" / "STM32F1xx" / "Source" / "system_stm32f1xx.c",
    ROOT / "Drivers" / "STM32F1xx_HAL_Driver" / "Src" / "stm32f1xx_hal.c",
    ROOT / "Drivers" / "STM32F1xx_HAL_Driver" / "Src" / "stm32f1xx_hal_cortex.c",
    ROOT / "Drivers" / "STM32F1xx_HAL_Driver" / "Src" / "stm32f1xx_hal_rcc.c",
    ROOT / "Drivers" / "STM32F1xx_HAL_Driver" / "Src" / "stm32f1xx_hal_gpio.c",
    ROOT / "Drivers" / "STM32F1xx_HAL_Driver" / "Src" / "stm32f1xx_hal_flash.c",
    ROOT / "Drivers" / "STM32F1xx_HAL_Driver" / "Src" / "stm32f1xx_hal_pwr.c",
    ROOT / "Drivers" / "STM32F1xx_HAL_Driver" / "Src" / "stm32f1xx_hal_dma.c",
    ROOT / "Drivers" / "STM32F1xx_HAL_Driver" / "Src" / "stm32f1xx_hal_exti.c",
    ROOT / "Drivers" / "STM32F1xx_HAL_Driver" / "Src" / "stm32f1xx_hal_tim.c",
    ROOT / "Drivers" / "STM32F1xx_HAL_Driver" / "Src" / "stm32f1xx_hal_uart.c",
    ROOT / "Drivers" / "STM32F1xx_HAL_Driver" / "Src" / "stm32f1xx_hal_i2c.c",
]
A_SOURCES = [ROOT / "startup_stm32f103xb.s"]


def run(cmd, **kw):
    print(" ".join(str(c) for c in cmd))
    r = subprocess.run(cmd, **kw)
    if r.returncode != 0:
        raise SystemExit(r.returncode)
    return r


def clean():
    if BUILD.exists():
        shutil.rmtree(BUILD)
    print("clean done")


def build():
    BUILD.mkdir(exist_ok=True)
    objs = []
    for src in C_SOURCES + A_SOURCES:
        obj = BUILD / (src.stem + "_" + src.suffix.lstrip(".") + ".o")
        objs.append(obj)
        if src.suffix == ".c":
            run([CC, *CFLAGS, "-c", str(src), "-o", str(obj)])
        else:
            run([CC, *CFLAGS, "-c", str(src), "-o", str(obj)])
    elf = BUILD / (TARGET + ".elf")
    run([CC, *LDFLAGS, "-o", str(elf), *[str(o) for o in objs]])
    binp = BUILD / (TARGET + ".bin")
    hexp = BUILD / (TARGET + ".hex")
    run([OBJCOPY, "-O", "binary", str(elf), str(binp)])
    run([OBJCOPY, "-O", "ihex", str(elf), str(hexp)])
    r = run([SIZE, str(elf)], capture_output=True, text=True)
    print(r.stdout)
    print("BUILD OK ->", binp)


def flash():
    binp = BUILD / (TARGET + ".bin")
    if not binp.exists():
        raise SystemExit("未找到 build/led_ctl.bin，先运行 python build.py")
    run([CLI, "-c", "port=SWD", "-w", str(binp), "0x08000000", "-v", "-rst"])


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "build"
    if action == "clean":
        clean()
    elif action == "flash":
        flash()
    else:
        build()
