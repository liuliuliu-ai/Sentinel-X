#ifndef SX_CONTROL_H
#define SX_CONTROL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "sx_protocol.h"

#define SX_AI_HEARTBEAT_TIMEOUT_MS 600U

typedef enum {
    SX_REJECT_ACCEPTED = 0,
    SX_REJECT_PROTOCOL = 1,
    SX_REJECT_STALE = 2,
    SX_REJECT_AI_LINK = 3,
    SX_REJECT_STATE = 4,
    SX_REJECT_INTERLOCK = 5,
    SX_REJECT_ACTUATOR_FAULT = 6,
    SX_REJECT_UNSUPPORTED_ACTION = 7,
    SX_REJECT_DUPLICATE = 8,
    SX_REJECT_RISK_RANGE = 9
} sx_reject_reason_t;

typedef struct {
    uint32_t last_heartbeat_ms;
    uint32_t risk_expires_at_ms;
    uint16_t latest_risk_permille;
    uint16_t last_proposal_id;
    uint8_t heartbeat_streak;
    bool heartbeat_seen;
    bool proposal_seen;
} sx_control_t;

void sx_control_init(sx_control_t *control);
bool sx_control_handle_heartbeat(
    sx_control_t *control,
    const uint8_t *payload,
    size_t payload_length,
    uint32_t now_ms
);
bool sx_control_ai_link_ok(const sx_control_t *control, uint32_t now_ms);
uint16_t sx_control_risk_permille(const sx_control_t *control, uint32_t now_ms);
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
);

#endif
