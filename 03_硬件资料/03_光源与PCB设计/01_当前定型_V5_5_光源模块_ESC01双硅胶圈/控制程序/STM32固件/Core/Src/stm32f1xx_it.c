/**
  ******************************************************************************
  * @file    stm32f1xx_it.c
  * @brief   中断服务程序
  ******************************************************************************
  */
#include "stm32f1xx_hal.h"
#include "app_config.h"
#include "protocol.h"
#include "led_ctl.h"

void SysTick_Handler(void)
{
    HAL_IncTick();
}

void TIM2_IRQHandler(void)
{
    led_ctl_tim_isr();
}

void USART1_IRQHandler(void)
{
    /* STM32F1 按 SR、DR 的顺序读出以清除 RXNE 和错误标志。 */
    uint32_t sr = USART1->SR;
    uint8_t data = (uint8_t)USART1->DR;
    if (sr & (USART_SR_ORE | USART_SR_FE | USART_SR_NE | USART_SR_PE))
    {
        protocol_rx_error_isr();
    }
    else if (sr & USART_SR_RXNE)
    {
        protocol_rx_isr(data);
    }
}

void EXTI1_IRQHandler(void)
{
    if ((EXTI->PR & EXTI_PR_PR1) != 0U)
    {
        EXTI->PR = EXTI_PR_PR1;                 /* 写 1 清除挂起 */
        led_ctl_exti_isr();
    }
}

void NMI_Handler(void)
{
    while (1) { }
}

void HardFault_Handler(void)
{
    while (1) { }
}

void MemManage_Handler(void)
{
    while (1) { }
}

void BusFault_Handler(void)
{
    while (1) { }
}

void UsageFault_Handler(void)
{
    while (1) { }
}
