#include "sx_fdcan.h"

#include <string.h>

#include "stm32g4xx_hal.h"
#include "sx_protocol.h"

static FDCAN_HandleTypeDef hfdcan1;

static uint32_t dlc_from_length(uint8_t length)
{
    if (length <= 8U) {
        return length;
    }
    if (length <= 12U) {
        return FDCAN_DLC_BYTES_12;
    }
    if (length <= 16U) {
        return FDCAN_DLC_BYTES_16;
    }
    if (length <= 20U) {
        return FDCAN_DLC_BYTES_20;
    }
    if (length <= 24U) {
        return FDCAN_DLC_BYTES_24;
    }
    if (length <= 32U) {
        return FDCAN_DLC_BYTES_32;
    }
    if (length <= 48U) {
        return FDCAN_DLC_BYTES_48;
    }
    return FDCAN_DLC_BYTES_64;
}

static uint8_t length_from_dlc(uint32_t dlc)
{
    static const uint8_t lengths[16] = {
        0U, 1U, 2U, 3U, 4U, 5U, 6U, 7U, 8U, 12U, 16U, 20U, 24U, 32U, 48U, 64U
    };
    return lengths[dlc & 0x0FU];
}

static bool configure_exact_filter(uint32_t index, uint32_t identifier)
{
    const FDCAN_FilterTypeDef filter = {
        .IdType = FDCAN_STANDARD_ID,
        .FilterIndex = index,
        .FilterType = FDCAN_FILTER_MASK,
        .FilterConfig = FDCAN_FILTER_TO_RXFIFO0,
        .FilterID1 = identifier,
        .FilterID2 = 0x7FFU,
    };
    return HAL_FDCAN_ConfigFilter(&hfdcan1, &filter) == HAL_OK;
}

void HAL_FDCAN_MspInit(FDCAN_HandleTypeDef *hfdcan)
{
    GPIO_InitTypeDef gpio = {0};

    if (hfdcan->Instance != FDCAN1) {
        return;
    }
    __HAL_RCC_GPIOA_CLK_ENABLE();
    __HAL_RCC_FDCAN_CLK_ENABLE();

    gpio.Pin = GPIO_PIN_11 | GPIO_PIN_12;
    gpio.Mode = GPIO_MODE_AF_PP;
    gpio.Pull = GPIO_NOPULL;
    gpio.Speed = GPIO_SPEED_FREQ_VERY_HIGH;
    gpio.Alternate = GPIO_AF9_FDCAN1;
    HAL_GPIO_Init(GPIOA, &gpio);
}

bool sx_fdcan_init(void)
{
    RCC_PeriphCLKInitTypeDef clock = {0};

    clock.PeriphClockSelection = RCC_PERIPHCLK_FDCAN;
    clock.FdcanClockSelection = RCC_FDCANCLKSOURCE_PCLK1;
    if (HAL_RCCEx_PeriphCLKConfig(&clock) != HAL_OK) {
        return false;
    }

    hfdcan1.Instance = FDCAN1;
    hfdcan1.Init.ClockDivider = FDCAN_CLOCK_DIV1;
    hfdcan1.Init.FrameFormat = FDCAN_FRAME_FD_BRS;
    hfdcan1.Init.Mode = FDCAN_MODE_NORMAL;
    hfdcan1.Init.AutoRetransmission = ENABLE;
    hfdcan1.Init.TransmitPause = DISABLE;
    hfdcan1.Init.ProtocolException = ENABLE;
    hfdcan1.Init.NominalPrescaler = 2U;
    hfdcan1.Init.NominalSyncJumpWidth = 2U;
    hfdcan1.Init.NominalTimeSeg1 = 11U;
    hfdcan1.Init.NominalTimeSeg2 = 4U;
    hfdcan1.Init.DataPrescaler = 1U;
    hfdcan1.Init.DataSyncJumpWidth = 1U;
    hfdcan1.Init.DataTimeSeg1 = 5U;
    hfdcan1.Init.DataTimeSeg2 = 2U;
    hfdcan1.Init.StdFiltersNbr = 3U;
    hfdcan1.Init.ExtFiltersNbr = 0U;
    hfdcan1.Init.TxFifoQueueMode = FDCAN_TX_FIFO_OPERATION;

    if (HAL_FDCAN_Init(&hfdcan1) != HAL_OK) {
        return false;
    }
    if (!configure_exact_filter(0U, SX_CAN_ID_AI_HEARTBEAT) ||
        !configure_exact_filter(1U, SX_CAN_ID_ACTION_PROPOSAL) ||
        !configure_exact_filter(2U, SX_CAN_ID_ACTIVE_SCAN_CMD)) {
        return false;
    }
    if (HAL_FDCAN_ConfigGlobalFilter(
            &hfdcan1, FDCAN_REJECT, FDCAN_REJECT, FDCAN_REJECT_REMOTE, FDCAN_REJECT_REMOTE
        ) != HAL_OK) {
        return false;
    }
    return HAL_FDCAN_Start(&hfdcan1) == HAL_OK;
}

bool sx_fdcan_receive(sx_can_frame_t *frame)
{
    FDCAN_RxHeaderTypeDef header;

    if (HAL_FDCAN_GetRxFifoFillLevel(&hfdcan1, FDCAN_RX_FIFO0) == 0U) {
        return false;
    }
    if (HAL_FDCAN_GetRxMessage(&hfdcan1, FDCAN_RX_FIFO0, &header, frame->data) != HAL_OK) {
        return false;
    }
    frame->identifier = header.Identifier;
    frame->length = length_from_dlc(header.DataLength);
    return true;
}

bool sx_fdcan_send(uint32_t identifier, const void *payload, uint8_t payload_length)
{
    uint8_t data[SX_CAN_MAX_DATA_LENGTH] = {0};
    FDCAN_TxHeaderTypeDef header = {
        .Identifier = identifier,
        .IdType = FDCAN_STANDARD_ID,
        .TxFrameType = FDCAN_DATA_FRAME,
        .DataLength = dlc_from_length(payload_length),
        .ErrorStateIndicator = FDCAN_ESI_ACTIVE,
        .BitRateSwitch = FDCAN_BRS_ON,
        .FDFormat = FDCAN_FD_CAN,
        .TxEventFifoControl = FDCAN_NO_TX_EVENTS,
        .MessageMarker = 0U,
    };

    if (payload_length > SX_CAN_MAX_DATA_LENGTH) {
        return false;
    }
    memcpy(data, payload, payload_length);
    return HAL_FDCAN_AddMessageToTxFifoQ(&hfdcan1, &header, data) == HAL_OK;
}
