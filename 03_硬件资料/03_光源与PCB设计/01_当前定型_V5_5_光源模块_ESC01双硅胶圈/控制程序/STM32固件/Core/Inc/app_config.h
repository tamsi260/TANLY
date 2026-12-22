/**
  ******************************************************************************
  * @file    app_config.h
  * @brief   七色 LED 控制板引脚与参数配置（与 Board2 控制板网表一致）
  *
  * 控制板硬件对应关系（新版 PCB2）：
  *   MUX_S0 -> PB0,  MUX_S1 -> PB1,  MUX_S2 -> PB10   (74HC4051 选通)
  *   MUX_EN_N -> PB11                                   (低有效使能, R3 10k 上拉)
  *   TRIG_OUT -> PA0 (TIM2_CH1)                         (J_TRIG pin1)
  *   TRIG_IN  -> PA1 (EXTI1)                            (J_TRIG pin2)
  *   I2C1_SCL -> PB6, I2C1_SDA -> PB7                   (MCP4725 @ 0x60)
  *   USART1_TX -> PA9, USART1_RX -> PA10                (CH340N)
  ******************************************************************************
  */
#ifndef APP_CONFIG_H
#define APP_CONFIG_H

#include "stm32f1xx_hal.h"

/* ---------------- 引脚 ---------------- */
#define MUX_S0_PORT        GPIOB
#define MUX_S0_PIN         GPIO_PIN_0
#define MUX_S1_PORT        GPIOB
#define MUX_S1_PIN         GPIO_PIN_1
#define MUX_S2_PORT        GPIOB
#define MUX_S2_PIN         GPIO_PIN_10
#define MUX_EN_PORT        GPIOB
#define MUX_EN_PIN         GPIO_PIN_11   /* 0 = 使能输出, 1 = 关断全部通道 */
#define TRIG_OUT_PORT      GPIOA
#define TRIG_OUT_PIN       GPIO_PIN_0    /* TIM2_CH1 输出比较 */
#define TRIG_IN_PORT       GPIOA
#define TRIG_IN_PIN        GPIO_PIN_1    /* EXTI1 上升沿 */
#define STATUS_LED_PORT    GPIOC
#define STATUS_LED_PIN     GPIO_PIN_13   /* BluePill 板载 LED，低有效 */

/* PCB2：右排 6/7 为 USART1，14/15 为 I2C1，均使用默认映射 */
#define SERIAL_TX_PIN       GPIO_PIN_9
#define SERIAL_RX_PIN       GPIO_PIN_10
#define DAC_SCL_PIN         GPIO_PIN_6
#define DAC_SDA_PIN         GPIO_PIN_7
#define DAC_BUS_HZ          400000UL

/* ---------------- 模拟链路 ---------------- */
/* I_LED = V_DAC / RS, RS = 0.5Ω；V_DAC = code/4096*3.3V
 * V5.5: 400 mA -> 0.200 V -> code=248 (nominal 399.61 mA)
 * code = mA * 2048 / 3300                                          */
#define LED_CHANNELS        7U
#define LED_MAX_MA          400U
#define DAC_VREF_MV         3300U
#define DAC_CODE_MAX        248U         /* V5.5 DAC software clamp */
#define DAC_CODE_ZERO       0U

/* V5.5 per-channel average limit. External trigger may hold a slot indefinitely. */
#define LED_AVG_MA_MAX      350U
#if LED_AVG_MA_MAX > LED_MAX_MA || LED_MAX_MA > 400U || DAC_CODE_MAX > 248U
#error V5.5 LED or DAC limit exceeds design rating
#endif

/* ---------------- MCP4725 ---------------- */
#define MCP4725_ADDR7       0x60U

/* ---------------- 串口 ---------------- */
#define UART_BAUDRATE       115200U

/* ---------------- 时序范围 ---------------- */
#define SEQ_SLOT_MIN_US     250UL        /* 每个时隙最短时间（含 I2C 切换开销） */
#define SEQ_FREQ_X10_MIN    10UL         /* 1.0 Hz（0.1Hz 为单位） */
#define SEQ_FREQ_X10_MAX    100000UL
#define BLINK_FREQ_X10_MIN  1UL          /* 0.1 Hz */
#define BLINK_FREQ_X10_MAX  500UL        /* 50.0 Hz */
#define TRIG_WIDTH_US_MIN   1UL
#define TRIG_WIDTH_US_MAX   100000UL

#endif /* APP_CONFIG_H */
