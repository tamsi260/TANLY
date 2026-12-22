/* PCB2：U3 MCP4725A0，A0 接地，I2C1 默认引脚 PB6/PB7。 */
#include "mcp4725.h"
#include "app_config.h"

static I2C_HandleTypeDef bus;
static int bus_ready;

void mcp4725_init(void)
{
    GPIO_InitTypeDef io = {0};
    __HAL_RCC_I2C1_CLK_ENABLE();
    io.Pin = DAC_SCL_PIN | DAC_SDA_PIN;
    io.Mode = GPIO_MODE_OUTPUT_OD;
    io.Speed = GPIO_SPEED_FREQ_HIGH;
    GPIOB->BSRR = io.Pin;
    HAL_GPIO_Init(GPIOB, &io);
    /* MCU 在传输中途复位时，先让从设备释放 SDA。 */
    HAL_Delay(1U);
    if ((GPIOB->IDR & DAC_SDA_PIN) == 0U)
    {
        for (unsigned i = 0; i < 9U; i++)
        {
            GPIOB->BRR = DAC_SCL_PIN;
            HAL_Delay(1U);
            GPIOB->BSRR = DAC_SCL_PIN;
            HAL_Delay(1U);
        }
        GPIOB->BRR = DAC_SDA_PIN;
        HAL_Delay(1U);
        GPIOB->BSRR = DAC_SDA_PIN;
        HAL_Delay(1U);
    }
    io.Mode = GPIO_MODE_AF_OD;
    HAL_GPIO_Init(GPIOB, &io);
    __HAL_RCC_I2C1_FORCE_RESET();
    __HAL_RCC_I2C1_RELEASE_RESET();
    bus.Instance = I2C1;
    bus.Init.ClockSpeed = DAC_BUS_HZ;
    bus.Init.DutyCycle = I2C_DUTYCYCLE_2;
    bus.Init.AddressingMode = I2C_ADDRESSINGMODE_7BIT;
    bus.Init.DualAddressMode = I2C_DUALADDRESS_DISABLE;
    bus.Init.GeneralCallMode = I2C_GENERALCALL_DISABLE;
    bus.Init.NoStretchMode = I2C_NOSTRETCH_DISABLE;
    bus_ready = (HAL_I2C_Init(&bus) == HAL_OK);
}

uint16_t mcp4725_code_of_ma(uint16_t ma)
{
    uint32_t code;
    if (ma > LED_MAX_MA)
    {
        ma = LED_MAX_MA;
    }
    code = ((uint32_t)ma * 2048UL + DAC_VREF_MV / 2U) / DAC_VREF_MV;
    if (code > DAC_CODE_MAX)
    {
        code = DAC_CODE_MAX;
    }
    return (uint16_t)code;
}

int mcp4725_set_code(uint16_t code)
{
    uint8_t buf[2];
    if (!bus_ready) { return -1; }
    if (code > DAC_CODE_MAX) { code = DAC_CODE_MAX; }

    /* Fast Write：0000 D11..D8，D7..D0。正常输出，不写 EEPROM。 */
    buf[0] = (uint8_t)(code >> 8);
    buf[1] = (uint8_t)code;
    return HAL_I2C_Master_Transmit(&bus, MCP4725_ADDR7 << 1, buf, sizeof(buf), 2U)
           == HAL_OK ? 0 : -1;
}
