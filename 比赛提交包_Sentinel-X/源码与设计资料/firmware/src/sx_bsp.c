#include "sx_bsp.h"

#include "stm32g4xx_hal.h"
#include "sx_state_machine.h"

bool sx_bsp_init(void)
{
    GPIO_InitTypeDef gpio = {0};

    __HAL_RCC_GPIOA_CLK_ENABLE();
    __HAL_RCC_GPIOC_CLK_ENABLE();

    gpio.Pin = GPIO_PIN_5;
    gpio.Mode = GPIO_MODE_OUTPUT_PP;
    gpio.Pull = GPIO_NOPULL;
    gpio.Speed = GPIO_SPEED_FREQ_LOW;
    HAL_GPIO_Init(GPIOA, &gpio);

    gpio.Pin = GPIO_PIN_13;
    gpio.Mode = GPIO_MODE_INPUT;
    gpio.Pull = GPIO_PULLUP;
    HAL_GPIO_Init(GPIOC, &gpio);
    return true;
}

uint16_t sx_bsp_interlock_bits(void)
{
    if (HAL_GPIO_ReadPin(GPIOC, GPIO_PIN_13) == GPIO_PIN_RESET) {
        return SX_INTERLOCK_ESTOP_ACTIVE | SX_INTERLOCK_ACTUATOR_POWER_DISABLED;
    }
    return 0U;
}

uint16_t sx_bsp_interlock_blocked_actions(uint16_t interlock_bits)
{
    if ((interlock_bits & SX_INTERLOCK_ACTUATOR_POWER_DISABLED) != 0U) {
        return SX_ACTION_FAN | SX_ACTION_PUMP | SX_ACTION_ACTIVE_SCAN;
    }
    return 0U;
}

uint16_t sx_bsp_actuator_fault_bits(void)
{
    return 0U;
}

bool sx_bsp_hardware_fault(void)
{
    return false;
}

bool sx_bsp_local_high_risk(void)
{
    return false;
}

void sx_bsp_apply_actions(uint16_t action_bits, uint32_t now_ms)
{
    if ((action_bits & (SX_ACTION_BUZZER | SX_ACTION_RED_LIGHT)) != 0U) {
        HAL_GPIO_WritePin(GPIOA, GPIO_PIN_5, GPIO_PIN_SET);
    } else {
        HAL_GPIO_WritePin(
            GPIOA,
            GPIO_PIN_5,
            ((now_ms / 500U) & 1U) != 0U ? GPIO_PIN_SET : GPIO_PIN_RESET
        );
    }
}
