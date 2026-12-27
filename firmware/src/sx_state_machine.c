#include "sx_state_machine.h"

static void clear_counters(sx_state_machine_t *machine)
{
    machine->high_count = 0U;
    machine->low_count = 0U;
}

static void update_counters(
    sx_state_machine_t *machine,
    uint16_t risk,
    uint16_t high_threshold,
    uint16_t low_threshold
)
{
    machine->high_count = risk >= high_threshold ? (uint8_t)(machine->high_count + 1U) : 0U;
    machine->low_count = risk < low_threshold ? (uint8_t)(machine->low_count + 1U) : 0U;
}

static uint16_t actions_for(sx_safety_state_t state, bool local_high_risk)
{
    switch (state) {
    case SX_STATE_SUSPECT:
        return SX_ACTION_ACTIVE_SCAN;
    case SX_STATE_ALARM:
        return SX_ACTION_BUZZER | SX_ACTION_RED_LIGHT | SX_ACTION_FAN;
    case SX_STATE_EMERGENCY:
        return SX_ACTION_BUZZER | SX_ACTION_RED_LIGHT | SX_ACTION_FAN | SX_ACTION_PUMP;
    case SX_STATE_DEGRADED:
        return SX_ACTION_RED_LIGHT | (local_high_risk ? SX_ACTION_BUZZER : 0U);
    case SX_STATE_FAULT:
        return SX_ACTION_BUZZER | SX_ACTION_RED_LIGHT;
    case SX_STATE_RECOVERY:
        return SX_ACTION_RED_LIGHT;
    default:
        return 0U;
    }
}

void sx_state_machine_init(sx_state_machine_t *machine)
{
    machine->state = SX_STATE_SELF_TEST;
    clear_counters(machine);
}

sx_state_output_t sx_state_machine_step(
    sx_state_machine_t *machine,
    const sx_state_inputs_t *inputs
)
{
    const sx_safety_state_t previous = machine->state;

    if (inputs->hardware_fault) {
        machine->state = SX_STATE_FAULT;
    } else if (machine->state == SX_STATE_FAULT) {
        if (inputs->reset && inputs->self_test_complete) {
            machine->state = SX_STATE_NORMAL;
        }
    } else if (machine->state == SX_STATE_SELF_TEST) {
        if (inputs->self_test_complete) {
            machine->state = SX_STATE_NORMAL;
        }
    } else if (!inputs->ai_link_ok &&
               (machine->state == SX_STATE_NORMAL || machine->state == SX_STATE_SUSPECT)) {
        machine->state = SX_STATE_DEGRADED;
    } else if (machine->state == SX_STATE_DEGRADED) {
        if (inputs->local_high_risk) {
            machine->state = SX_STATE_ALARM;
        } else if (inputs->ai_link_ok) {
            machine->state = SX_STATE_NORMAL;
        }
    } else if (machine->state == SX_STATE_NORMAL) {
        if (inputs->risk_permille >= 350U) {
            machine->state = SX_STATE_SUSPECT;
        }
    } else if (machine->state == SX_STATE_SUSPECT) {
        update_counters(machine, inputs->risk_permille, 700U, 250U);
        if (machine->high_count >= 2U) {
            machine->state = SX_STATE_ALARM;
            clear_counters(machine);
        } else if (machine->low_count >= 3U) {
            machine->state = SX_STATE_NORMAL;
            clear_counters(machine);
        }
    } else if (machine->state == SX_STATE_ALARM) {
        update_counters(machine, inputs->risk_permille, 900U, 450U);
        if (machine->high_count >= 2U) {
            machine->state = SX_STATE_EMERGENCY;
            clear_counters(machine);
        } else if (inputs->acknowledge && machine->low_count >= 3U) {
            machine->state = SX_STATE_RECOVERY;
            clear_counters(machine);
        }
    } else if (machine->state == SX_STATE_EMERGENCY) {
        update_counters(machine, inputs->risk_permille, 1001U, 450U);
        if (inputs->acknowledge && machine->low_count >= 5U) {
            machine->state = SX_STATE_RECOVERY;
            clear_counters(machine);
        }
    } else if (machine->state == SX_STATE_RECOVERY) {
        update_counters(machine, inputs->risk_permille, 700U, 250U);
        if (machine->high_count >= 1U) {
            machine->state = SX_STATE_ALARM;
            clear_counters(machine);
        } else if (machine->low_count >= 5U) {
            machine->state = SX_STATE_NORMAL;
            clear_counters(machine);
        }
    }

    if (machine->state != previous &&
        machine->state != SX_STATE_SUSPECT &&
        machine->state != SX_STATE_ALARM &&
        machine->state != SX_STATE_EMERGENCY &&
        machine->state != SX_STATE_RECOVERY) {
        clear_counters(machine);
    }

    const sx_state_output_t output = {
        .previous = previous,
        .current = machine->state,
        .action_bits = actions_for(machine->state, inputs->local_high_risk),
    };
    return output;
}

