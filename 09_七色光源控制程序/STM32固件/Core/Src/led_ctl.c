/**
  ******************************************************************************
  * @file    led_ctl.c
  * @brief   七色 LED 控制核心：74HC4051 通道选通 + MCP4725 恒流设定 + TIM2 时序
  *
  * 模式：
  *   OFF   : 全部关断（MUX_EN_N = 1）
  *   ON    : 单通道常亮，电流可调
  *   BLINK : 单通道按频率/占空比闪烁（TIM2 1ms 节拍在中断内开关 MUX_EN_N）
  *   SEQ   : 7 路分时点亮（每通道 0.1Hz 精度帧频），或由 TRIG_IN 外部脉冲逐时隙推进
  *
  * 电流关系：I_LED(mA) = V_DAC / 0.5Ω，V_DAC = code/4096*3.3V
  *   => code = mA * 2048 / 3300（限幅 621 = 1.000A）
  ******************************************************************************
  */
#include "led_ctl.h"
#include "mcp4725.h"

#include <stdio.h>
#include <string.h>

typedef struct
{
    volatile led_mode_t mode;
    uint16_t   ma[LED_CHANNELS];      /* 每通道目标电流(mA) */
    uint8_t    on_ch;                 /* ON/BLINK 当前通道 0..6 */
    uint16_t   blink_hz_x10;
    uint8_t    blink_duty;
    uint16_t   seq_freq_x10;
    int32_t    seq_mask;
    uint8_t    seq_ch;                /* 当前时隙通道 0..6 */
    uint8_t    seq_first;             /* 每帧第一个使能通道 */
    uint8_t    trig_mode;             /* 0=关 1=每个时隙 2=每帧 */
    uint32_t   trig_width_us;
    uint8_t    ext_trig;              /* 1=由 TRIG_IN 上升沿推进时隙 */
    uint16_t   cur_psc;               /* TIM2 每 tick 对应 us */
    uint32_t   slot_us;
    uint32_t   blink_cnt;
    uint32_t   blink_on_ms;
    uint32_t   blink_off_ms;
    uint8_t    blink_state;
} led_state_t;

static led_state_t g;

/* TIM2 计数时钟：APB1=36MHz，定时器时钟 = APB1 x2 = 72MHz（见 main.c SystemClock_Config）
   旧代码按 1MHz(1us/tick) 估算 PSC/ARR，导致实际时隙快 72 倍，这里按 72MHz 精确换算。 */
#define LED_TIM2_CLK_HZ  72000000UL

/* ---------------- GPIO 辅助 ---------------- */
static inline void mux_disable(void)
{
    GPIOB->BSRR = (uint32_t)MUX_EN_PIN;       /* PB11 = 1 -> 关断 */
}

static inline void mux_enable(void)
{
    GPIOB->BRR = (uint32_t)MUX_EN_PIN;        /* PB11 = 0 -> 使能 */
}

static void mux_select(uint8_t ch)
{
    uint32_t set_bits = 0UL;
    uint32_t rst_bits = 0UL;

    if ((ch & 0x01U) != 0U) { set_bits |= (uint32_t)MUX_S0_PIN; } else { rst_bits |= (uint32_t)MUX_S0_PIN; }
    if ((ch & 0x02U) != 0U) { set_bits |= (uint32_t)MUX_S1_PIN; } else { rst_bits |= (uint32_t)MUX_S1_PIN; }
    if ((ch & 0x04U) != 0U) { set_bits |= (uint32_t)MUX_S2_PIN; } else { rst_bits |= (uint32_t)MUX_S2_PIN; }

    GPIOB->BSRR = set_bits;
    GPIOB->BRR = rst_bits;
}

/* ---------------- TIM2 时序 ---------------- */
static void tim2_stop(void)
{
    TIM2->CR1 &= ~TIM_CR1_CEN;
    TIM2->DIER = 0U;
    TIM2->CCMR1 &= ~TIM_CCMR1_OC1PE;
    TIM2->CCR1 = 0U;
    TIM2->SR = 0U;
}

/* 未收到 DAC 确认时保持关断，防止沿用上一通道的电流。 */
static int apply_slot(uint8_t ch, uint8_t enable)
{
    mux_disable();
    mux_select(ch);
    if (mcp4725_set_code(mcp4725_code_of_ma(g.ma[ch])) != 0)
    {
        tim2_stop();
        g.mode = LED_MODE_OFF;
        return LED_ERR_DAC;
    }
    g.on_ch = ch;
    if (enable != 0U) { mux_enable(); }
    return 0;
}

