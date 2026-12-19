#ifndef LED_CTL_H
#define LED_CTL_H

#include <stdint.h>
#include "app_config.h"

typedef enum
{
    LED_MODE_OFF = 0,
    LED_MODE_ON,
    LED_MODE_BLINK,
    LED_MODE_SEQ
} led_mode_t;

/* 初始化（GPIO/TIM2 需已由 main 初始化完成） */
void led_ctl_init(void);

/* 中断入口 */
void led_ctl_tim_isr(void);          /* TIM2 更新中断 */
void led_ctl_exti_isr(void);         /* TRIG_IN 上升沿 */

#define LED_ERR_DAC (-3)

/* 命令处理：返回 0 成功，负数为错误码（-1 参数/范围，-2 模式，-3 DAC） */
int led_ctl_off(void);
int led_ctl_on(int ch, int ma);
int led_ctl_blink(int ch, int ma, int hz_x10, int duty_pct);
int led_ctl_seq(int freq_x10, int32_t mask, const int ma[LED_CHANNELS]);
int led_ctl_cur(int ch, int ma);
int led_ctl_freq(int hz_x10);
int led_ctl_trig(int mode, int width_us);
int led_ctl_trigin(int enable);

int  led_ctl_status(char *out, int outlen);
int  led_ctl_is_off(void);
/* 返回当前生效的每通道电流设定（已按占空比做软件限幅） */
uint16_t led_ctl_get_ma(int ch);

#endif /* LED_CTL_H */
