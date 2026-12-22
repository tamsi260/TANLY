/**
  ******************************************************************************
  * @file    protocol.c
  * @brief   文本命令行协议（USART1 115200 8N1，'\n' 结尾，回复 "OK ..."/"ERR ..."）
  *
  * 命令一览：
  *   PING
  *   HELP
  *   OFF
  *   ON <ch> <ma>
  *   BLINK <ch> <ma> <hz_x10> <duty_pct>
  *   SEQ <hz_x10> <mask> <m1> <m2> <m3> <m4> <m5> <m6> <m7>
  *   CUR <ch> <ma>
  *   FREQ <hz_x10>
  *   TRIG <mode 0|1|2> [width_us]
  *   TRIGIN <0|1>
  *   STATUS
  * 说明：hz_x10 = 频率 × 10（例如 210.0Hz 填 2100）；mask 支持 0x 十六进制或十进制。
  ******************************************************************************
  */
#include "protocol.h"
#include "led_ctl.h"

#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#include <ctype.h>

#define LINE_MAX_LEN 160U

static char           g_rx_line[LINE_MAX_LEN];
static uint16_t       g_rx_len;
static uint8_t        g_rx_overflow;

/* 桌面端会连续下发 TRIG、TRIGIN，发送长回复期间仍需接收后续命令。 */
#define RX_SLOTS  8U
static char g_lines[RX_SLOTS][LINE_MAX_LEN];
static volatile uint8_t g_head, g_tail;

void protocol_init(void)
{
    g_rx_len = 0U;
    g_rx_overflow = 0U;
    g_head = g_tail = 0U;
}

void protocol_rx_error_isr(void)
{
    /* 丢弃损坏的整行，防止缺失数字的命令被执行。 */
    g_rx_overflow = 1U;
}

void protocol_rx_isr(uint8_t ch)
{
    if (ch == '\r')
    {
        return;
    }
    if (ch == '\n')
    {
        uint8_t next = (g_head + 1U) % RX_SLOTS;
        if ((g_rx_overflow == 0U) && (g_rx_len > 0U) && (next != g_tail))
        {
            g_rx_line[g_rx_len] = '\0';
            memcpy(g_lines[g_head], g_rx_line, (size_t)g_rx_len + 1U);
            __DMB();
            g_head = next;
        }
        g_rx_len = 0U;
        g_rx_overflow = 0U;
        return;
    }
    if ((ch == 0x08U) || (ch == 0x7FU))       /* 退格 */
    {
        if (g_rx_len > 0U)
        {
            g_rx_len--;
        }
        return;
    }
    if (g_rx_len < (LINE_MAX_LEN - 1U))
    {
        g_rx_line[g_rx_len++] = (char)ch;
    }
    else
    {
        g_rx_overflow = 1U;
    }
}

/* ---------------- 串口发送（USART1 轮询发送） ---------------- */
void uart_send_str(const char *s)
{
    while (*s != '\0')
    {
        while ((USART1->SR & USART_SR_TXE) == 0U) { }
        USART1->DR = (uint8_t)*s++;
    }
}

static void reply_ok(const char *s)
{
    uart_send_str("OK ");
    uart_send_str(s);
    uart_send_str("\r\n");
}

static void reply_err(const char *s)
{
    uart_send_str("ERR ");
    uart_send_str(s);
    uart_send_str("\r\n");
}

/* 命令切换模式期间屏蔽 TIM2、EXTI1，保留优先级 0 的串口接收和 SysTick。
 * 只保护状态更新和 DAC 操作，发送串口回复前恢复中断。 */
#define RUN_LED_COMMAND(call) do {                             \
    uint32_t saved = __get_BASEPRI();                         \
    __set_BASEPRI(1U << (8U - __NVIC_PRIO_BITS));             \
    __DSB(); __ISB();                                         \
    int result = (call);                                      \
    __set_BASEPRI(saved);                                     \
    if (result != 0)                                          \
    {                                                         \
        reply_err(result == LED_ERR_DAC ? "DAC" : "RANGE");   \
        return;                                               \
    }                                                         \
} while (0)

static void str_upper(char *s)
{
    while (*s != '\0')
    {
        *s = (char)toupper((unsigned char)*s);
        s++;
    }
}

static int parse_long(const char *tok, long *out)
{
    char *end = NULL;
    long v;
    if ((tok == NULL) || (*tok == '\0'))
    {
        return 0;
    }
    v = strtol(tok, &end, 0);
    if ((end == tok) || (*end != '\0'))
    {
        return 0;
    }
    *out = v;
    return 1;
}

/* 最多拆分 max_tok 个 token */
static int tokenize(char *line, char *tok[], int max_tok)
{
    int n = 0;
    char *p = line;
    char *start;

    while ((*p != '\0') && (n < max_tok))
    {
        while ((*p == ' ') || (*p == '\t'))
        {
            p++;
        }
        if (*p == '\0')
        {
            break;
        }
        start = p;
        while ((*p != '\0') && (*p != ' ') && (*p != '\t'))
        {
            p++;
        }
        if (*p != '\0')
        {
            *p = '\0';
            p++;
        }
        tok[n++] = start;
    }
    return n;
}