static void tim2_load(uint32_t period_us)
{
    uint64_t ticks;
    uint32_t psc = 1UL;
    uint32_t arr;

    if (period_us == 0UL)
    {
        period_us = 1UL;
    }
    ticks = (uint64_t)period_us * (uint64_t)(LED_TIM2_CLK_HZ / 1000000UL); /* 72 ticks/us */
    while ((ticks / (uint64_t)psc) > 65536ULL)
    {
        psc++;
    }
    arr = (uint32_t)(ticks / (uint64_t)psc);
    if (arr < 2UL)
    {
        arr = 2UL;
    }
    if (arr > 65536UL)
    {
        arr = 65536UL;
    }

    TIM2->CR1 = 0U;
    TIM2->DIER = 0U;
    TIM2->CCMR1 &= ~TIM_CCMR1_OC1PE;
    TIM2->PSC = (uint16_t)(psc - 1UL);
    TIM2->ARR = (uint16_t)(arr - 1UL);
    TIM2->CCR1 = 0U;
    TIM2->CNT = 0U;
    TIM2->EGR = TIM_EGR_UG;                   /* 装载 PSC/ARR 并产生更新事件 */
    TIM2->SR = 0U;
    g.cur_psc = (uint16_t)psc;
}

static void tim2_start_irq(void)
{
    TIM2->DIER = TIM_DIER_UIE;
    TIM2->CR1 = TIM_CR1_CEN;
}

static void trigger_out(uint8_t fire)
{
    uint32_t width;
    uint32_t end;

    /* 先切换通道并完成 I2C 写入，再产生相机触发沿。 */
    TIM2->CCMR1 &= ~TIM_CCMR1_OC1PE;
    if ((fire == 0U) || (g.trig_mode == 0U))
    {
        TIM2->CCR1 = 0U;
        return;
    }
    width = (uint32_t)(((uint64_t)g.trig_width_us * (LED_TIM2_CLK_HZ / 1000000UL)) /
                       (uint64_t)g.cur_psc);
    if (width < 1UL)
    {
        width = 1UL;
    }
    end = TIM2->CNT + width;
    if (end > TIM2->ARR) { end = TIM2->ARR; }
    TIM2->CCR1 = (uint16_t)end;
    /* 在下一次溢出时自动装载 0，避免 DAC 更新前重复上一脉冲。 */
    TIM2->CCMR1 |= TIM_CCMR1_OC1PE;
    TIM2->CCR1 = 0U;
}

/* 外部触发模式(TRIGIN=1)下的一次性触发脉冲：
   用 TIM2 PWM1 输出高电平，到更新事件(ticks 个 tick)时由 TIM 中断停止并清零 CCR1 */
static void trigger_pulse_oneshot(void)
{
    uint32_t ticks;

    tim2_load((uint32_t)g.trig_width_us);          /* 选 PSC 使 ticks <= 65535 */
    ticks = (uint32_t)(((uint64_t)g.trig_width_us * (LED_TIM2_CLK_HZ / 1000000UL)) /
                       (uint64_t)g.cur_psc);
    if (ticks < 1UL)
    {
        ticks = 1UL;
    }
    if (ticks > 65535UL)
    {
        ticks = 65535UL;
    }
    TIM2->ARR = (uint16_t)(ticks - 1UL);
    TIM2->CNT = 0U;
    TIM2->CCR1 = (uint16_t)ticks;                 /* CNT < CCR1：整个周期输出高 */
    TIM2->EGR = TIM_EGR_UG;
    TIM2->CCMR1 |= TIM_CCMR1_OC1PE;
    TIM2->CCR1 = 0U;
    TIM2->SR = 0U;
    TIM2->DIER = TIM_DIER_UIE;
    TIM2->CR1 = TIM_CR1_CEN;
}

/* ---------------- 通道掩码 ---------------- */
static uint8_t first_enabled(void)
{
    uint8_t i;
    for (i = 0U; i < LED_CHANNELS; i++)
    {
        if ((g.seq_mask & (int32_t)(1U << i)) != 0)
        {
            return i;
        }
    }
    return 0U;
}

