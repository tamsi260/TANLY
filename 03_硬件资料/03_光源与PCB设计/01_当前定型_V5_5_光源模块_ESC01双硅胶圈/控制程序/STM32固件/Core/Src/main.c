/**
  ******************************************************************************
  * @file    main.c
  * @brief   七色 LED 控制板 —— STM32F103C8T6 (BluePill) 固件入口
  *
  * 外设分配（新版 PCB2）：
  *   PB0/PB1/PB10 : 74HC4051 S0/S1/S2
  *   PB11         : 74HC4051 E (MUX_EN_N，低有效)
  *   PB6/PB7      : I2C1 SCL/SDA -> MCP4725 (0x60)
  *   PA9/PA10     : USART1 TX/RX -> CH340N USB 串口 (115200)
  *   PA0          : TIM2_CH1 触发输出 (J_TRIG 1)
  *   PA1          : EXTI1 触发输入 (J_TRIG 2)
  *   PC13         : BluePill 板载 LED 心跳指示
  ******************************************************************************
  */
#include "stm32f1xx_hal.h"
#include "app_config.h"
#include "protocol.h"
#include "led_ctl.h"
#include "mcp4725.h"

static void SystemClock_Config(void);
static void GPIO_Config(void);
static void TIM2_Config(void);
static void USART1_Config(void);

int main(void)
{
    uint32_t last_toggle = 0UL;

    HAL_Init();
    SystemClock_Config();
    /* TIM2/EXTI1 内部也会等待 I2C，超时计时必须能抢占这两个中断。 */
    HAL_NVIC_SetPriority(SysTick_IRQn, 0, 0);

    GPIO_Config();
    TIM2_Config();

    mcp4725_init();
    led_ctl_init();
    protocol_init();
    USART1_Config();

    last_toggle = HAL_GetTick();

    while (1)
    {
        protocol_poll();

        /* PC13 心跳：OFF 时熄灭(高)，工作时常亮闪烁 */
        if ((HAL_GetTick() - last_toggle) >= 500UL)
        {
            last_toggle = HAL_GetTick();
            if (led_ctl_is_off() != 0)
            {
                GPIOC->BSRR = (uint32_t)STATUS_LED_PIN;       /* 高 -> 灭 */
            }
            else
            {
                GPIOC->ODR ^= (uint32_t)STATUS_LED_PIN;
            }
        }
    }
}

static void SystemClock_Config(void)
{
    RCC_OscInitTypeDef osc = {0};
    RCC_ClkInitTypeDef clk = {0};

    osc.OscillatorType = RCC_OSCILLATORTYPE_HSE;
    osc.HSEState = RCC_HSE_ON;
    osc.HSEPredivValue = RCC_HSE_PREDIV_DIV1;
    osc.PLL.PLLState = RCC_PLL_ON;
    osc.PLL.PLLSource = RCC_PLLSOURCE_HSE;
    osc.PLL.PLLMUL = RCC_PLL_MUL9;
    (void)HAL_RCC_OscConfig(&osc);

    clk.ClockType = RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_SYSCLK |
                    RCC_CLOCKTYPE_PCLK1 | RCC_CLOCKTYPE_PCLK2;
    clk.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
    clk.AHBCLKDivider = RCC_SYSCLK_DIV1;
    clk.APB1CLKDivider = RCC_HCLK_DIV2;      /* PCLK1 = 36MHz */
    clk.APB2CLKDivider = RCC_HCLK_DIV1;      /* PCLK2 = 72MHz */
    (void)HAL_RCC_ClockConfig(&clk, FLASH_LATENCY_2);
}