static void handle_line(char *line)
{
    char *tok[16];
    int n;
    long a, b, c, d;

    n = tokenize(line, tok, 16);
    if (n == 0)
    {
        return;
    }
    str_upper(tok[0]);

    if (strcmp(tok[0], "PING") == 0)
    {
        reply_ok("PONG LEDCTL 1.0");
    }
    else if (strcmp(tok[0], "HELP") == 0)
    {
        reply_ok("HELP PING|OFF|ON ch ma|BLINK ch ma hz10 duty|SEQ hz10 mask m1..m7|"
                 "CUR ch ma|FREQ hz10|TRIG mode width|TRIGIN 0/1|STATUS");
    }
    else if (strcmp(tok[0], "OFF") == 0)
    {
        RUN_LED_COMMAND(led_ctl_off());
        reply_ok("OFF");
    }
    else if (strcmp(tok[0], "ON") == 0)
    {
        char buf[64];
        if ((n != 3) || (parse_long(tok[1], &a) == 0) || (parse_long(tok[2], &b) == 0))
        {
            reply_err("ARG");
            return;
        }
        RUN_LED_COMMAND(led_ctl_on((int)a, (int)b));
        (void)snprintf(buf, sizeof(buf), "ON ch=%d ma=%d", (int)a, (int)led_ctl_get_ma((int)a));
        reply_ok(buf);
    }
    else if (strcmp(tok[0], "BLINK") == 0)
    {
        char buf[80];
        if ((n != 5) || (parse_long(tok[1], &a) == 0) || (parse_long(tok[2], &b) == 0) ||
            (parse_long(tok[3], &c) == 0) || (parse_long(tok[4], &d) == 0))
        {
            reply_err("ARG");
            return;
        }
        RUN_LED_COMMAND(led_ctl_blink((int)a, (int)b, (int)c, (int)d));
        (void)snprintf(buf, sizeof(buf), "BLINK ch=%d ma=%d hz10=%d duty=%d",
                       (int)a, (int)led_ctl_get_ma((int)a), (int)c, (int)d);
        reply_ok(buf);
    }
    else if (strcmp(tok[0], "SEQ") == 0)
    {
        char buf[96];
        int ma[LED_CHANNELS];
        int i;

        if (n != 10)
        {
            reply_err("ARG");
            return;
        }
        if ((parse_long(tok[1], &a) == 0) || (parse_long(tok[2], &b) == 0))
        {
            reply_err("ARG");
            return;
        }
        for (i = 0; i < (int)LED_CHANNELS; i++)
        {
            long v;
            if (parse_long(tok[3 + i], &v) == 0)
            {
                reply_err("ARG");
                return;
            }
            ma[i] = (int)v;
        }
        RUN_LED_COMMAND(led_ctl_seq((int)a, (int32_t)b, ma));
        (void)snprintf(buf, sizeof(buf), "SEQ hz10=%d mask=0x%02lX", (int)a, b);
        reply_ok(buf);
    }
    else if (strcmp(tok[0], "CUR") == 0)
    {
        char buf[64];
        if ((n != 3) || (parse_long(tok[1], &a) == 0) || (parse_long(tok[2], &b) == 0))
        {
            reply_err("ARG");
            return;
        }
        RUN_LED_COMMAND(led_ctl_cur((int)a, (int)b));
        (void)snprintf(buf, sizeof(buf), "CUR ch=%d ma=%d", (int)a, (int)led_ctl_get_ma((int)a));
        reply_ok(buf);
    }
    else if (strcmp(tok[0], "FREQ") == 0)
    {
        char buf[64];
        if ((n != 2) || (parse_long(tok[1], &a) == 0))
        {
            reply_err("ARG");
            return;
        }
        RUN_LED_COMMAND(led_ctl_freq((int)a));
        (void)snprintf(buf, sizeof(buf), "FREQ hz10=%d", (int)a);
        reply_ok(buf);
    }
    else if (strcmp(tok[0], "TRIG") == 0)
    {
        char buf[64];
        long width = 100;
        if ((n != 2) && (n != 3))
        {
            reply_err("ARG");
            return;
        }
        if ((parse_long(tok[1], &a) == 0) ||
            ((n == 3) && (parse_long(tok[2], &width) == 0)))
        {
            reply_err("ARG");
            return;
        }
        RUN_LED_COMMAND(led_ctl_trig((int)a, (int)width));
        (void)snprintf(buf, sizeof(buf), "TRIG mode=%d width=%d", (int)a, (int)width);
        reply_ok(buf);
    }
    else if (strcmp(tok[0], "TRIGIN") == 0)
    {
        char buf[48];
        if ((n != 2) || (parse_long(tok[1], &a) == 0))
        {
            reply_err("ARG");
            return;
        }
        RUN_LED_COMMAND(led_ctl_trigin((int)a));
        (void)snprintf(buf, sizeof(buf), "TRIGIN %d", (int)a);
        reply_ok(buf);
    }
    else if (strcmp(tok[0], "STATUS") == 0)
    {
        char buf[220];
        int len = led_ctl_status(buf, (int)sizeof(buf));
        if (len > 0)
        {
            uart_send_str("OK STATUS ");
            uart_send_str(buf);
            uart_send_str("\r\n");
        }
        else
        {
            reply_err("STATUS");
        }
    }
    else
    {
        reply_err("UNKNOWN");
    }
}

void protocol_poll(void)
{
    if (g_tail != g_head)
    {
        char line[LINE_MAX_LEN];
        __DMB();
        memcpy(line, g_lines[g_tail], sizeof(line));
        __DMB();
        g_tail = (g_tail + 1U) % RX_SLOTS;
        handle_line(line);
    }
}
