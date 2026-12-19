#ifndef MCP4725_H
#define MCP4725_H

#include <stdint.h>

void     mcp4725_init(void);
int      mcp4725_set_code(uint16_t code);   /* 设置 12bit DAC 码值，成功返回 0，失败返回 -1 */
uint16_t mcp4725_code_of_ma(uint16_t ma);   /* mA -> DAC 码值（限幅 0..621） */

#endif /* MCP4725_H */
