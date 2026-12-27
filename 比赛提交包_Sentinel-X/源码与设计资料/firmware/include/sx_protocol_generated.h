/* Generated from protocol/messages.yaml. Do not edit manually. */
#ifndef SX_PROTOCOL_GENERATED_H
#define SX_PROTOCOL_GENERATED_H

#include <stdint.h>

#define SX_PROTOCOL_VERSION 0x09U
#define SX_CAN_ID_SAFETY_STATE 0x080U
#define SX_CAN_ID_AI_HEARTBEAT 0x090U
#define SX_CAN_ID_ACTION_PROPOSAL 0x100U
#define SX_CAN_ID_ACTION_RESULT 0x110U
#define SX_CAN_ID_THERMAL_FEATURE 0x180U
#define SX_CAN_ID_ENV_FEATURE 0x190U
#define SX_CAN_ID_DEVICE_HEALTH 0x1A0U
#define SX_CAN_ID_ACTIVE_SCAN_CMD 0x200U
#define SX_CAN_ID_PTZ_STATUS 0x210U

#pragma pack(push, 1)
typedef struct {
    uint8_t version;
    uint8_t sequence;
    uint8_t flags;
    uint8_t state;
    uint8_t capability_level;
    uint16_t interlock_bits;
    uint16_t output_bits;
    uint16_t local_risk_permille;
    uint32_t uptime_100ms;
} sx_safety_state_frame_t;

_Static_assert(sizeof(sx_safety_state_frame_t) == 15U, "Unexpected SAFETY_STATE frame size");

typedef struct {
    uint8_t version;
    uint8_t sequence;
    uint8_t flags;
    uint8_t mode;
    uint16_t health_bits;
    uint32_t uptime_100ms;
    uint32_t model_version;
} sx_ai_heartbeat_frame_t;

_Static_assert(sizeof(sx_ai_heartbeat_frame_t) == 14U, "Unexpected AI_HEARTBEAT frame size");

typedef struct {
    uint8_t version;
    uint8_t sequence;
    uint8_t flags;
    uint16_t proposal_id;
    uint16_t action_bits;
    uint16_t risk_ai_permille;
    uint8_t required_state_mask;
    uint8_t ttl_100ms;
    uint16_t evidence_mask;
    uint32_t model_version;
} sx_action_proposal_frame_t;

_Static_assert(sizeof(sx_action_proposal_frame_t) == 17U, "Unexpected ACTION_PROPOSAL frame size");

typedef struct {
    uint8_t version;
    uint8_t sequence;
    uint8_t flags;
    uint16_t proposal_id;
    uint16_t accepted_action_bits;
    uint8_t reject_reason;
    uint8_t resulting_state;
} sx_action_result_frame_t;

_Static_assert(sizeof(sx_action_result_frame_t) == 9U, "Unexpected ACTION_RESULT frame size");

typedef struct {
    uint8_t version;
    uint8_t sequence;
    uint8_t flags;
    int16_t max_temp_centi;
    int16_t ambient_centi;
    int16_t rise_centi_per_s;
    uint16_t hot_area_permille;
    uint16_t centroid_x;
    uint16_t centroid_y;
    uint8_t quality;
    uint8_t sensor_status;
} sx_thermal_feature_frame_t;

_Static_assert(sizeof(sx_thermal_feature_frame_t) == 17U, "Unexpected THERMAL_FEATURE frame size");

typedef struct {
    uint8_t version;
    uint8_t sequence;
    uint8_t flags;
    int16_t temperature_centi;
    uint16_t humidity_centi;
    uint16_t gas_index;
    int16_t gas_slope;
    uint16_t smoke_level;
    uint8_t quality;
    uint8_t sensor_status;
} sx_env_feature_frame_t;

_Static_assert(sizeof(sx_env_feature_frame_t) == 15U, "Unexpected ENV_FEATURE frame size");

typedef struct {
    uint8_t version;
    uint8_t sequence;
    uint8_t flags;
    uint8_t capability_level;
    uint16_t sensor_health_bits;
    uint16_t actuator_health_bits;
    uint16_t supply_mv;
    int16_t board_temp_centi;
} sx_device_health_frame_t;

_Static_assert(sizeof(sx_device_health_frame_t) == 12U, "Unexpected DEVICE_HEALTH frame size");

typedef struct {
    uint8_t version;
    uint8_t sequence;
    uint8_t flags;
    uint16_t command_id;
    int16_t pan_centi_deg;
    int16_t tilt_centi_deg;
    uint16_t settle_time_ms;
    uint8_t ttl_100ms;
} sx_active_scan_cmd_frame_t;

_Static_assert(sizeof(sx_active_scan_cmd_frame_t) == 12U, "Unexpected ACTIVE_SCAN_CMD frame size");

typedef struct {
    uint8_t version;
    uint8_t sequence;
    uint8_t flags;
    uint16_t command_id;
    int16_t pan_centi_deg;
    int16_t tilt_centi_deg;
    uint8_t motion_state;
    uint16_t fault_bits;
} sx_ptz_status_frame_t;

_Static_assert(sizeof(sx_ptz_status_frame_t) == 12U, "Unexpected PTZ_STATUS frame size");

#pragma pack(pop)

#endif
