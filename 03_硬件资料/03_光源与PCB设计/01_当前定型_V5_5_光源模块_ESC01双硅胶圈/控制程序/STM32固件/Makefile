# =============================================================================
# 七色 LED 控制板固件 Makefile  (STM32F103C8T6 / BluePill, HAL)
#
# 用法（需要 arm-none-eabi-gcc 在 PATH 中）：
#   make            -> 生成 build/led_ctl.elf / .bin / .hex
#   make clean
#   make flash      -> 用 STM32CubeProgrammer CLI 通过 ST-Link 烧录
# 也可把 Core/、Drivers/ 加入 Keil/CubeIDE 工程（见 README）。
# =============================================================================

TARGET      := led_ctl
BUILD_DIR   := build
PREFIX      := arm-none-eabi-
CC          := $(PREFIX)gcc
OBJCOPY     := $(PREFIX)objcopy
SIZE        := $(PREFIX)size
GDB         := $(PREFIX)gdb

MCU         := -mcpu=cortex-m3 -mthumb
DEFS        := -DSTM32F103xB -DUSE_HAL_DRIVER
INCLUDES    := -ICore/Inc \
               -IDrivers/STM32F1xx_HAL_Driver/Inc \
               -IDrivers/CMSIS/Include \
               -IDrivers/CMSIS/Device/ST/STM32F1xx/Include

CFLAGS      := -pipe $(MCU) $(DEFS) $(INCLUDES) -O2 -g -Wall -Wextra -Wno-unused-parameter \
               -ffunction-sections -fdata-sections -fno-common -std=gnu11
LDFLAGS     := -save-temps=obj $(MCU) -TSTM32F103C8TX_FLASH.ld -Wl,--gc-sections -Wl,-Map=$(BUILD_DIR)/$(TARGET).map \
               -specs=nano.specs -specs=nosys.specs -lc -lm

SRCS        := Core/Src/main.c \
               Core/Src/led_ctl.c \
               Core/Src/protocol.c \
               Core/Src/mcp4725.c \
               Core/Src/stm32f1xx_it.c \
               Drivers/CMSIS/Device/ST/STM32F1xx/Source/system_stm32f1xx.c \
               Drivers/STM32F1xx_HAL_Driver/Src/stm32f1xx_hal.c \
               Drivers/STM32F1xx_HAL_Driver/Src/stm32f1xx_hal_cortex.c \
               Drivers/STM32F1xx_HAL_Driver/Src/stm32f1xx_hal_rcc.c \
               Drivers/STM32F1xx_HAL_Driver/Src/stm32f1xx_hal_gpio.c \
               Drivers/STM32F1xx_HAL_Driver/Src/stm32f1xx_hal_flash.c \
               Drivers/STM32F1xx_HAL_Driver/Src/stm32f1xx_hal_pwr.c \
               Drivers/STM32F1xx_HAL_Driver/Src/stm32f1xx_hal_dma.c \
               Drivers/STM32F1xx_HAL_Driver/Src/stm32f1xx_hal_exti.c \
               Drivers/STM32F1xx_HAL_Driver/Src/stm32f1xx_hal_tim.c \
               Drivers/STM32F1xx_HAL_Driver/Src/stm32f1xx_hal_uart.c \
               Drivers/STM32F1xx_HAL_Driver/Src/stm32f1xx_hal_i2c.c

ASM_SRCS    := startup_stm32f103xb.s

OBJS        := $(addprefix $(BUILD_DIR)/,$(notdir $(SRCS:.c=.o)))
OBJS        += $(addprefix $(BUILD_DIR)/,$(notdir $(ASM_SRCS:.s=.o)))

VPATH       := Core/Src \
               Drivers/CMSIS/Device/ST/STM32F1xx/Source \
               Drivers/STM32F1xx_HAL_Driver/Src \
               .

all: $(BUILD_DIR)/$(TARGET).elf $(BUILD_DIR)/$(TARGET).bin $(BUILD_DIR)/$(TARGET).hex

$(BUILD_DIR)/%.o: %.c | $(BUILD_DIR)
	@echo "CC      $<"
	@$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/%.o: %.s | $(BUILD_DIR)
	@echo "AS      $<"
	@$(CC) $(CFLAGS) -x assembler-with-cpp -c $< -o $@

$(BUILD_DIR)/$(TARGET).elf: $(OBJS)
	@echo "LD      $@"
	@$(CC) $(OBJS) $(LDFLAGS) -o $@
	@$(SIZE) $@

$(BUILD_DIR)/%.bin: $(BUILD_DIR)/%.elf
	@$(OBJCOPY) -O binary $< $@
	@echo "BIN     $@"

$(BUILD_DIR)/%.hex: $(BUILD_DIR)/%.elf
	@$(OBJCOPY) -O ihex $< $@
	@echo "HEX     $@"

$(BUILD_DIR):
	@mkdir -p $(BUILD_DIR)

flash: all
	STM32_Programmer_CLI -c port=SWD -w $(BUILD_DIR)/$(TARGET).bin 0x08000000 -v -rst

clean:
	rm -rf $(BUILD_DIR)

.PHONY: all clean flash