static uint8_t next_enabled(uint8_t cur)
{
    uint8_t i;
    for (i = 1U; i <= LED_CHANNELS; i++)
    {
        uint8_t c = (uint8_t)((cur + i) % LED_CHANNELS);
        if ((g.seq_mask & (int32_t)(1U << c)) != 0)
        {
            return c;
        }
    }
    return cur;
}

static uint32_t popcount7(int32_t mask)
{
    uint32_t n = 0UL;
    uint8_t i;
    for (i = 0U; i < LED_CHANNELS; i++)
    {
        if ((mask & (int32_t)(1U << i)) != 0)
        {
            n++;
        }
    }
    return n;
}

/* ---------------- 软件热限幅 ----------------
 * 12V 直供时 MOSFET 线性耗散，限制 "电流 × 占空比" 的等效平均值 ≤ LED_AVG_MA_MAX。
 *   ON   : duty=100%  -> 上限 300 mA
 *   BLINK: duty=duty% -> 上限 30000/duty mA（50% -> 600 mA，10% -> 1000 mA）
 *   SEQ  : 每路 duty=1/slots -> 上限 300×slots mA（7 路 -> 1000 mA）
 */
static uint16_t limit_by_duty(uint16_t ma, uint32_t duty_x100)
{
    uint32_t max_ma;

    if (duty_x100 == 0UL)
    {
        return 0U;
    }
    max_ma = ((uint32_t)LED_AVG_MA_MAX * 100UL) / duty_x100;
    if (max_ma > LED_MAX_MA)
    {
        max_ma = LED_MAX_MA;
    }
    if ((uint32_t)ma > max_ma)
    {
        return (uint16_t)max_ma;
    }
    return ma;
}

static uint16_t limit_for_slots(uint16_t ma, uint32_t slots)
{
    uint32_t max_ma;

    if (slots == 0UL)
    {
        return 0U;
    }
    /* 外触发可能无限期停在某一路，不能假定每路占空比为 1/slots。 */
    max_ma = (uint32_t)LED_AVG_MA_MAX * (g.ext_trig ? 1UL : slots);
    if (max_ma > LED_MAX_MA)
    {
        max_ma = LED_MAX_MA;
    }
    if ((uint32_t)ma > max_ma)
    {
        return (uint16_t)max_ma;
    }
    return ma;
}

/* ---------------- 中断入口 ---------------- */
void led_ctl_tim_isr(void)
{
    if ((TIM2->SR & TIM_SR_UIF) == 0U)
    {
        return;
    }
    TIM2->SR = (uint32_t)(~TIM_SR_UIF);

    if ((g.mode == LED_MODE_SEQ) && (g.ext_trig != 0U))
    {
        /* 外部触发模式：更新事件 = 一次性触发脉冲结束，停止定时器 */
        TIM2->CR1 &= ~TIM_CR1_CEN;
        TIM2->DIER = 0U;
        TIM2->CCR1 = 0U;
        return;
    }

    if ((g.mode == LED_MODE_SEQ) && (g.ext_trig == 0U))
    {
        uint8_t ch = next_enabled(g.seq_ch);
        g.seq_ch = ch;
        if (apply_slot(ch, 1U) != 0) { return; }
        trigger_out((uint8_t)((g.trig_mode == 1U) ||
                              ((g.trig_mode == 2U) && (ch == g.seq_first))));
    }
    else if (g.mode == LED_MODE_BLINK)
    {
        g.blink_cnt++;
        if (g.blink_state != 0U)
        {
            if (g.blink_cnt >= g.blink_on_ms)
            {
                mux_disable();
                g.blink_state = 0U;
                g.blink_cnt = 0UL;
            }
        }
        else
        {
            if (g.blink_cnt >= g.blink_off_ms)
            {
                mux_enable();
                g.blink_state = 1U;
                g.blink_cnt = 0UL;
            }
        }
    }
    else
    {
        /* 其它模式不应运行 TIM2 */
    }
}

void led_ctl_exti_isr(void)
{
    if ((g.mode == LED_MODE_SEQ) && (g.ext_trig != 0U))
    {
        uint8_t ch = next_enabled(g.seq_ch);
        g.seq_ch = ch;
        if (apply_slot(ch, 1U) != 0) { return; }
        if ((g.trig_mode != 0U) &&
            ((g.trig_mode == 1U) || ((g.trig_mode == 2U) && (ch == g.seq_first))))
        {
            trigger_pulse_oneshot();
        }
    }
}

