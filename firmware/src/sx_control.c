#include "sx_control.h"

#include <string.h>

#include "sx_state_machine.h"

#define SX_ACTION_ALL (SX_ACTION_BUZZER | SX_ACTION_RED_LIGHT | SX_ACTION_FAN | \
                       SX_ACTION_PUMP | SX_ACTION_ACTIVE_SCAN)

static bool protocol_version_compatible(uint8_t version)
{
    return (version >> 4U) == (SX_PROTOCOL_VERSION >> 4U);
}

static bool deadline_active(uint32_t now_ms, uint32_t deadline_ms)
{
    return (int32_t)(deadline_ms - now_ms) >= 0;
}

static sx_action_result_frame_t rejected_result(
    uint16_t proposal_id,
    sx_safety_state_t state,
    sx_reject_reason_t reason
)
{
    const sx_action_result_frame_t result = {
        .version = SX_PROTOCOL_VERSION,
        .sequence = 0U,
        .flags = 0U,
        .proposal_id = proposal_id,
        .accepted_action_bits = 0U,
        .reject_reason = (uint8_t)reason,
        .resulting_state = (uint8_t)state,
    };
    return result;
}

void sx_control_init(sx_control_t *control)
{
    memset(control, 0, sizeof(*control));
}

bool sx_control_handle_heartbeat(
    sx_control_t *control,
    const uint8_t *payload,
    size_t payload_length,
    uint32_t now_ms
)
{
    sx_ai_heartbeat_frame_t frame;

    if (payload_length < sizeof(frame)) {
        return false;
    }
    memcpy(&frame, payload, sizeof(frame));
    if (!protocol_version_compatible(frame.version)) {
        return false;
    }
    if (!control->heartbeat_seen ||
        (uint32_t)(now_ms - control->last_heartbeat_ms) > SX_AI_HEARTBEAT_TIMEOUT_MS) {
        control->heartbeat_streak = 1U;
    } else if (control->heartbeat_streak < 3U) {
        control->heartbeat_streak++;
    }
    control->last_heartbeat_ms = now_ms;
    control->heartbeat_seen = true;
    return true;
}

bool sx_control_ai_link_ok(const sx_control_t *control, uint32_t now_ms)
{
    return control->heartbeat_seen && control->heartbeat_streak >= 3U &&
           (uint32_t)(now_ms - control->last_heartbeat_ms) <= SX_AI_HEARTBEAT_TIMEOUT_MS;
}

uint16_t sx_control_risk_permille(const sx_control_t *control, uint32_t now_ms)
{
    return deadline_active(now_ms, control->risk_expires_at_ms)
               ? control->latest_risk_permille
               : 0U;
}

sx_action_result_frame_t sx_control_evaluate_proposal(
    sx_control_t *control,
    const uint8_t *payload,
    size_t payload_length,
    uint32_t received_at_ms,
    uint32_t now_ms,
    sx_safety_state_t current_state,
    uint16_t allowed_action_bits,
    uint16_t interlock_blocked_bits,
    uint16_t actuator_fault_bits
)
{
    sx_action_proposal_frame_t frame;
    sx_action_result_frame_t result;
    uint16_t accepted;
    const uint32_t state_bit = 1UL << (uint32_t)current_state;

    if (payload_length < sizeof(frame)) {
        return rejected_result(0U, current_state, SX_REJECT_PROTOCOL);
    }
    memcpy(&frame, payload, sizeof(frame));
    if (!protocol_version_compatible(frame.version)) {
        return rejected_result(frame.proposal_id, current_state, SX_REJECT_PROTOCOL);
    }
    if (control->proposal_seen && frame.proposal_id == control->last_proposal_id) {
        return rejected_result(frame.proposal_id, current_state, SX_REJECT_DUPLICATE);
    }
    control->proposal_seen = true;
    control->last_proposal_id = frame.proposal_id;

    if (frame.ttl_100ms == 0U ||
        (uint32_t)(now_ms - received_at_ms) > (uint32_t)frame.ttl_100ms * 100U) {
        return rejected_result(frame.proposal_id, current_state, SX_REJECT_STALE);
    }
    if (!sx_control_ai_link_ok(control, now_ms)) {
        return rejected_result(frame.proposal_id, current_state, SX_REJECT_AI_LINK);
    }
    if (frame.risk_ai_permille > 1000U) {
        return rejected_result(frame.proposal_id, current_state, SX_REJECT_RISK_RANGE);
    }

    control->latest_risk_permille = frame.risk_ai_permille;
    control->risk_expires_at_ms = received_at_ms + (uint32_t)frame.ttl_100ms * 100U;

    if (frame.action_bits == 0U ||
        (frame.action_bits & (uint16_t)(~SX_ACTION_ALL)) != 0U) {
        return rejected_result(frame.proposal_id, current_state, SX_REJECT_UNSUPPORTED_ACTION);
    }
    if (((uint32_t)frame.required_state_mask & state_bit) == 0U) {
        return rejected_result(frame.proposal_id, current_state, SX_REJECT_STATE);
    }

    accepted = frame.action_bits & allowed_action_bits;
    accepted &= (uint16_t)(~interlock_blocked_bits);
    accepted &= (uint16_t)(~actuator_fault_bits);

    result = rejected_result(frame.proposal_id, current_state, SX_REJECT_ACCEPTED);
    result.accepted_action_bits = accepted;
    if ((frame.action_bits & actuator_fault_bits) != 0U) {
        result.reject_reason = SX_REJECT_ACTUATOR_FAULT;
    } else if ((frame.action_bits & interlock_blocked_bits) != 0U) {
        result.reject_reason = SX_REJECT_INTERLOCK;
    } else if (accepted != frame.action_bits) {
        result.reject_reason = SX_REJECT_STATE;
    }
    return result;
}
