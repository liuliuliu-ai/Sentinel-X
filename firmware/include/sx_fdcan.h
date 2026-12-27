#ifndef SX_FDCAN_H
#define SX_FDCAN_H

#include <stdbool.h>
#include <stdint.h>

#define SX_CAN_MAX_DATA_LENGTH 64U

typedef struct {
    uint32_t identifier;
    uint8_t length;
    uint8_t data[SX_CAN_MAX_DATA_LENGTH];
} sx_can_frame_t;

bool sx_fdcan_init(void);
bool sx_fdcan_receive(sx_can_frame_t *frame);
bool sx_fdcan_send(uint32_t identifier, const void *payload, uint8_t payload_length);

#endif