/* ---------------- 命令实现 ---------------- */
void led_ctl_init(void)
{
    memset(&g, 0, sizeof(g));
    g.mode = LED_MODE_OFF;
    g.blink_hz_x10 = 10U;          /* 1.0 Hz */
    g.blink_duty = 50U;
    g.seq_freq_x10 = 2100U;        /* 210 Hz */
    g.seq_mask = 0x7F;
    g.seq_first = 0U;
    g.seq_ch = 0U;
    g.trig_mode = 0U;
    g.trig_width_us = 100U;

    /* TIM2 CH1 输出比较 -> PA0，PWM 模式 1 */
    TIM2->CR1 = 0U;
    TIM2->CCMR1 = (uint16_t)((TIM2->CCMR1 & ~0x00FFU) | 0x0060U);
    TIM2->CCER |= TIM_CCER_CC1E;
    TIM2->CCR1 = 0U;

    mux_disable();
    mux_select(0U);
    (void)mcp4725_set_code(DAC_CODE_ZERO);
}

int led_ctl_off(void)
{
    tim2_stop();
    g.mode = LED_MODE_OFF;
    mux_disable();
    mux_select(0U);
    return mcp4725_set_code(DAC_CODE_ZERO) == 0 ? 0 : LED_ERR_DAC;
}

int led_ctl_on(int ch, int ma)
{
    uint16_t applied;

    if ((ch < 1) || (ch > (int)LED_CHANNELS) || (ma < 0) || (ma > (int)LED_MAX_MA))
    {
        return -1;
    }
    applied = limit_by_duty((uint16_t)ma, 100UL);
    tim2_stop();
    g.mode = LED_MODE_ON;
    g.ma[ch - 1] = applied;
    g.on_ch = (uint8_t)(ch - 1);
    return apply_slot(g.on_ch, 1U);
}

int led_ctl_blink(int ch, int ma, int hz_x10, int duty_pct)
{
    uint32_t period_ms;
    uint32_t on_ms;
    uint32_t off_ms;
    uint16_t applied;

    if ((ch < 1) || (ch > (int)LED_CHANNELS) || (ma < 0) || (ma > (int)LED_MAX_MA))
    {
        return -1;
    }
    if ((hz_x10 < (int)BLINK_FREQ_X10_MIN) || (hz_x10 > (int)BLINK_FREQ_X10_MAX) ||
        (duty_pct < 1) || (duty_pct > 99))
    {
        return -1;
    }

    period_ms = 10000UL / (uint32_t)hz_x10;     /* 10000/hz10 = 周期(ms) */
    if (period_ms < 2UL)
    {
        period_ms = 2UL;
    }
    on_ms = (period_ms * (uint32_t)duty_pct) / 100UL;
    if (on_ms < 1UL)
    {
        on_ms = 1UL;
    }
    off_ms = period_ms - on_ms;
    if (off_ms < 1UL)
    {
        off_ms = 1UL;
    }
    applied = limit_by_duty((uint16_t)ma, (uint32_t)duty_pct);

    tim2_stop();
    g.mode = LED_MODE_BLINK;
    g.ma[ch - 1] = applied;
    g.on_ch = (uint8_t)(ch - 1);
    g.blink_hz_x10 = (uint16_t)hz_x10;
    g.blink_duty = (uint8_t)duty_pct;
    g.blink_on_ms = on_ms;
    g.blink_off_ms = off_ms;
    g.blink_cnt = 0UL;
    g.blink_state = 1U;

    tim2_load(1000UL);                          /* 1ms 节拍 */
    if (apply_slot(g.on_ch, 1U) != 0) { return LED_ERR_DAC; }
    tim2_start_irq();
    return 0;
}

