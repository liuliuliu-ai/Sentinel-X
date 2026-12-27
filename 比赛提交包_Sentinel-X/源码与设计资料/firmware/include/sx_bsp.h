#ifndef SX_BSP_H
#define SX_BSP_H

#include <stdbool.h>
#include <stdint.h>

#define SX_INTERLOCK_ESTOP_ACTIVE (1U << 0)
#define SX_INTERLOCK_MAINTENANCE_OPEN (1U << 1)
#define SX_INTERLOCK_ACTUATOR_POWER_DISABLED (1U << 2)

bool sx_bsp_init(void);
uint16_t sx_bsp_interlock_bits(void);
uint16_t sx_bsp_interlock_blocked_actions(uint16_t interlock_bits);
uint16_t sx_bsp_actuator_fault_bits(void);
bool sx_bsp_hardware_fault(void);
bool sx_bsp_local_high_risk(void);
void sx_bsp_apply_actions(uint16_t action_bits, uint32_t now_ms);

#endif
