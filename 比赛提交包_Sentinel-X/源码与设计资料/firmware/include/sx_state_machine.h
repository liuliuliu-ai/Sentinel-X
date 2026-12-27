#ifndef SX_STATE_MACHINE_H
#define SX_STATE_MACHINE_H

#include <stdbool.h>
#include <stdint.h>

#include "sx_protocol.h"

#define SX_ACTION_BUZZER (1U << 0)
#define SX_ACTION_RED_LIGHT (1U << 1)
#define SX_ACTION_FAN (1U << 2)
#define SX_ACTION_PUMP (1U << 3)
#define SX_ACTION_ACTIVE_SCAN (1U << 4)

typedef struct {
    uint16_t risk_permille;
    bool self_test_complete;
    bool ai_link_ok;
    bool hardware_fault;
    bool local_high_risk;
    bool acknowledge;
    bool reset;
} sx_state_inputs_t;

typedef struct {
    sx_safety_state_t state;
    uint8_t high_count;
    uint8_t low_count;
} sx_state_machine_t;

typedef struct {
    sx_safety_state_t previous;
    sx_safety_state_t current;
    uint16_t action_bits;
} sx_state_output_t;

void sx_state_machine_init(sx_state_machine_t *machine);
sx_state_output_t sx_state_machine_step(
    sx_state_machine_t *machine,
    const sx_state_inputs_t *inputs
);

#endif