static void GPIO_Config(void)
{
    GPIO_InitTypeDef g = {0};

    __HAL_RCC_GPIOA_CLK_ENABLE();
    __HAL_RCC_GPIOB_CLK_ENABLE();
    __HAL_RCC_GPIOC_CLK_ENABLE();
    __HAL_RCC_AFIO_CLK_ENABLE();

    /* PB0/PB1/PB10 选通线，PB11 使能线（初始高=关断） */
    g.Pin = GPIO_PIN_0 | GPIO_PIN_1 | GPIO_PIN_10 | GPIO_PIN_11;
    g.Mode = GPIO_MODE_OUTPUT_PP;
    g.Pull = GPIO_NOPULL;
    g.Speed = GPIO_SPEED_FREQ_HIGH;
    GPIOB->BSRR = (uint32_t)MUX_EN_PIN;
    HAL_GPIO_Init(GPIOB, &g);
    GPIOB->BRR = (uint32_t)(MUX_S0_PIN | MUX_S1_PIN | MUX_S2_PIN);

    /* PC13 心跳 LED（低有效，初始灭） */
    g.Pin = STATUS_LED_PIN;
    g.Mode = GPIO_MODE_OUTPUT_PP;
    HAL_GPIO_Init(GPIOC, &g);
    GPIOC->BSRR = (uint32_t)STATUS_LED_PIN;

    /* PA0 = TIM2_CH1 触发输出（AF 推挽） */
    g.Pin = TRIG_OUT_PIN;
    g.Mode = GPIO_MODE_AF_PP;
    g.Pull = GPIO_NOPULL;
    g.Speed = GPIO_SPEED_FREQ_HIGH;
    HAL_GPIO_Init(GPIOA, &g);

    /* PA1 = 触发输入（下拉，上升沿中断） */
    g.Pin = TRIG_IN_PIN;
    g.Mode = GPIO_MODE_INPUT;
    g.Pull = GPIO_PULLDOWN;
    HAL_GPIO_Init(GPIOA, &g);
    EXTI->IMR |= EXTI_IMR_MR1;
    EXTI->RTSR |= EXTI_RTSR_TR1;
    EXTI->FTSR &= ~EXTI_FTSR_TR1;
    EXTI->PR = EXTI_PR_PR1;
    HAL_NVIC_SetPriority(EXTI1_IRQn, 1, 0);
    HAL_NVIC_EnableIRQ(EXTI1_IRQn);
}

static void USART1_Config(void)
{
    GPIO_InitTypeDef io = {0};
    __HAL_RCC_USART1_CLK_ENABLE();
    io.Pin = SERIAL_TX_PIN;
    io.Mode = GPIO_MODE_AF_PP;
    io.Speed = GPIO_SPEED_FREQ_HIGH;
    HAL_GPIO_Init(GPIOA, &io);
    io.Pin = SERIAL_RX_PIN;
    io.Mode = GPIO_MODE_INPUT;
    io.Pull = GPIO_PULLUP;
    HAL_GPIO_Init(GPIOA, &io);

    USART1->CR1 = 0U;
    USART1->CR2 = 0U;
    USART1->CR3 = 0U;
    USART1->BRR = (HAL_RCC_GetPCLK2Freq() + UART_BAUDRATE / 2U) / UART_BAUDRATE;
    USART1->CR1 = USART_CR1_UE | USART_CR1_RE | USART_CR1_TE | USART_CR1_RXNEIE;
    HAL_NVIC_SetPriority(USART1_IRQn, 0, 0);
    HAL_NVIC_EnableIRQ(USART1_IRQn);
}

static void TIM2_Config(void)
{
    __HAL_RCC_TIM2_CLK_ENABLE();
    TIM2->CR1 = 0U;
    TIM2->PSC = 71U;          /* 72MHz / 72 = 1MHz */
    TIM2->ARR = 999U;         /* 默认 1ms */
    TIM2->CCMR1 = 0x0060U;    /* OC1M = PWM mode 1 */
    TIM2->CCER = TIM_CCER_CC1E;
    TIM2->CCR1 = 0U;
    TIM2->DIER = 0U;
    TIM2->EGR = TIM_EGR_UG;
    TIM2->SR = 0U;

    HAL_NVIC_SetPriority(TIM2_IRQn, 1, 0);
    HAL_NVIC_EnableIRQ(TIM2_IRQn);
}
