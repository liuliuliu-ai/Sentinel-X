#include "stm32g4xx_hal.h"
#include "sx_bsp.h"
#include "sx_control.h"
#include "sx_fdcan.h"
#include "sx_protocol.h"
#include "sx_state_machine.h"

static void send_safety_state(
    const sx_state_output_t *output,
    uint16_t interlock_bits,
    uint16_t risk_permille,
    uint8_t *sequence,
    uint32_t now_ms
)
{
    const sx_safety_state_frame_t frame = {
        .version = SX_PROTOCOL_VERSION,
        .sequence = (*sequence)++,
        .flags = 0U,
        .state = (uint8_t)output->current,
        .capability_level = 1U,
        .interlock_bits = interlock_bits,
        .output_bits = output->action_bits,
        .local_risk_permille = risk_permille,
        .uptime_100ms = now_ms / 100U,
    };
    (void)sx_fdcan_send(SX_CAN_ID_SAFETY_STATE, &frame, sizeof(frame));
}

int main(void)
{
    sx_state_machine_t safety;
    sx_control_t control;
    sx_state_inputs_t inputs = {
        .risk_permille = 0U,
        .self_test_complete = false,
        .ai_link_ok = false,
        .hardware_fault = false,
        .local_high_risk = false,
        .acknowledge = false,
        .reset = false,
    };
    sx_state_output_t output;
    bool can_ready;
    uint8_t tx_sequence = 0U;
    uint32_t last_cycle_ms = 0U;
    uint32_t last_state_tx_ms = 0U;

    HAL_Init();
    inputs.self_test_complete = sx_bsp_init();
    can_ready = sx_fdcan_init();
    inputs.self_test_complete = inputs.self_test_complete && can_ready;
    sx_state_machine_init(&safety);
    sx_control_init(&control);
    output = sx_state_machine_step(&safety, &inputs);

    while (1) {
        sx_can_frame_t frame;
        const uint32_t now_ms = HAL_GetTick();

        while (can_ready && sx_fdcan_receive(&frame)) {
            if (frame.identifier == SX_CAN_ID_AI_HEARTBEAT) {
                (void)sx_control_handle_heartbeat(
                    &control, frame.data, frame.length, now_ms
                );
            } else if (frame.identifier == SX_CAN_ID_ACTION_PROPOSAL) {
                sx_action_result_frame_t result = sx_control_evaluate_proposal(
                    &control,
                    frame.data,
                    frame.length,
                    now_ms,
                    now_ms,
                    output.current,
                    output.action_bits,
                    sx_bsp_interlock_blocked_actions(sx_bsp_interlock_bits()),
                    sx_bsp_actuator_fault_bits()
                );
                result.sequence = tx_sequence++;
                (void)sx_fdcan_send(SX_CAN_ID_ACTION_RESULT, &result, sizeof(result));
            }
        }

        if ((uint32_t)(now_ms - last_cycle_ms) >= 100U) {
            last_cycle_ms = now_ms;
            inputs.ai_link_ok = sx_control_ai_link_ok(&control, now_ms);
            inputs.risk_permille = sx_control_risk_permille(&control, now_ms);
            inputs.hardware_fault = sx_bsp_hardware_fault();
            inputs.local_high_risk = sx_bsp_local_high_risk();
            output = sx_state_machine_step(&safety, &inputs);
            sx_bsp_apply_actions(output.action_bits, now_ms);
        }

        if (can_ready && (uint32_t)(now_ms - last_state_tx_ms) >= 20U) {
            last_state_tx_ms = now_ms;
            send_safety_state(
                &output,
                sx_bsp_interlock_bits(),
                inputs.risk_permille,
                &tx_sequence,
                now_ms
            );
        }
    }
}

void SysTick_Handler(void)
{
    HAL_IncTick();
}