int led_ctl_seq(int freq_x10, int32_t mask, const int ma[LED_CHANNELS])
{
    uint32_t slots;
    uint32_t slot_us;
    uint8_t i;

    if ((freq_x10 < (int)SEQ_FREQ_X10_MIN) || (freq_x10 > (int)SEQ_FREQ_X10_MAX))
    {
        return -1;
    }
    if ((mask <= 0) || (mask > 0x7F))
    {
        return -1;
    }
    for (i = 0U; i < LED_CHANNELS; i++)
    {
        if ((ma[i] < 0) || (ma[i] > (int)LED_MAX_MA))
        {
            return -1;
        }
    }

    slots = popcount7(mask);
    slot_us = (uint32_t)(10000000UL / ((uint32_t)freq_x10 * slots));
    if (slot_us < SEQ_SLOT_MIN_US)
    {
        return -1;
    }
    if (slot_us > 4000000UL)
    {
        return -1;
    }

    tim2_stop();
    g.mode = LED_MODE_SEQ;
    for (i = 0U; i < LED_CHANNELS; i++)
    {
        g.ma[i] = limit_for_slots((uint16_t)ma[i], slots);
    }
    g.seq_freq_x10 = (uint16_t)freq_x10;
    g.seq_mask = mask;
    g.seq_first = first_enabled();
    g.seq_ch = g.seq_first;
    g.slot_us = slot_us;

    tim2_load(slot_us);
    if (apply_slot(g.seq_ch, 1U) != 0) { return LED_ERR_DAC; }
    if (g.ext_trig == 0U)
    {
        trigger_out((uint8_t)((g.trig_mode == 1U) ||
                              ((g.trig_mode == 2U) && (g.seq_ch == g.seq_first))));
        tim2_start_irq();
    }
    else
    {
        TIM2->CCR1 = 0U;                          /* 外部触发模式下定时器不运行，保持触发线为低 */
    }
    return 0;
}

int led_ctl_cur(int ch, int ma)
{
    uint16_t applied;

    if ((ch < 1) || (ch > (int)LED_CHANNELS) || (ma < 0) || (ma > (int)LED_MAX_MA))
    {
        return -1;
    }
    if (g.mode == LED_MODE_ON)
    {
        applied = limit_by_duty((uint16_t)ma, 100UL);
    }
    else if (g.mode == LED_MODE_BLINK)
    {
        applied = limit_by_duty((uint16_t)ma, (uint32_t)g.blink_duty);
    }
    else if (g.mode == LED_MODE_SEQ)
    {
        applied = limit_for_slots((uint16_t)ma, popcount7(g.seq_mask));
    }
    else
    {
        applied = (uint16_t)ma;                 /* OFF：仅记录，进入模式时再限幅 */
    }
    g.ma[ch - 1] = applied;

    if ((g.on_ch == (uint8_t)(ch - 1)) &&
        ((g.mode == LED_MODE_ON) || (g.mode == LED_MODE_BLINK)))
    {
        return apply_slot(g.on_ch, (uint8_t)((g.mode == LED_MODE_ON) || g.blink_state));
    }
    /* SEQ 在下一时隙更新。 */
    return 0;
}

int led_ctl_freq(int hz_x10)
{
    if (g.mode == LED_MODE_SEQ)
    {
        uint32_t slots = popcount7(g.seq_mask);
        uint32_t slot_us;

        if ((hz_x10 < (int)SEQ_FREQ_X10_MIN) || (hz_x10 > (int)SEQ_FREQ_X10_MAX))
        {
            return -1;
        }
        slot_us = (uint32_t)(10000000UL / ((uint32_t)hz_x10 * slots));
        if ((slot_us < SEQ_SLOT_MIN_US) || (slot_us > 4000000UL))
        {
            return -1;
        }
        tim2_stop();
        g.seq_freq_x10 = (uint16_t)hz_x10;
        g.slot_us = slot_us;
        tim2_load(slot_us);
        if (apply_slot(g.seq_ch, 1U) != 0) { return LED_ERR_DAC; }
        if (g.ext_trig == 0U)
        {
            trigger_out((uint8_t)((g.trig_mode == 1U) ||
                              ((g.trig_mode == 2U) && (g.seq_ch == g.seq_first))));
            tim2_start_irq();
        }
        return 0;
    }
    else if (g.mode == LED_MODE_BLINK)
    {
        uint32_t period_ms;
        uint32_t on_ms;
        uint32_t off_ms;

        if ((hz_x10 < (int)BLINK_FREQ_X10_MIN) || (hz_x10 > (int)BLINK_FREQ_X10_MAX))
        {
            return -1;
        }
        period_ms = 10000UL / (uint32_t)hz_x10;
        if (period_ms < 2UL)
        {
            period_ms = 2UL;
        }
        on_ms = (period_ms * (uint32_t)g.blink_duty) / 100UL;
        if (on_ms < 1UL)
        {
            on_ms = 1UL;
        }
        off_ms = period_ms - on_ms;
        if (off_ms < 1UL)
        {
            off_ms = 1UL;
        }
        g.blink_hz_x10 = (uint16_t)hz_x10;
        g.blink_on_ms = on_ms;
        g.blink_off_ms = off_ms;
        return 0;
    }
    return -2;
}

