#ifndef PROTOCOL_H
#define PROTOCOL_H

#include <stdint.h>
#include "app_config.h"

void protocol_init(void);
void protocol_poll(void);              /* 主循环调用：处理收到的命令行 */
void protocol_rx_error_isr(void);
void protocol_rx_isr(uint8_t ch);      /* USART1 接收中断调用 */
void uart_send_str(const char *s);

#endif /* PROTOCOL_H */
