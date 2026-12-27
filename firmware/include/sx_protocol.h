#ifndef SX_PROTOCOL_H
#define SX_PROTOCOL_H

#include "sx_protocol_generated.h"

typedef enum {
    SX_STATE_SELF_TEST = 0,
    SX_STATE_NORMAL = 1,
    SX_STATE_SUSPECT = 2,
    SX_STATE_ALARM = 3,
    SX_STATE_EMERGENCY = 4,
    SX_STATE_RECOVERY = 5,
    SX_STATE_DEGRADED = 6,
    SX_STATE_FAULT = 7
} sx_safety_state_t;

#endif