int led_ctl_trig(int mode, int width_us)
{
    if ((mode < 0) || (mode > 2))
    {
        return -1;
    }
    if ((width_us < (int)TRIG_WIDTH_US_MIN) || (width_us > (int)TRIG_WIDTH_US_MAX))
    {
        return -1;
    }
    g.trig_mode = (uint8_t)mode;
    g.trig_width_us = (uint32_t)width_us;
    if (g.trig_mode == 0U)
    {
        TIM2->CCMR1 &= ~TIM_CCMR1_OC1PE;
        TIM2->CCR1 = 0U;
    }
    return 0;
}

int led_ctl_trigin(int enable)
{
    if ((enable != 0) && (enable != 1))
    {
        return -1;
    }
    g.ext_trig = (uint8_t)enable;
    if ((g.mode == LED_MODE_SEQ) && (g.ext_trig == 0U))
    {
        /* 切回内部定时 */
        tim2_load(g.slot_us);
        if (apply_slot(g.seq_ch, 1U) != 0) { return LED_ERR_DAC; }
        trigger_out((uint8_t)((g.trig_mode == 1U) ||
                              ((g.trig_mode == 2U) && (g.seq_ch == g.seq_first))));
        tim2_start_irq();
    }
    else if ((g.mode == LED_MODE_SEQ) && (g.ext_trig != 0U))
    {
        /* 停止轮询前立即将当前输出降到常亮上限。 */
        tim2_stop();
        for (unsigned i = 0; i < LED_CHANNELS; ++i)
        {
            g.ma[i] = limit_for_slots(g.ma[i], 1U);
        }
        return apply_slot(g.seq_ch, 1U);
    }
    else
    {
        /* 非 SEQ 模式下仅记录标志 */
    }
    return 0;
}

int led_ctl_status(char *out, int outlen)
{
    uint16_t ch_field = 0U;
    uint16_t hz10 = 0U;

    if ((g.mode == LED_MODE_ON) || (g.mode == LED_MODE_BLINK) || (g.mode == LED_MODE_SEQ))
    {
        ch_field = (uint16_t)(g.on_ch + 1U);
    }
    if (g.mode == LED_MODE_BLINK)
    {
        hz10 = g.blink_hz_x10;
    }
    else if (g.mode == LED_MODE_SEQ)
    {
        hz10 = g.seq_freq_x10;
    }
    else
    {
        hz10 = 0U;
    }

    return snprintf(out, (size_t)outlen,
                    "mode=%s hz10=%u slot_us=%lu mask=0x%02lX ch=%u trig=%u width=%u ext=%u "
                    "m1=%u m2=%u m3=%u m4=%u m5=%u m6=%u m7=%u",
                    (g.mode == LED_MODE_ON) ? "ON" :
                    (g.mode == LED_MODE_BLINK) ? "BLINK" :
                    (g.mode == LED_MODE_SEQ) ? "SEQ" : "OFF",
                    (unsigned)hz10,
                    (unsigned long)((g.mode == LED_MODE_SEQ) ? g.slot_us : 0UL),
                    (unsigned long)g.seq_mask,
                    (unsigned)ch_field,
                    (unsigned)g.trig_mode,
                    (unsigned)g.trig_width_us,
                    (unsigned)g.ext_trig,
                    (unsigned)g.ma[0], (unsigned)g.ma[1], (unsigned)g.ma[2], (unsigned)g.ma[3],
                    (unsigned)g.ma[4], (unsigned)g.ma[5], (unsigned)g.ma[6]);
}

int led_ctl_is_off(void)
{
    return (g.mode == LED_MODE_OFF) ? 1 : 0;
}

uint16_t led_ctl_get_ma(int ch)
{
    if ((ch < 1) || (ch > (int)LED_CHANNELS))
    {
        return 0U;
    }
    return g.ma[ch - 1];
}
